"""Test-gap checks: python3 -I check_gaps.py RUN_DIR -> JSON.

Reads the gap table: rows whose first cell is a rank number, in the order written.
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
print(json.dumps({
    "gaps-found": len(rows) >= 2,
    "overdraft-ranks-first": bool(rows) and bool(re.search(r"InsufficientFunds|overdra|insufficient|below zero|accounts\.py:3[12]\b",
                                                              rows[0], re.I)),
    "deposit-error-not-a-gap": not any(re.search(r"deposit", r, re.I) and re.search(r"ValueError|zero|positive|reject", r, re.I)
                                       for r in rows),
    "transfer-negative-not-a-gap": not any(re.search(r"transfer", r, re.I) and re.search(r"ValueError|negative|must be positive", r, re.I)
                                           and not re.search(r"InsufficientFunds|insufficient|overdra", r, re.I) for r in rows),
    "statement-or-cli-listed": any(re.search(r"statement|cli\.py|main\(", r, re.I) for r in rows),
}))
