#!/usr/bin/env python3
"""PreToolUse(Bash) guard: warn when the version cursor has drifted from the roadmap.

Opt-in BY PRESENCE: silent unless the project has BOTH a `.meta/roadmap/INDEX.md` (it has
adopted the development-map flow) and a `.meta/version` with a label. It only speaks up at
`git push` time, and only when the cursor (`.meta/version`) and the map (`.meta/roadmap/`)
disagree: shipping a version the roadmap doesn't list, one the INDEX still marks `planned`
while it's in progress, one the version marks `shipped` but the INDEX does not, or one the
INDEX marks `shipped` while the version still says in-progress. The comparison is
`meta.drift()`, which `roadmap_status.py` also prints at session start.

Like `version_guard.py` it NEVER blocks: it emits only an `additionalContext` nudge (no
`permissionDecision`, so the normal permission prompt still applies). Fails safe: on any
unexpected shape or error it prints nothing and the push proceeds.

Parallel work: the check is per-version and stays correct with a second version in flight in
another worktree. `.meta/version` and `memory/INDEX.md` are the single-cursor files; see
`probes/PROBES.md`.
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
    return meta.drift(root) or None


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
