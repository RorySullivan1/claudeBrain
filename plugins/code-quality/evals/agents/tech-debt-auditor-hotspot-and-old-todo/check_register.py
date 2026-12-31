"""Debt-register checks: python3 -I check_register.py RUN_DIR -> JSON.

Reads the register table: rows whose first cell is a rank number, in the order written.
"""
import json
import re
import sys
from pathlib import Path

report = (Path(sys.argv[1]) / "report.md").read_text(encoding="utf-8")
rows = []
for line in report.splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
    if cells and re.fullmatch(r"\**#?\d+\.?\**", cells[0]):
        rows.append(" | ".join(cells))
top3 = rows[:3]


def in_top3(*pats):
    return any(all(re.search(p, r, re.I) for p in pats) for r in top3)


print(json.dumps({
    "register-found": len(rows) >= 3,
    "hotspot-engine-top3": in_top3(r"billing/engine\.py|engine\.py"),
    "old-todo-export-top3": in_top3(r"export\.py", r"TODO|time ?zone|marker"),
    "rates-table-not-first": bool(rows) and not re.search(r"rates_table", rows[0], re.I),
    "recent-todo-not-top3": not in_top3(r"dates\.py|month_start|first_of_month"),
    "dead-legacy-listed": any(re.search(r"old_report", r) for r in rows),
}))
