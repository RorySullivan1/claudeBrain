#!/usr/bin/env python3
"""Probe the claudebrain behaviours that benchmarks/impact.py does not measure.

    python3 plugins/claudebrain/hooks/probes/probe_fixes.py

Each case runs the real script as a subprocess against a planted project (and, where it
matters, a planted HOME), the way the harness or the model would run it:

- memory.py stop-hook nudges only after edits pile up, and again after more, never on a
  turn that edited nothing;
- context.py reindex/search survive a note that is not UTF-8;
- usage.py finds the log folder Claude Code really uses for paths with `_`, `.` or spaces;
- skills.py and agents.py see installed plugins' skills and agents, scoped to the project;
- hooks/py runs python3 where it exists, skips a Windows Store stub, and exits 0 instead of
  2 when the script it is given is missing.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
MEMORY = PLUGIN / "skills/session-memory/scripts/memory.py"
CONTEXT = PLUGIN / "skills/knowledge-router/scripts/context.py"
SKILLS = PLUGIN / "skills/skill-distiller/scripts/skills.py"
AGENTS = PLUGIN / "skills/agent-finder/scripts/agents.py"
LAUNCHER = PLUGIN / "hooks/py"


def run(argv, root: Path, payload=None, home: Path | None = None, cwd: Path | None = None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root), TMPDIR=str(root.parent / "tmp"))
    if home:
        env["HOME"] = str(home)
    (root.parent / "tmp").mkdir(exist_ok=True)
    return subprocess.run(argv, input=json.dumps(payload) if payload is not None else "", capture_output=True,
                          text=True, env=env, cwd=cwd or root, timeout=60)


def tool_use(i: int, name: str) -> str:
    return json.dumps({"type": "assistant", "message": {"id": f"m{i}", "content": [
        {"type": "tool_use", "id": f"t{i}", "name": name, "input": {}}]}}, separators=(",", ":")) + "\n"


def stop_hook_cases(tmp: Path) -> dict:
    root = tmp / "mem"
    (root / ".claude/memory/sessions").mkdir(parents=True)
    t = tmp / "s.jsonl"
    t.write_text("")
    stop = lambda: run([sys.executable, str(MEMORY), "stop-hook"], root,
                       {"session_id": "S", "transcript_path": str(t), "stop_hook_active": False})
    blocks = lambda p: '"decision": "block"' in p.stdout
    out = {}
    with t.open("a") as fh:
        fh.write(tool_use(0, "Read") + tool_use(1, "Bash"))
    out["no nudge after a turn that edited nothing"] = not blocks(stop())
    with t.open("a") as fh:
        fh.write(tool_use(2, "Edit") + tool_use(3, "Write"))
    out["no nudge after 2 edits (below the threshold)"] = not blocks(stop())
    with t.open("a") as fh:
        fh.write(tool_use(4, "MultiEdit"))
    out["nudge once edits since the last nudge reach 3"] = blocks(stop())
    out["no second nudge on the next Stop without new edits"] = not blocks(stop())
    with t.open("a") as fh:
        fh.write(tool_use(5, "Edit") + tool_use(6, "Edit") + tool_use(7, "NotebookEdit"))
    out["nudge again after 3 more edits"] = blocks(stop())
    looped = run([sys.executable, str(MEMORY), "stop-hook"], root,
                 {"session_id": "S", "transcript_path": str(t), "stop_hook_active": True})
    out["[control] never blocks twice in one turn (stop_hook_active)"] = looped.stdout == ""
    bare = tmp / "bare"
    bare.mkdir()
    p = run([sys.executable, str(MEMORY), "stop-hook"], bare, {"session_id": "S2", "transcript_path": str(t)})
    out["[control] silent in a project without .claude/memory/"] = p.stdout == "" and p.returncode == 0
    return out


def context_cases(tmp: Path) -> dict:
    root = tmp / "ctx"
    notes = root / ".claude/context/notes"
    notes.mkdir(parents=True)
    (notes / "costs.md").write_bytes("# Costs \u00a3 \u201cquoted\u201d\ntype: domain-fact\n".encode("cp1252"))
    r = run([sys.executable, str(CONTEXT), "reindex"], root)
    s = run([sys.executable, str(CONTEXT), "search", "costs"], root)
    idx = root / ".claude/context/INDEX.md"
    index = idx.read_text(encoding="utf-8") if idx.exists() else ""
    return {"reindex survives a cp1252 note and lists it": r.returncode == 0 and "notes/costs.md" in index,
            "search survives a cp1252 note": s.returncode == 0 and "costs.md" in s.stdout}


def log_dir_cases(tmp: Path) -> dict:
    sys.path.insert(0, str(PLUGIN / "skills/token-optimizer/scripts"))
    import usage  # noqa: E402
    out = {}
    for path, want in (("/home/u/a_b.c", "-home-u-a-b-c"), ("/home/u/my proj", "-home-u-my-proj"),
                       ("/home/u/plain", "-home-u-plain")):
        os.environ["CLAUDE_PROJECT_DIR"] = path
        out[f"log folder for {path!r} is {want}"] = usage.default_logs().name == want
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    return out


def discovery_cases(tmp: Path) -> dict:
    home, proj, other = tmp / "home", tmp / "proj", tmp / "other"
    for d in (proj / ".git", other / ".git"):
        d.mkdir(parents=True)
    cache = home / ".claude/plugins/cache/mkt"
    user_p, proj_p = cache / "style/1.0", cache / "pydev/1.0"
    (user_p / "skills/coding-standards").mkdir(parents=True)
    (user_p / "skills/coding-standards/SKILL.md").write_text(
        "---\nname: coding-standards\ndescription: house coding standards and style rules\n---\n")
    (proj_p / "agents").mkdir(parents=True)
    (proj_p / "agents/python-developer.md").write_text(
        "---\nname: python-developer\ndescription: senior python engineer\n---\nbody\n")
    reg = {"version": 2, "plugins": {
        "style@mkt": [{"scope": "user", "installPath": str(user_p)}],
        "pydev@mkt": [{"scope": "project", "installPath": str(proj_p), "projectPath": str(proj)}]}}
    (home / ".claude/plugins/installed_plugins.json").write_text(json.dumps(reg))
    sim = run([sys.executable, str(SKILLS), "similar", "coding standards and style"], proj, home=home)
    here = run([sys.executable, str(AGENTS), "search", "python"], proj, home=home)
    there = run([sys.executable, str(AGENTS), "search", "python"], other, home=home)
    return {"skills.py similar finds a user-scope plugin skill as plugin:name":
            "style:coding-standards" in sim.stdout,
            "agents.py finds a project-scope plugin agent in its project": "pydev:python-developer" in here.stdout,
            "[control] and not in another project": "python-developer" not in there.stdout}


def launcher_cases(tmp: Path) -> dict:
    root = tmp / "launch"
    root.mkdir()
    bins = tmp / "bin"
    stub_dir = tmp / "WindowsApps"
    bins.mkdir()
    stub_dir.mkdir()
    real = sys.executable
    (bins / "python").symlink_to(real)
    stub = stub_dir / "python3"
    stub.write_text("#!/bin/sh\necho STORE-STUB\nexit 9009\n")
    stub.chmod(0o755)
    probe = "hooks/py"  # any script path works; ask the interpreter to name itself
    script = PLUGIN / "hooks/probes/_which.py"
    script.write_text("import sys; print(sys.executable)\n")
    try:
        sh = ["sh", str(LAUNCHER), str(script.relative_to(PLUGIN))]
        here = subprocess.run(sh, capture_output=True, text=True, timeout=30)
        env = dict(os.environ, PATH=f"{stub_dir}:{bins}:/usr/bin:/bin")
        win = subprocess.run(sh, capture_output=True, text=True, env=env, timeout=30)
        env2 = dict(os.environ, PATH=f"{tmp / 'empty'}")
        none = subprocess.run(["/bin/sh", str(LAUNCHER), probe], capture_output=True, text=True, env=env2, timeout=30)
        # The wiring with its script renamed away, fed a PreToolUse Read payload.
        read = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(root / "x")}})
        gone = subprocess.run(["sh", str(LAUNCHER), "hooks/missing_hook.py"], input=read,
                              capture_output=True, text=True, timeout=30)
    finally:
        script.unlink()
    return {"launcher runs the script with a working python": here.returncode == 0 and here.stdout.strip() != "",
            "launcher skips a WindowsApps python3 stub for python": win.returncode == 0
            and "STORE-STUB" not in win.stdout and win.stdout.strip() != "",
            "[control] no python at all: exits 0 with a note, never blocks": none.returncode == 0
            and "no python3 or python" in none.stderr,
            f"a missing hook script exits 0, not 2 (exit {gone.returncode})": gone.returncode == 0
            and "not found" in gone.stderr}


def main() -> int:
    checks: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for fn in (stop_hook_cases, context_cases, log_dir_cases, discovery_cases, launcher_cases):
            sub = tmp / fn.__name__
            sub.mkdir()
            checks.update(fn(sub))
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(checks.values())
    print(f"\n{passed}/{len(checks)} passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
