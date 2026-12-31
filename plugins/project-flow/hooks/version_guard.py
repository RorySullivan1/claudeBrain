#!/usr/bin/env python3
"""PreToolUse(Bash) guard: nudge to keep .meta/version complete before a push.

Opt-in BY PRESENCE: if the project has no `.meta/version`, this is silent (it hasn't adopted
the version-labeling flow). It only speaks up when the file EXISTS but is incomplete (no
`version:` label, or no goals) and the command runs `git push`.

It never blocks: it emits only an `additionalContext` warning (no `permissionDecision`, so the
normal permission prompt still applies), so a push is never vetoed; the model just learns the
version isn't fully labeled. Fails safe: on any unexpected shape or error it prints nothing
and the push proceeds. Parsing is shared with the other hooks in `meta.py`.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import meta  # noqa: E402


def check(command: str, root: Path) -> str | None:
    """Advisory message for the dispatcher (`git_guards.py`), or None to stay silent."""
    if not meta.is_push(command):
        return None
    mv = root / ".meta" / "version"
    if not mv.is_file():
        return None  # project hasn't adopted version labeling: stay silent
    text = meta.read(mv)
    missing = []
    if not meta.version_label(text):
        missing.append("a `version:` label")
    if not meta.goals_present(text):
        missing.append("at least one goal under `## Goals`")
    if not missing:
        return None
    return (".meta/version exists but is missing " + " and ".join(missing) + ". This push "
            "isn't fully labeled: consider `/version-set` so the PR can be named from the "
            "version's goals (`/version-ship`).")


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        command = (data.get("tool_input") or {}).get("command") or ""
        msg = check(command, meta.project_root())
    except Exception:
        return 0
    if msg:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": msg}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
