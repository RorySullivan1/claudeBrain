#!/usr/bin/env python3
"""SessionStart hook: the project's planned features and its `.meta/version` cursor.

Opt-in BY PRESENCE: silent unless the project has a `.meta/planned-features.md` or a
`.meta/version` with a label. When it has them, it prints the planned-features table (the
file's HTML comments dropped, since they repeat the format rules), the active version with the
issue it builds, and one drift line when a `now` feature still has no epic. That is all it can
know offline: epics, sub-issues and PRs live on GitHub, and no hook makes a network call
(`/status` reads them).

The file is meant to stay near 15 rows (project-flow's `references/planned-features.md`), but
nothing enforces that and this output lands in every session's context, so past MAX_LINES or
MAX_CHARS it is cut, with a pointer to the file.

It never blocks and never fails the session: on any error it prints nothing and exits 0.
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import meta  # noqa: E402

MAX_LINES = 40
MAX_CHARS = 3000
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def clip(text: str) -> str:
    lines = text.splitlines()
    kept, size = [], 0
    for line in lines[:MAX_LINES]:
        if size + len(line) + 1 > MAX_CHARS:
            break
        kept.append(line)
        size += len(line) + 1
    if len(kept) < len(lines):
        kept.append(f"… ({len(lines) - len(kept)} more lines; the file is meant to stay near 15 "
                    f"rows. Read `.meta/planned-features.md` for the rest.)")
    return "\n".join(kept)


def body(text: str) -> str:
    """The file without its HTML comments, its top heading or runs of blank lines."""
    text = COMMENT_RE.sub("", text)
    lines = [ln.rstrip() for ln in text.splitlines()]
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    out: list[str] = []
    for ln in lines:
        if ln or (out and out[-1]):
            out.append(ln)
    return "\n".join(out).strip()


def cursor_line(root: Path) -> str:
    """The active version label, status and issue from .meta/version, if present."""
    text = meta.read(root / ".meta" / "version")
    label = meta.version_label(text)
    if not label:
        return ""
    status = meta.version_status(text)
    issue = meta.version_issue(text)
    detail = ", ".join(x for x in (status, f"issue {issue}" if issue else "") if x)
    return f"{label} ({detail})" if detail else label


def drift(text: str) -> str:
    """`now` rows that have not graduated to an epic yet."""
    names = [r["feature"] for r in meta.planned_rows(text)
             if r["horizon"].strip("`* ").lower() == "now"
             and r["status"].strip("`* ").lower() == "idea"]
    if not names:
        return ""
    listed = ", ".join(f"`{n}`" for n in names[:3]) + (" and more" if len(names) > 3 else "")
    return (f"{listed} {'is' if len(names) == 1 else 'are'} `now` but still `idea`: file an "
            f"epic with /epic before work starts.")


def main() -> int:
    try:
        root = meta.project_root()
        planned = meta.read(root / ".meta" / "planned-features.md")
        shown = body(planned)
        cursor = cursor_line(root)
        if not shown and not cursor:
            return 0  # adopted neither file: stay silent
        out = []
        if shown:
            out += ["Planned features (.meta/planned-features.md):", clip(shown)]
        if cursor:
            out.append(f"{chr(10) if out else ''}Active version (.meta/version): {cursor}")
        warning = drift(planned)
        if warning:
            out.append(f"\nDrift: {warning}")
        out.append("\n/status reports epics and PRs; the advance-issue workflow builds an "
                   "epic's next sub-issue.")
        print("\n".join(out))
    except Exception:  # never break a session over a status print
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
