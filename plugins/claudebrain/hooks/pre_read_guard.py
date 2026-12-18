#!/usr/bin/env python3
"""PreToolUse(Read) guard: stop an accidental whole-file slurp of a very large file.

If the model issues a Read with no `limit` and no `offset` against a file bigger than
the byte threshold, this rewrites the input to read only the first MAX_LINES lines and
tells the model how to get more. It NEVER touches reads where the model set an explicit
limit/offset (that's intentional paging), and it no-ops on normal-sized files.

Correctness note: this trades completeness for context safety. The threshold is high so
it only fires on genuinely huge files, and the truncation is announced so the model can
re-read a specific slice. Tune THRESHOLD_BYTES / MAX_LINES or remove the hook if you'd
rather never auto-limit. Fails safe: any error → no change, read proceeds.

EXEMPT_DIRS is not a tuning knob in the same sense — see the comment on it. A project sets
its own in `.claude/claudebrain.json` (the installed plugin is replaced on update, so the
setting lives in the project):

    {"read_guard": {"exempt_dirs": ["src", "lib"], "threshold_bytes": 60000, "max_lines": 1500}}

Each key is optional and replaces the default below. Images, PDFs and notebooks are never
capped: the Read tool renders them by page or cell, not by line.
"""
import json
import os
import sys
from pathlib import Path

THRESHOLD_BYTES = 60_000   # only act on files larger than this (~15k tokens)
MAX_LINES = 1500           # lines to keep when we do cap

# Never cap a read of the authoritative source. A partial view of the one file that DEFINES
# the system is how a truncated read becomes a wrong change — and where the feedback loop is
# slow or lossy (a manual hand-off, a deploy, a human reporting "it didn't work"), that is
# undiagnosable. Pay the tokens. Set this per project; ("src", "schema") suits a repo whose
# golden source lives there. Empty tuple = guard everything.
EXEMPT_DIRS: tuple[str, ...] = ("src", "schema")

# Read renders these itself (pages, cells, pixels); a line cap means nothing for them.
NOT_LINES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".svgz", ".pdf", ".ipynb"}


def settings(root: Path) -> tuple[int, int, tuple[str, ...]]:
    """(threshold_bytes, max_lines, exempt_dirs) from .claude/claudebrain.json, else defaults."""
    try:
        cfg = json.loads((root / ".claude" / "claudebrain.json").read_text(encoding="utf-8"))
        rg = cfg.get("read_guard") or {}
    except (OSError, ValueError, AttributeError):
        rg = {}
    if not isinstance(rg, dict):
        rg = {}
    exempt = rg.get("exempt_dirs", EXEMPT_DIRS)
    return (int(rg.get("threshold_bytes", THRESHOLD_BYTES)), int(rg.get("max_lines", MAX_LINES)),
            tuple(exempt) if isinstance(exempt, (list, tuple)) else EXEMPT_DIRS)


def count_lines(p: Path, stop_after: int) -> int:
    """Newlines + 1, read in chunks, stopping early once past stop_after. 0 for a binary file
    (a NUL byte in the first chunk), which has no lines to cap."""
    n = 1
    with p.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            if n == 1 and b"\0" in chunk:
                return 0
            n += chunk.count(b"\n")
            if n > stop_after:
                break
    return n


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Read":
        return 0
    ti = data.get("tool_input") or {}
    # Respect explicit paging intent.
    if ti.get("limit") or ti.get("offset"):
        return 0
    fp = ti.get("file_path")
    if not fp:
        return 0
    p = Path(fp)
    if p.suffix.lower() in NOT_LINES:
        return 0
    try:
        size = p.stat().st_size
    except OSError:
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR", "."))
    threshold, max_lines, exempt = settings(root)
    if size <= threshold:
        return 0
    try:
        parts = p.resolve().relative_to(root.resolve()).parts
    except (OSError, ValueError):
        parts = p.parts
    if parts and parts[0] in exempt:
        return 0
    try:
        line_count = count_lines(p, max_lines)
    except OSError:
        return 0
    if line_count <= max_lines:
        return 0

    new_input = dict(ti)
    new_input["offset"] = 1
    new_input["limit"] = max_lines
    approx_tok = round(size / 4 / 1000, 1)
    msg = (f"Read auto-limited to the first {max_lines} lines: "
           f"{fp} is ~{approx_tok}k tokens and reading it whole would crowd the main "
           f"context. Re-read with an explicit offset/limit for a specific section, or "
           f"delegate analysis of the full file to the token-manager agent.")
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            # No permissionDecision: the capped read still goes through the normal permission
            # flow. "allow" would auto-approve reads (e.g. of files outside the project).
            "updatedInput": new_input,
            "additionalContext": msg,
        }
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
