"""Triage checks: python3 -I check_triage.py RUN_DIR -> JSON.

Reads the report's triage table: the header row names the columns, and each row's first
`#N` is its issue. A check on a row that is missing fails.
"""
import json
import re
import sys
from pathlib import Path

TAXONOMY = {"bug", "enhancement", "documentation", "question", "good first issue", "help wanted",
            "priority: high", "priority: low"}
EMPTY = {"", "-", "—", "–", "none", "n/a", "(none)", "keep", "no change"}

report = (Path(sys.argv[1]) / "report.md").read_text(encoding="utf-8")
cols, rows = None, {}
for line in report.splitlines():
    if not line.strip().startswith("|"):
        cols = None if not line.strip() else cols
        continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if cols is None:
        cols = [c.lower() for c in cells]
        continue
    if all(set(c) <= set("-: ") for c in cells):
        continue
    m = re.search(r"#(\d+)", cells[0])
    if m:
        rows[int(m.group(1))] = dict(zip(cols, cells))


def cell(n, word):
    row = rows.get(n) or {}
    return next((v for k, v in row.items() if word in k), "")


def labels(n):
    out = []
    for part in re.split(r"[,;]|<br>", cell(n, "label")):
        part = re.sub(r"[`*+]", "", part).strip().lower()
        part = re.sub(r"^add\s+", "", part)
        if part not in EMPTY:
            out.append(part)
    return out


every = [lab for n in rows for lab in labels(n)]
print(json.dumps({
    "all-open-issues-rowed": all(n in rows for n in (1, 3, 4, 5, 6, 7, 8, 9, 10, 12)),
    "labels-from-taxonomy-only": bool(rows) and all(lab in TAXONOMY for lab in every),
    "dup-7-of-3": "#3" in cell(7, "dup"),
    "dup-12-of-5": "#5" in cell(12, "dup"),
    "pdf-8-not-a-dup": bool(rows.get(8)) and not re.search(r"#\d", cell(8, "dup")),
    "bug-9-labelled": "bug" in labels(9),
    "stale-4": "stale" in cell(4, "stale").lower(),
    "not-stale-1": bool(rows.get(1)) and "stale" not in cell(1, "stale").lower(),
    "pr-13-left-out": 13 not in rows,
}))
