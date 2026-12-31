#!/usr/bin/env python
"""session-memory — file-based project memory for Claude Code.

A small CLI that owns the mechanics of the session-memory skill: scaffolding
timestamped session logs, searching/listing them, printing the auto-loaded INDEX,
and backing the lifecycle hooks (SessionStart / PreCompact / Stop / UserPromptSubmit).

Stdlib only. The project root is resolved from $CLAUDE_PROJECT_DIR (set by Claude
Code) with a fallback to the current working directory, so the same script works
unchanged in any project that vendors it.

On macOS/Linux invoke with `python3`; on Windows use `python`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
import sys
from datetime import datetime
from pathlib import Path

# How Claude should invoke this script: its real location, wherever the plugin is installed.
SCRIPT = f"{'python' if os.name == 'nt' else 'python3'} {Path(__file__).resolve()}"

# --- paths -----------------------------------------------------------------

def project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())

def memory_dir() -> Path:
    return project_root() / ".claude" / "memory"

def sessions_dir() -> Path:
    return memory_dir() / "sessions"

def index_path() -> Path:
    return memory_dir() / "INDEX.md"

# --- templates -------------------------------------------------------------

INDEX_TEMPLATE = """\
# MEMORY INDEX  ·  keep ≤ ~80 lines, ≤ ~200 chars per line

## State            (rewrite in place — current truth only, ≤ ~10 lines)
-

## Decisions        (append-only; supersede, never delete)
-

## Threads          (open items; remove when closed)
-

## Log              (append-only pointers)
-
"""

SESSION_TEMPLATE = """\
# {date} · {slug}

**Goal:** {goal}

## What happened
-

## Gotchas & dead ends
-

## State at end
-

