#!/usr/bin/env python3
"""PostToolUse(Bash) filter: keep verbose command output out of the main context.

The command already ran; this only changes what the MODEL sees, via `updatedToolOutput`.
It strips ANSI color codes and, if the output is long, keeps the first HEAD and last TAIL
lines with an elision marker noting how much was cut. Short, clean output passes through
untouched.

Each of stdout and stderr is cleaned and shortened on its own, and the rewrite keeps the
tool_response object's shape: the harness rejects any other shape (`claude --debug` logs
"updatedToolOutput that does not match Bash's output shape") and shows the original output.
Fails safe: if tool_response is not an object with output strings, it emits nothing (exit 0).
"""
from __future__ import annotations
import json
import re
import sys

HEAD = 80
TAIL = 40
MAX_LINES = 200
MAX_CHARS = 12_000
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def text_fields(resp) -> dict[str, str]:
    """The string fields of a Bash tool_response that carry output (stdout, stderr, ...)."""
    if not isinstance(resp, dict):
        return {}
    return {k: v for k, v in resp.items()
            if k in ("stdout", "stderr", "output", "content", "result") and isinstance(v, str) and v}


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    resp = data.get("tool_response")
    fields = text_fields(resp)
    if not fields:
        return 0

    # The harness accepts a rewrite only in the tool's own output shape: for Bash, the same
    # object with its stdout/stderr strings replaced. A bare string is rejected as
    # schema_invalid and the original output goes to the model unchanged.
    updated = dict(resp)
    for key, text in fields.items():
        cleaned = ANSI.sub("", text)
        lines = cleaned.splitlines()
        if len(lines) > MAX_LINES or len(cleaned) > MAX_CHARS:
            cleaned = shorten(cleaned, lines)
        updated[key] = cleaned
    if updated == resp:
        return 0  # short, clean output passes through untouched
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse", "updatedToolOutput": updated}}))
    return 0


def shorten(cleaned: str, lines: list[str]) -> str:
    """Elide the middle by lines, then by characters, so the result is always smaller.

    Line elision alone can't bound size: with few-but-wide lines (or one minified line) the
    head and tail windows overlap, and joining them would repeat the output. So lines are
    only elided when there are more than HEAD + TAIL of them, and whatever remains is then
    capped at MAX_CHARS by keeping its first and last characters.
    """
    out = cleaned
    if len(lines) > HEAD + TAIL:
        elided = len(lines) - HEAD - TAIL
        marker = (f"... [{elided} lines elided to save context — full output ran in the "
                  f"tool; re-run narrowed (grep/tail/--quiet) if you need the middle] ...")
        out = "\n".join([*lines[:HEAD], "", marker, "", *lines[-TAIL:]])
    if len(out) > MAX_CHARS:
        keep_head, keep_tail = MAX_CHARS * 2 // 3, MAX_CHARS // 3
        cut = len(out) - keep_head - keep_tail
        marker = (f"... [{cut} characters elided to save context — full output ran in the "
                  f"tool; re-run narrowed (grep/cut/--quiet) if you need the middle] ...")
        out = f"{out[:keep_head]}\n\n{marker}\n\n{out[-keep_tail:]}"
    return out


if __name__ == "__main__":
    raise SystemExit(main())
