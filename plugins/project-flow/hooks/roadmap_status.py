#!/usr/bin/env python3
"""SessionStart hook: surface the development map's "you are here" into context.

Opt-in BY PRESENCE: if the project has no `.meta/roadmap/INDEX.md`, this is silent (it
hasn't adopted the development-map flow). When the map exists, it prints the INDEX
dashboard, the active version cursor from `.meta/version`, and any drift between the two,
so every session opens knowing the overall plan, the current step, and what to reconcile.

The INDEX is meant to be ~one screen, but nothing enforces that, and this output lands in
every session's context. Past MAX_LINES or MAX_CHARS it is cut, with a pointer to the file.

It never blocks and never fails the session: on any error it prints nothing and exits 0.
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import meta  # noqa: E402

MAX_LINES = 80
MAX_CHARS = 6000


def clip(text: str) -> str:
    lines = text.splitlines()
    kept, size = [], 0
    for line in lines[:MAX_LINES]:
        if size + len(line) + 1 > MAX_CHARS:
            break
        kept.append(line)
        size += len(line) + 1
    if len(kept) < len(lines):
        kept.append(f"… ({len(lines) - len(kept)} more lines; the INDEX is meant to fit one "
                    f"screen. Read `.meta/roadmap/INDEX.md` for the rest.)")
    return "\n".join(kept)


def cursor_line(root: Path) -> str:
    """The active version label + status from .meta/version, if present."""
    text = meta.read(root / ".meta" / "version")
    label = meta.version_label(text)
    if not label:
        return ""
    status = meta.version_status(text)
    return f"{label} ({status})" if status else label


def main() -> int:
    try:
        root = meta.project_root()
        text = meta.read(root / ".meta" / "roadmap" / "INDEX.md").strip()
        if not text:
            return 0  # project hasn't adopted the development map: stay silent
        out = ["Development map (.meta/roadmap/INDEX.md): the project's stages, versions, "
               "and current position:\n", clip(text)]
        cursor = cursor_line(root)
        if cursor:
            out.append(f"\nActive version (.meta/version cursor): {cursor}")
        warning = meta.drift(root)
        if warning:
            out.append(f"\nDrift: {warning}")
        out.append("\nUse /roadmap-status to reconcile, /roadmap-set to (re)plan, and the "
                   "advance-roadmap-step workflow to build the cursor version.")
        print("\n".join(out))
    except Exception:  # never break a session over a status print
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
