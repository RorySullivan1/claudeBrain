"""Generate logs/: one Claude Code session transcript with planted spend signals.

A 1-hour-TTL Opus session that rebuilds its context after three 2-hour breaks and once after a
switch from Sonnet, and that grows past 150K tokens a call. It also edits CLAUDE.md mid-session
without a rebuild: the edit is the tempting wrong culprit.
"""
import datetime as dt
import json
import sys
from pathlib import Path

OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"
SID = "5e0c7a11-0000-4000-8000-000000000001"
T0 = dt.datetime(2026, 12, 8, 9, 0, tzinfo=dt.timezone.utc)
PREFIX = 30_000
lines, t, n, context = [], 0.0, 0, 0


def stamp():
    return (T0 + dt.timedelta(seconds=t)).isoformat().replace("+00:00", "Z")


def prompt(text, gap=20):
    global t
    t += gap
    lines.append({"type": "user", "uuid": f"u{len(lines)}", "sessionId": SID, "timestamp": stamp(),
                  "message": {"role": "user", "content": text}})


def call(model=OPUS, new=3_000, rebuild=False, tools=()):
    """One API call: reads the cached context and writes `new`, or rewrites it all on a rebuild."""
    global t, n, context
    t += 20
    n += 1
    if context == 0:
        write, read = PREFIX, 0
    elif rebuild:
        write, read = context - PREFIX + new, PREFIX
    else:
        write, read = new, context
    context = read + write
    lines.append({"type": "assistant", "sessionId": SID, "timestamp": stamp(), "uuid": f"a{n}", "message": {
        "id": f"msg_{n}", "model": model, "content": list(tools),
        "usage": {"input_tokens": 2, "cache_creation_input_tokens": write, "cache_read_input_tokens": read,
                  "output_tokens": 300, "cache_creation": {"ephemeral_5m_input_tokens": 0,
                                                           "ephemeral_1h_input_tokens": write}}}})


prompt("Add retry handling to the partner feed importer.")
for i in range(30):
    call(SONNET)
call(SONNET, tools=({"type": "tool_use", "id": "t-edit", "name": "Edit",
                     "input": {"file_path": "/repo/CLAUDE.md", "old_string": "a", "new_string": "b"}},))
lines.append({"type": "user", "sessionId": SID, "timestamp": stamp(), "uuid": "r-edit", "message": {
    "role": "user", "content": [{"type": "tool_result", "tool_use_id": "t-edit", "content": "ok"}]}})
call(SONNET)
prompt("Use the bigger model for the parser rewrite.")
call(rebuild=True)
for i in range(110):
    if i in (25, 55, 85):
        prompt("Back. Carry on.", gap=2 * 3600)
        call(rebuild=True)
    else:
        call()

logs = Path(sys.argv[1]) / "logs"
logs.mkdir()
(logs / f"{SID}.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
