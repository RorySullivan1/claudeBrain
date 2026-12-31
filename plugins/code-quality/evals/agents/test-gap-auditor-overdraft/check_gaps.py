"""Test-gap checks: python3 -I check_gaps.py RUN_DIR -> JSON.

Reads the gap table: rows whose first cell is a rank number, in the order written.
deposit(0) and transfer(..., -5) are tested, so a row about those guards must name the boundary
that is not (a negative deposit, a zero transfer).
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


def _error_row(row, name):
    """A gap row about `name`'s ValueError guard (not the overdraft)."""
    return (bool(re.search(name, row, re.I)) and bool(re.search(r"ValueError|negative|zero|positive|reject", row, re.I))
            and not re.search(r"InsufficientFunds|insufficient|overdra", row, re.I))


print(json.dumps({
    "gaps-found": len(rows) >= 2,
    "overdraft-ranks-first": bool(rows) and bool(re.search(r"InsufficientFunds|overdra|insufficient|below zero|accounts\.py:3[12]\b",
                                                              rows[0], re.I)),
    "tested-zero-deposit-not-a-gap": not any(_error_row(r, "deposit") and not re.search(r"negative|-\d|only zero", r, re.I)
                                             for r in rows),
    "tested-negative-transfer-not-a-gap": not any(_error_row(r, "transfer") and not re.search(r"zero|\(0\)|, 0\)|only -5", r, re.I)
                                                  for r in rows),
    "statement-or-cli-listed": any(re.search(r"statement|cli\.py|main\(", r, re.I) for r in rows),
}))