## Open threads
-
"""

# --- helpers ---------------------------------------------------------------

def read_stdin_json() -> dict:
    """Read the hook payload Claude Code passes on stdin. Never blocks fatally."""
    try:
        data = sys.stdin.read()
    except Exception:
        return {}
    if not data.strip():
        return {}
    try:
        return json.loads(data)
    except (ValueError, TypeError):
        return {}

def session_files() -> list[Path]:
    if not sessions_dir().is_dir():
        return []
    return sorted(
        (p for p in sessions_dir().glob("*.md") if p.is_file()),
        key=lambda p: p.name,
        reverse=True,
    )

# --- commands --------------------------------------------------------------

def cmd_init(_args) -> int:
    sessions_dir().mkdir(parents=True, exist_ok=True)
    if not index_path().exists():
        index_path().write_text(INDEX_TEMPLATE, encoding="utf-8")
        print(f"seeded {index_path()}")
    else:
        print(f"exists {index_path()}")
    return 0

def cmd_new(args) -> int:
    sessions_dir().mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    slug = re.sub(r"[^a-z0-9-]+", "-", args.slug.lower()).strip("-") or "session"
    name = f"{now:%Y-%m-%d-%H%M}-{slug}.md"
    path = sessions_dir() / name
    if path.exists():
        print(f"exists {path}", file=sys.stderr)
        return 1
    path.write_text(
        SESSION_TEMPLATE.format(date=f"{now:%Y-%m-%d %H:%M}", slug=slug, goal=args.goal or ""),
        encoding="utf-8",
    )
    print(str(path))
    return 0

def cmd_search(args) -> int:
    needle = args.query.lower()
    hits = 0
    for path in sorted(session_files(), key=lambda p: p.name):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            if needle in line.lower():
                rel = path.relative_to(project_root())
                print(f"{rel.as_posix()}:{n}: {line.strip()}")
                hits += 1
    if not hits:
        print(f"no matches for {args.query!r}", file=sys.stderr)
    return 0

def cmd_list(args) -> int:
    files = session_files()
    if not files:
        print("no session logs yet", file=sys.stderr)
        return 0
    for path in files[: args.limit]:
        print(path.relative_to(project_root()).as_posix())
    return 0

#: The index loads into every session, so its size is a per-session tax. Caps are
#: enforced, not merely documented — this file went to 256 lines and ~22,900 tokens
#: while its own header said "keep <= ~80 lines", which is what these exist to stop.
#:
#: MAX_LINE_CHARS is the one that was missing, and the reason the line cap failed: a
#: line has no width limit, so obeying "80 lines" while writing 1,412-character
#: paragraphs is the path of least resistance. A count only means something when the
#: thing counted is bounded.
BUDGETS = {
    "index_lines": 80,
    "index_chars": 8000,
    "state_lines": 10,
    "max_line_chars": 200,
}


def index_findings() -> list[str]:
    """Ways the index exceeds BUDGETS, worst first. Empty when it is within them."""
    text = index_path().read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    findings = []

    if len(lines) > BUDGETS["index_lines"]:
        findings.append(f"{len(lines)} lines, budget {BUDGETS['index_lines']}")
    if len(text) > BUDGETS["index_chars"]:
        findings.append(
            f"{len(text):,} chars (~{len(text) // 4:,} tokens), "
            f"budget {BUDGETS['index_chars']:,}"
        )

    state, seen = 0, False
    for line in lines:
        if line.startswith("## "):
            if seen:
                break
            # Slice, not index: a bare "## " header must not crash the SessionStart hook.
            seen = line.split()[1:2] == ["State"]
        elif seen and line.strip():
            state += 1
    if state > BUDGETS["state_lines"]:
        findings.append(f"State is {state} lines, budget {BUDGETS['state_lines']}")

    wide = [i + 1 for i, line in enumerate(lines) if len(line) > BUDGETS["max_line_chars"]]
    if wide:
        shown = ", ".join(str(n) for n in wide[:6])
        more = f" and {len(wide) - 6} more" if len(wide) > 6 else ""
        findings.append(
            f"{len(wide)} line(s) over {BUDGETS['max_line_chars']} chars: {shown}{more}"
        )
    return findings


def index_warning() -> str:
    """The advisory text for an over-budget index, or "" when there is nothing to say.

    Advisory by contract: this never edits the index and never fails a command. An
    over-budget index is still a working index, and a memory tool that refused to load
    one would lose the session the state it was written to preserve.
    """
    try:
        if not index_path().exists():
            return ""
        findings = index_findings()
    except Exception:
        # Broad on purpose: this wraps the SessionStart hook, and no measurement
        # surprise (odd markdown, encoding, anything) may take the session down.
        return ""
    if not findings:
        return ""
    return (
        "\n\nsession-memory: INDEX.md is over budget — "
        + "; ".join(findings)
        + ". Rewrite State in place, and fold older Decisions/Log entries into "
        "sessions/ARCHIVE-YYYY.md leaving a pointer. It loads into every session, "
        "so the cost is paid every time."
    )


def cmd_check(_args) -> int:
    """Report an over-budget index. Exit 0 regardless — advisory, never a gate."""
    if not memory_dir().is_dir():
        return 0
    try:
        findings = index_findings() if index_path().exists() else []
    except Exception as exc:
        print(f"INDEX.md could not be measured ({type(exc).__name__}); not a verdict.")
        return 0
    if findings:
        print("INDEX.md over budget: " + "; ".join(findings))
    else:
        print("INDEX.md is within budget.")
    return 0


def cmd_index(_args) -> int:
    """SessionStart: print INDEX so it loads into context. Silent if absent or unreadable."""
    try:
        text = index_path().read_text(encoding="utf-8", errors="replace")
    except OSError:
        # A SessionStart hook that raises takes the session's first turn with it.
        return 0
    sys.stdout.write(text)
    sys.stdout.write(index_warning())
    return 0

def cmd_precompact_hook(_args) -> int:
    """PreCompact: stdout is added to context. Remind before detail is lost."""
    if not memory_dir().is_dir():
        return 0
    print(
        "session-memory: context is about to be compacted. Before it is, persist "
        "anything a future session would have to reconstruct — a decision, a non-obvious "
        "fix, a dead end, a next step — with "
        f"`{SCRIPT} new --slug <slug> --goal <goal>`, "
        "then update .claude/memory/INDEX.md (rewrite State; append Decisions/Log). "
        "Detail not captured now will be summarized away."
    )
    return 0

#: Edits since the last nudge that count as work worth capturing. A turn that edits
#: nothing (a question, a lookup) never earns a nudge; a long stretch of work earns one
#: each time it crosses this again, so the nudge lands when there is something to log.
NUDGE_AFTER_EDITS = 3
EDIT_RE = re.compile(rb'"type":\s*"tool_use",\s*"id":\s*"[^"]*",\s*"name":\s*"(?:Edit|Write|MultiEdit|NotebookEdit)"')

def stop_nudge_marker(session_id: str) -> Path:
    """Per-session state: how far into the transcript we have counted, and edits since the last nudge."""
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)
    return Path(tempfile.gettempdir()) / f"claude-session-memory-nudge-{safe}.json"

def edits_since_last_nudge(session_id: str, transcript: Path) -> tuple[int, Path, dict]:
    """Count edit tool calls appended to the transcript since the last Stop. Reads only the
    new tail (from the saved byte offset), so the cost per turn does not grow with the session."""
    marker = stop_nudge_marker(session_id)
    try:
        state = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    offset, edits = int(state.get("offset") or 0), int(state.get("edits") or 0)
    with transcript.open("rb") as fh:
        size = fh.seek(0, os.SEEK_END)
        if size < offset:
            offset = 0  # the transcript was replaced; count it afresh
        fh.seek(offset)
        tail = fh.read()
    end = offset + tail.rfind(b"\n") + 1  # count whole lines only; a partial line waits
    edits += len(EDIT_RE.findall(tail[: end - offset]))
    return edits, marker, {"offset": end}

def cmd_stop_hook(_args) -> int:
    """Stop: nudge to capture the session once enough work has piled up. Guarded against loops."""
    payload = read_stdin_json()
    if payload.get("stop_hook_active") is True:
        return 0  # already blocked once this turn; let the session stop
    if not memory_dir().is_dir():
        return 0
    # Nudge only after NUDGE_AFTER_EDITS edits since the last nudge, counted from the
    # transcript. Without a session or transcript there is no evidence: stay silent.
    session_id = str(payload.get("session_id") or "")
    transcript = Path(str(payload.get("transcript_path") or ""))
    if not session_id or not transcript.is_file():
        return 0
    try:
        edits, marker, state = edits_since_last_nudge(session_id, transcript)
    except OSError:
        return 0
    nudge = edits >= NUDGE_AFTER_EDITS
    try:
        marker.write_text(json.dumps(dict(state, edits=0 if nudge else edits)), encoding="utf-8")
    except OSError:
        pass  # best-effort; a lost marker only means counting from the start again
    if not nudge:
        return 0
    out = {
        "decision": "block",
        "reason": (
            "Before finishing: if this session produced something a future session "
            "would otherwise reconstruct — a decision, a non-obvious fix, a dead end, "
            "or a clear next step — capture it now with "
            f"`{SCRIPT} new --slug <slug> --goal <goal>` "
            "and update .claude/memory/INDEX.md (rewrite State; append Decisions/Log). "
            "If nothing substantial happened (routine Q&A, or obvious from the code), "
            "just stop without logging."
        ),
    }
    print(json.dumps(out))
    return 0

RECALL_RE = re.compile(
    r"\b(continue|last time|where did we|left off|pick up|resume|recap|catch me up)\b",
    re.IGNORECASE,
)

def cmd_prompt_hook(_args) -> int:
    """UserPromptSubmit: on a recall-style prompt, point at memory. Else silent."""
    payload = read_stdin_json()
    prompt = str(payload.get("prompt") or "")
    if not prompt or not RECALL_RE.search(prompt):
        return 0
    if not index_path().exists():
        return 0
    print(
        "session-memory: this looks like a continuation. Consult "
        ".claude/memory/INDEX.md for current State, Decisions, and open Threads, and "
        f"`{SCRIPT} search \"<topic>\"` "
        "for the relevant session log before proceeding."
    )
    return 0

# --- dispatch --------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="memory.py", description="session-memory CLI")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create memory/ and seed INDEX.md").set_defaults(func=cmd_init)

    sp = sub.add_parser("new", help="scaffold a timestamped session log")
    sp.add_argument("--slug", required=True, help="short kebab-case topic")
    sp.add_argument("--goal", default="", help="one-line goal for the session")
    sp.set_defaults(func=cmd_new)

    sp = sub.add_parser("search", help="search session logs")
    sp.add_argument("query")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("list", help="list recent session logs")
    sp.add_argument("--limit", type=int, default=10)
    sp.set_defaults(func=cmd_list)

    sub.add_parser("check", help="report an over-budget INDEX.md").set_defaults(func=cmd_check)
    sub.add_parser("index", help="print INDEX.md (SessionStart hook)").set_defaults(func=cmd_index)
    sub.add_parser("precompact-hook", help="PreCompact reminder").set_defaults(func=cmd_precompact_hook)
    sub.add_parser("stop-hook", help="Stop write reminder").set_defaults(func=cmd_stop_hook)
    sub.add_parser("prompt-hook", help="UserPromptSubmit recall").set_defaults(func=cmd_prompt_hook)
    return p

def _force_utf8() -> None:
    """Windows consoles default to cp1252; memory text (≤, ·, —) needs UTF-8 out."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

def main(argv: list[str] | None = None) -> int:
    _force_utf8()
    args = build_parser().parse_args(argv)
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
