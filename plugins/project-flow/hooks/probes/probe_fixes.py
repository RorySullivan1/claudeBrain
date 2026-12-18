#!/usr/bin/env python3
"""Probe project-flow's hooks the way the harness runs them.

    python3 plugins/project-flow/hooks/probes/probe_fixes.py

Every case runs the command that `hooks.json` wires (through the `hooks/py` launcher, with
`${CLAUDE_PLUGIN_ROOT}` filled in and the payload on stdin) against a planted project:

- the push guards fire on every real `git push` (`git -C dir push`, `FOO=1 git push`, a push
  on its own line) and on nothing that only mentions one (`echo`, `--grep`, a commit message);
- `.meta/version` labels match INDEX rows with or without the `v` and through markdown;
- goals written as `*` or numbered bullets count;
- an INDEX that marks a version shipped while `.meta/version` is still in progress is drift;
- SessionStart output stays bounded when the INDEX outgrows one screen, prints drift, and
  never prints a `<label>` placeholder as the active version;
- no hook is wired to a bare `python`, which stock macOS lacks, and a missing script exits 0
  instead of 2 (which would block every Bash call).

Every case not marked (control) fails on the code before its fix. The controls prove that a
silent result is not just a broken hook.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]


def wired(event: str) -> str:
    return HOOKS[event][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))


def run(event: str, root: Path, payload: dict | None = None) -> str:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
    proc = subprocess.run(wired(event), shell=True, input=json.dumps(payload or {}),
                          capture_output=True, text=True, env=env, cwd=root, timeout=60)
    if proc.returncode != 0:
        return f"<exit {proc.returncode}: {proc.stderr.strip()}>"
    return proc.stdout


def guard(root: Path, command: str) -> str:
    out = run("PreToolUse", root, {"tool_name": "Bash", "tool_input": {"command": command}})
    if not out.strip():
        return ""
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError):
        return f"<unparseable: {out!r}>"


def project(tmp: Path, name: str, version: str | None, rows: list[str] | None) -> Path:
    root = tmp / name
    (root / ".meta" / "roadmap").mkdir(parents=True)
    if version is not None:
        (root / ".meta" / "version").write_text(version, encoding="utf-8")
    if rows is not None:
        table = "| Version | Stage | Goal | Status |\n|---|---|---|---|\n" + "\n".join(rows)
        (root / ".meta" / "roadmap" / "INDEX.md").write_text(
            f"# Development Map\n\n## Versions\n{table}\n", encoding="utf-8")
    return root


def vfile(label: str, status: str, goal: str = "- g") -> str:
    return f"# version: {label}\nstatus: {status}\n\n## Goals\n{goal}\n"


def push_detection(tmp: Path) -> dict:
    # Incomplete version file: version_guard speaks on every push, so silence means "not a push".
    root = project(tmp, "push", "# version: v1.0.0\nstatus: in-progress\n", None)
    pushes = ["git push", "git -C . push origin main", "FOO=1 git push", "cd sub && git push",
              "git add -A\ngit push -u origin x", 'git push origin "x']
    mentions = ["echo 'next: git push'", "git log --grep 'git push'",
                'git commit -m "then git push"', "grep -rn 'git push' docs/"]
    cases = {f"warns on `{c!r}`" + (" (control)" if c == "git push" else ""): bool(guard(root, c))
             for c in pushes}
    cases.update({f"silent on `{c!r}`": guard(root, c) == "" for c in mentions})
    return cases


def label_matching(tmp: Path) -> dict:
    rows = ["| v0.1.0 | 01 | g | shipped |", "| v0.2.0 | 01 | g | in-progress ← cursor |"]
    no_v = project(tmp, "nov", vfile("0.2.0", "in-progress"), rows)
    no_v_drift = project(tmp, "novd", vfile("0.2.0", "in-progress"),
                         ["| v0.2.0 | 01 | g | planned |"])
    # Planned rows: the guard must read the marked-up cell to warn at all.
    bold = project(tmp, "bold", vfile("v0.2.0", "in-progress"),
                   ["| **v0.2.0** | 01 | g | planned |"])
    link = project(tmp, "link", vfile("v0.2.0", "in-progress"),
                   ["| [v0.2.0](stages/01-core/v0.2.0.md) | 01 | g | planned |"])
    unlisted = project(tmp, "unlisted", vfile("v0.9.0", "in-progress"), rows)
    return {
        "`0.2.0` matches INDEX row `v0.2.0`": guard(no_v, "git push") == "",
        "`0.2.0` still warns on real drift (control)": "planned" in guard(no_v_drift, "git push"),
        "`**v0.2.0**` cell is read": "planned" in guard(bold, "git push"),
        "`[v0.2.0](…)` cell is read": "planned" in guard(link, "git push"),
        "unlisted version warns (control)": "isn't listed" in guard(unlisted, "git push"),
    }


def goals_and_drift(tmp: Path) -> dict:
    row = ["| v1.0.0 | 01 | g | in-progress |"]
    star = project(tmp, "star", vfile("v1.0.0", "in-progress", "* g"), row)
    numbered = project(tmp, "num", vfile("v1.0.0", "in-progress", "1. g"), row)
    empty = project(tmp, "empty", vfile("v1.0.0", "in-progress", "-"), row)
    stale = project(tmp, "stale", vfile("v1.0.0", "in-progress"),
                    ["| v1.0.0 | 01 | g | shipped |"])
    agree = project(tmp, "agree", vfile("v1.0.0", "shipped"), ["| v1.0.0 | 01 | g | shipped |"])
    return {
        "`* g` goal counts": guard(star, "git push") == "",
        "`1. g` goal counts": guard(numbered, "git push") == "",
        "empty goal bullet still warns (control)": "goal" in guard(empty, "git push"),
        "INDEX shipped + version in-progress warns": "in-progress" in guard(stale, "git push"),
        "shipped on both sides is silent (control)": guard(agree, "git push") == "",
    }


def session_start(tmp: Path) -> dict:
    big = project(tmp, "big", vfile("v0.2.0", "in-progress"),
                  ["| v0.2.0 | 01 | g | in-progress |"]
                  + [f"| filler {i} | x | y | z |" for i in range(3000)])
    big_out = run("SessionStart", big)
    placeholder = project(tmp, "ph", "# version: <label>\nstatus: planned\n",
                          ["| v0.1.0 | 01 | g | planned |"])
    drifted = project(tmp, "drift", vfile("v0.1.0", "in-progress"), ["| v0.1.0 | 01 | g | planned |"])
    bare = tmp / "bare"
    bare.mkdir()
    return {
        f"3,000-row INDEX prints under 7,000 chars (printed {len(big_out):,})": len(big_out) < 7000,
        "clipped INDEX points at the file": "Read `.meta/roadmap/INDEX.md`" in big_out,
        "small INDEX prints whole (control)": "| v0.1.0 | 01 | g | planned |" in run("SessionStart", placeholder),
        "`<label>` placeholder is not an active version": "Active version" not in run("SessionStart", placeholder),
        "drift is printed at session start": "Drift:" in run("SessionStart", drifted),
        "bare project prints nothing (control)": run("SessionStart", bare) == "",
    }


def launcher(tmp: Path) -> dict:
    commands = [h["command"] for groups in HOOKS.values() for g in groups for h in g["hooks"]]
    bare = tmp / "launcher"
    bare.mkdir()
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})
    missing = wired("PreToolUse").replace("git_guards.py", "missing_hook.py")
    gone = subprocess.run(missing, shell=True, input=payload, capture_output=True, text=True,
                          env=dict(os.environ, CLAUDE_PROJECT_DIR=str(bare)), cwd=bare, timeout=60)
    return {"every hook runs through hooks/py, none through a bare `python`":
            all(c.startswith('sh "${CLAUDE_PLUGIN_ROOT}/hooks/py" ') for c in commands)
            and shutil.which("sh") is not None,
            f"a missing hook script exits 0, not 2 (exit {gone.returncode})": gone.returncode == 0,
            "the PreToolUse wiring on a bare project exits 0 (control)":
            run("PreToolUse", bare, json.loads(payload)) == ""}


def main() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for fn in (push_detection, label_matching, goals_and_drift, session_start, launcher):
            for name, ok in fn(tmp).items():
                print(f"{'PASS' if ok else 'FAIL'}  {fn.__name__}: {name}")
                failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
