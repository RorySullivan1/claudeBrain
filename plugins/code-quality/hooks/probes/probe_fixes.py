#!/usr/bin/env python3
"""Probe code-quality's prose-budget hook the way the harness runs it.

    python3 plugins/code-quality/hooks/probes/probe_fixes.py

Every hook case runs the command that `hooks.json` wires (`${CLAUDE_PLUGIN_ROOT}` filled in, an
Edit payload on stdin, `CLAUDE_PROJECT_DIR` set) against a planted project:

- the note reaches Claude: a PostToolUse hook's plain stdout goes only to the transcript, so
  the note must be `hookSpecificOutput.additionalContext`;
- the edited file is found however it is spelled: with a UTF-8 byte-order mark, through a
  symlinked project dir, or as a path relative to the project rather than the hook's cwd;
- the hook reports only what the gate (`scan_tree`) would measure: nothing outside the
  `include` roots or under a skipped folder, and the gate still measures a project that
  itself lives under a folder named `build/` or `dist/`;
- a JSON `true` is not read as a cap of 1;
- the hook runs through `hooks/py`, never a bare `python` (stock macOS has none), a missing
  script exits 0 instead of 2, and the prose-auditor imports the measurer from the plugin.

Every case not marked (control) fails on the 0.1.0 hook. The controls prove that a silent
result is not just a broken hook.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
ENTRY = HOOKS["PostToolUse"][0]["hooks"][0]

#: A function whose docstring runs four lines, over a budget of 2 and under the default 15.
WORDY = 'def f():\n    """a\n    b\n    c\n    """\n'


def wired() -> str:
    """The shell command the harness runs, with `args` appended if the entry uses exec form."""
    parts = [ENTRY["command"]] + [shlex.quote(a) for a in ENTRY.get("args", [])]
    return " ".join(parts).replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))


def run(project: Path | str, file_path: str, cwd: Path | None = None,
        wiring: str | None = None) -> tuple[int, str]:
    payload = {"tool_name": "Edit", "tool_input": {"file_path": file_path}}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
    proc = subprocess.run(wiring or wired(), shell=True, input=json.dumps(payload),
                          capture_output=True, text=True, env=env, cwd=cwd or project, timeout=60)
    return proc.returncode, proc.stdout


def note(project: Path | str, file_path: str, cwd: Path | None = None) -> str:
    """What the hook said, from either output form, so a path case fails only on its own defect."""
    code, out = run(project, file_path, cwd)
    if code != 0:
        return f"<exit {code}>"
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return out


def project(tmp: Path, name: str, config: dict | None = None) -> Path:
    root = tmp / name
    (root / ".claude").mkdir(parents=True)
    if config is not None:
        (root / ".claude" / "prose-budget.json").write_text(json.dumps(config), encoding="utf-8")
    return root


def write(path: Path, text: str, bom: bool = False) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8-sig" if bom else "utf-8")
    return str(path)


def delivery(tmp: Path) -> dict:
    root = project(tmp, "delivery", {"function": 2})
    wordy = write(root / "wordy.py", WORDY)
    code, out = run(root, wordy)
    try:
        context = json.loads(out)["hookSpecificOutput"]
        delivered = (context["hookEventName"] == "PostToolUse"
                     and "function f" in context["additionalContext"])
    except (ValueError, KeyError, TypeError):
        delivered = False
    lean = write(root / "lean.py", 'def f():\n    """One line."""\n')
    off = project(tmp, "not-adopted")
    return {
        "an over-budget note arrives as PostToolUse additionalContext": code == 0 and delivered,
        "an over-budget function is reported (control)": "function f" in note(root, wordy),
        "a file within budget is silent (control)": note(root, lean) == "",
        "a project with no prose-budget.json is silent (control)":
            note(off, write(off / "wordy.py", WORDY)) == "",
    }


def paths(tmp: Path) -> dict:
    root = project(tmp, "paths", {"function": 2})
    write(root / "wordy.py", WORDY)
    bom = write(root / "bom.py", WORDY, bom=True)
    link = tmp / "paths-link"
    link.symlink_to(root, target_is_directory=True)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    outside = write(tmp / "outside.py", WORDY)
    return {
        "a file saved with a UTF-8 byte-order mark is measured": "function f" in note(root, bom),
        "a project dir spelled through a symlink still matches the real file path":
            "function f" in note(link, str(root / "wordy.py"), cwd=root),
        "a relative file_path is read from the project, not the hook's cwd":
            "function f" in note(root, "wordy.py", cwd=elsewhere),
        "a file outside the project is silent (control)": note(root, outside) == "",
    }


def scope(tmp: Path) -> dict:
    root = project(tmp, "scope", {"function": 2, "include": ["src"]})
    inside = write(root / "src" / "a.py", WORDY)
    beside = write(root / "scripts" / "b.py", WORDY)
    skipped = project(tmp, "skipped", {"function": 2})
    vendored = write(skipped / "venv" / "lib" / "c.py", WORDY)
    nested = project(tmp / "build", "nested", {"function": 2})
    write(nested / "d.py", WORDY)
    gate = subprocess.run(
        [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; "
         "import prose_budget; print([f.path for f in prose_budget.scan_tree(Path(sys.argv[2]))])",
         str(PLUGIN / "hooks"), str(nested)],
        capture_output=True, text=True, timeout=60).stdout.strip()
    return {
        "a file outside the `include` roots is silent, as the gate skips it":
            note(root, beside) == "",
        "a file under a skipped folder (venv/) is silent, as the gate skips it":
            note(skipped, vendored) == "",
        "the gate measures a project that itself lives under build/": gate == "['d.py']",
        "a file inside the `include` roots is reported (control)": "function f" in note(root, inside),
    }


def config(tmp: Path) -> dict:
    flag = project(tmp, "flag", {"function": True})
    short = write(flag / "short.py", 'def f():\n    """a\n    b"""\n')
    capped = project(tmp, "capped", {"function": 1})
    return {
        "`\"function\": true` is ignored, not read as a cap of 1": note(flag, short) == "",
        "`\"function\": 1` is a cap of 1 (control)":
            "function f" in note(capped, write(capped / "short.py", 'def f():\n    """a\n    b"""\n')),
    }


def launcher(tmp: Path) -> dict:
    root = project(tmp, "launcher", {"function": 2})
    wordy = write(root / "wordy.py", WORDY)
    code, _ = run(root, wordy, wiring=wired().replace("prose_budget.py", "missing_hook.py"))
    commands = [h for groups in HOOKS.values() for g in groups for h in g["hooks"]]
    auditor = (PLUGIN / "agents" / "prose-auditor.md").read_text(encoding="utf-8")
    imports = re.findall(r"sys\.path\.insert\(0, '([^']+)'\)", auditor)
    return {
        "every hook runs through hooks/py, none through a bare `python`":
            all(h["command"].startswith('sh "${CLAUDE_PLUGIN_ROOT}/hooks/py" ') and "args" not in h
                for h in commands) and shutil.which("sh") is not None,
        f"a missing hook script exits 0, not 2 (exit {code})": code == 0,
        "the prose-auditor imports the measurer from the plugin, not the project":
            bool(imports) and all(
                (Path(p.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))) / "prose_budget.py").is_file()
                and p.startswith("${CLAUDE_PLUGIN_ROOT}") for p in imports),
    }


def main() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for fn in (delivery, paths, scope, config, launcher):
            for name, ok in fn(tmp).items():
                print(f"{'PASS' if ok else 'FAIL'}  {fn.__name__}: {name}")
                failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
