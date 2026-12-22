#!/usr/bin/env python3
"""Probe project-flow's hooks the way the harness runs them.

    python3 plugins/project-flow/hooks/probes/probe_fixes.py

Every case runs the command that `hooks.json` wires (through the `hooks/py` launcher, with
`${CLAUDE_PLUGIN_ROOT}` filled in and the payload on stdin) against a planted project:

- the push guard fires on every real `git push` (`git -C dir push`, `FOO=1 git push`, a push
  on its own line) and on nothing that only mentions one (`echo`, `--grep`, a commit message);
- goals written as `*` or numbered bullets count;
- SessionStart prints `.meta/planned-features.md` (without its comments) when it exists and the
  `.meta/version` cursor with its issue, flags a `now` row with no epic, stays bounded when the
  file outgrows its 15 rows, never prints a `<label>` placeholder as the active version, and
  says nothing in a project with neither file (a leftover `.meta/roadmap/` included);
- no hook is wired to a bare `python`, which stock macOS lacks, and a missing script exits 0
  instead of 2 (which would block every Bash call).

Every case not marked (control) outside session_start fails on the code before its fix. In
session_start, 7 of the 12 cases fail on 0.6.0's roadmap_status.py, which read only
`.meta/roadmap/INDEX.md`; the rest are controls or guard bounds it also kept. The controls prove that a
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


def project(tmp: Path, name: str, version: str | None, planned: str | None = None) -> Path:
    root = tmp / name
    (root / ".meta").mkdir(parents=True)
    if version is not None:
        (root / ".meta" / "version").write_text(version, encoding="utf-8")
    if planned is not None:
        (root / ".meta" / "planned-features.md").write_text(planned, encoding="utf-8")
    return root


def vfile(label: str, status: str, goal: str = "- g", issue: str = "") -> str:
    return f"# version: {label}\nstatus: {status}\nissue: {issue}\n\n## Goals\n{goal}\n"


HEADER = "| Feature | Why | Horizon | Status |\n|---|---|---|---|\n"


def features(rows: list[str]) -> str:
    return ("# Planned features\n\n<!-- One row per feature. Rules: project-flow's "
            "references/planned-features.md -->\n\nShip the add-in.\n\n" + HEADER
            + "\n".join(rows) + "\n")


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


def goals(tmp: Path) -> dict:
    star = project(tmp, "star", vfile("v1.0.0", "in-progress", "* g"))
    numbered = project(tmp, "num", vfile("v1.0.0", "in-progress", "1. g"))
    empty = project(tmp, "empty", vfile("v1.0.0", "in-progress", "-"))
    complete = project(tmp, "complete", vfile("0.2.0", "in-progress"))
    return {
        "`* g` goal counts": guard(star, "git push") == "",
        "`1. g` goal counts": guard(numbered, "git push") == "",
        "empty goal bullet still warns (control)": "goal" in guard(empty, "git push"),
        "a complete version without a `v` is silent": guard(complete, "git push") == "",
    }


def session_start(tmp: Path) -> dict:
    rows = ["| Ribbon and task pane | Run pricing from Excel | now | epic #41 |",
            "| Live market data | Prices refresh unpasted | later | idea |"]
    both = run("SessionStart", project(tmp, "both", vfile("v0.3.0", "in-progress", issue="#94"),
                                       features(rows)))
    only_planned = run("SessionStart", project(tmp, "planned", None, features(rows)))
    only_version = run("SessionStart", project(tmp, "version", vfile("v0.3.0", "in-progress")))
    stale_now = run("SessionStart", project(tmp, "stale", None, features(
        rows + ["| Error diagnostics | Support can read a log | now | idea |"])))
    big = run("SessionStart", project(tmp, "big", vfile("v0.2.0", "in-progress"), features(
        [f"| filler {i} | why | later | idea |" for i in range(3000)])))
    placeholder = run("SessionStart", project(tmp, "ph", "# version: <label>\nstatus: planned\n",
                                              features(rows)))
    old_map = project(tmp, "oldmap", None)
    (old_map / ".meta" / "roadmap").mkdir()
    (old_map / ".meta" / "roadmap" / "INDEX.md").write_text("| v0.1.0 | 01 | g | planned |\n")
    bare = tmp / "bare"
    bare.mkdir()
    return {
        "planned features present: the table is printed": rows[0] in both and rows[1] in both,
        "the cursor line names the version, status and issue":
            "Active version (.meta/version): v0.3.0 (in-progress, issue #94)" in both,
        "the file's HTML comment is not printed": "<!--" not in both and "Rules:" not in both,
        "planned features without .meta/version: table, no cursor line":
            rows[0] in only_planned and "Active version" not in only_planned,
        "planned features absent: the cursor line alone":
            "Active version" in only_version and "Planned features" not in only_version,
        "a `now` row still at `idea` is drift": "Drift:" in stale_now and "Error diagnostics" in stale_now,
        "no drift line when every `now` row has an epic (control)": "Drift:" not in both,
        f"3,000-row file prints under 4,000 chars (printed {len(big):,})": len(big) < 4000,
        "the clipped file points at itself": "Read `.meta/planned-features.md`" in big,
        "`<label>` placeholder is not an active version": "Active version" not in placeholder,
        "a leftover .meta/roadmap/ alone prints nothing": run("SessionStart", old_map) == "",
        "neither file: no output (control)": run("SessionStart", bare) == "",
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
        for fn in (push_detection, goals, session_start, launcher):
            for name, ok in fn(tmp).items():
                print(f"{'PASS' if ok else 'FAIL'}  {fn.__name__}: {name}")
                failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
