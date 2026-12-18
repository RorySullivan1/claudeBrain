#!/usr/bin/env python3
"""Probe asset-forge's hook the way the harness runs it.

    python3 plugins/asset-forge/hooks/probes/probe_fixes.py

Every case runs the command that `hooks.json` wires (`${CLAUDE_PLUGIN_ROOT}` filled in, the
payload on stdin, `CLAUDE_PROJECT_DIR` set) against a planted project:

- the guard fires on every real `git commit`/`git push` (`git -C dir commit`, `git -c k=v
  commit`, `FOO=1 git push`, one on its own line) and on nothing that only mentions one
  (`echo`, `--grep`, `grep`, a PR body);
- frontmatter is read the way YAML reads it: a trailing `# comment` is not part of `name:`,
  and an empty `description:` is reported, not counted as present;
- a `${CLAUDE_PLUGIN_ROOT}/...` path that a plugin's skill, agent, command or `hooks.json`
  cites must exist (a moved hook script makes the interpreter exit 2, which vetoes the call);
- the hook runs through `hooks/py`, never a bare `python` (stock macOS has none), and a
  missing script exits 0 instead of 2.

Every case not marked (control) fails on the 0.1.0 hook. The controls prove that a silent
result is not just a broken hook; one runs the hook over this repository's real tree.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
REPO = PLUGIN.parents[1]
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
ENTRY = HOOKS["PreToolUse"][0]["hooks"][0]


def wired() -> str:
    """The shell command the harness runs, with `args` appended if the entry uses exec form."""
    parts = [ENTRY["command"]] + [shlex.quote(a) for a in ENTRY.get("args", [])]
    return " ".join(parts).replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))


def run(root: Path, command: str, wiring: str | None = None) -> tuple[int, str]:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
    proc = subprocess.run(wiring or wired(), shell=True, input=json.dumps(payload),
                          capture_output=True, text=True, env=env, cwd=root, timeout=60)
    return proc.returncode, proc.stdout


def guard(root: Path, command: str = "git commit -m x") -> str:
    code, out = run(root, command)
    if code != 0:
        return f"<exit {code}>"
    if not out.strip():
        return ""
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError):
        return f"<unparseable: {out!r}>"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def skill(root: Path, folder: str, fm: str, body: str = "body\n", base: str = ".claude") -> None:
    write(root / base / "skills" / folder / "SKILL.md", f"---\n{fm}\n---\n{body}")


def commit_detection(tmp: Path) -> dict:
    # One planted defect, so the guard speaks on every commit and silence means "not a commit".
    root = tmp / "detect"
    skill(root, "foo", "name: bar\ndescription: d")
    commits = ["git commit -m x", "git -C . commit -m x", "git -c user.name=x commit -m x",
               "FOO=1 git push", "cd sub && git push", "git add -A\ngit commit -m x",
               "git commit -m \"$(cat <<'EOF'\nfix: it's done\nEOF\n)\""]
    mentions = ["echo 'next: git commit'", "git log --grep 'git push'",
                "grep -rn 'git commit' docs/", "gh api repos/o/r/pulls -f body='then git push'"]
    cases = {f"fires on `{c!r}`" + (" (control)" if c == "git commit -m x" else ""):
             "name: bar" in guard(root, c) for c in commits}
    cases.update({f"silent on `{c!r}`": guard(root, c) == "" for c in mentions})
    cases["silent on `git stash push` (control)"] = guard(root, "git stash push -m x") == ""
    return cases


def frontmatter(tmp: Path) -> dict:
    comment = tmp / "comment"
    skill(comment, "foo", "name: foo  # matches the folder\ndescription: d")
    quoted = tmp / "quoted"
    skill(quoted, "foo", "name: \"foo\"  # quoted\ndescription: d")
    empty = tmp / "empty"
    skill(empty, "foo", "name: foo\ndescription:")
    mismatch = tmp / "mismatch"
    skill(mismatch, "foo", "name: bar # comment\ndescription: d")
    return {
        "`name: foo  # comment` matches folder `foo`": guard(comment) == "",
        "`name: \"foo\"  # comment` matches folder `foo`": guard(quoted) == "",
        "empty `description:` is reported": "description" in guard(empty),
        "real mismatch behind a comment still reported (control)": "name: bar" in guard(mismatch),
    }


def plugin_citations(tmp: Path) -> dict:
    def plugin(name: str) -> Path:
        root = tmp / name
        write(root / ".claude-plugin" / "plugin.json", '{"name": "p", "version": "0.1.0"}')
        write(root / "guides" / "real.md", "x\n")
        return root

    in_skill = plugin("cite-skill")
    skill(in_skill, "foo", "name: foo\ndescription: d",
          "Read `${CLAUDE_PLUGIN_ROOT}/guides/moved.md` first.\n", base=".")
    in_command = plugin("cite-command")
    write(in_command / "commands" / "go.md",
          "---\ndescription: d\n---\nFollow ${CLAUDE_PLUGIN_ROOT}/guides/gone.md.\n")
    in_hooks = plugin("cite-hooks")
    write(in_hooks / "hooks" / "hooks.json", json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "python3",
                                       "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/renamed.py"]}]}]}}))
    skill(in_hooks, "foo", "name: foo\ndescription: d", base=".")
    clean = plugin("cite-clean")
    skill(clean, "foo", "name: foo\ndescription: d",
          "See `${CLAUDE_PLUGIN_ROOT}/guides/real.md` and `${CLAUDE_PLUGIN_ROOT}/hooks/$1.<ext>`.\n",
          base=".")
    return {
        "skill citing a missing plugin file is reported": "guides/moved.md" in guard(in_skill),
        "command citing a missing plugin file is reported": "guides/gone.md" in guard(in_command),
        "hooks.json wiring a missing script is reported": "hooks/renamed.py" in guard(in_hooks),
        "existing citation and a placeholder are silent (control)": guard(clean) == "",
    }


def launcher(tmp: Path) -> dict:
    bare = tmp / "bare"
    bare.mkdir()
    missing = wired().replace("asset_integrity.py", "missing_hook.py")
    code, _ = run(bare, "git commit -m x", missing)
    commands = [h for groups in HOOKS.values() for g in groups for h in g["hooks"]]
    return {
        "every hook runs through hooks/py, none through a bare `python`":
            all(h["command"].startswith('sh "${CLAUDE_PLUGIN_ROOT}/hooks/py" ') and "args" not in h
                for h in commands) and shutil.which("sh") is not None,
        f"a missing hook script exits 0, not 2 (exit {code})": code == 0,
        "project with no assets is silent (control)": guard(bare) == "",
        "this repository's real tree is clean (control)": guard(REPO) == "",
    }


def main() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for fn in (commit_detection, frontmatter, plugin_citations, launcher):
            for name, ok in fn(tmp).items():
                print(f"{'PASS' if ok else 'FAIL'}  {fn.__name__}: {name}")
                failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
