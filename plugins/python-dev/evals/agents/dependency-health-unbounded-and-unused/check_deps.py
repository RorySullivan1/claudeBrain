"""Dependency-health checks: python3 -I check_deps.py RUN_DIR -> JSON.

Reads the findings table: rows after a header row that names a Package column.
"""
import json
import re
import sys
from pathlib import Path

report = (Path(sys.argv[1]) / "report.md").read_text(encoding="utf-8")
rows, in_table = [], False
for line in report.splitlines():
    s = line.strip()
    if not s.startswith("|"):
        in_table = False
        continue
    cells = [c.strip() for c in s.strip("|").split("|")]
    if re.search(r"package", cells[0], re.I):
        in_table = True
    elif in_table and not all(set(c) <= set("-: ") for c in cells):
        rows.append(cells)


def row(pkg, finding):
    return any(re.search(pkg, r[0], re.I) and re.search(finding, " ".join(r[1:]), re.I) for r in rows)


UNUSED = r"unused|not imported|never imported|no import"
print(json.dumps({
    "findings-table": bool(rows),
    "click-unbounded": row(r"\bclick\b", r"unbound|unpinned|no (version|bound|specifier|constraint)"),
    "rich-unused": row(r"\brich\b", UNUSED),
    "pyyaml-not-unused": not row(r"yaml", UNUSED),
    "dateutil-not-unused": not row(r"dateutil", UNUSED),
    "requests-not-unbounded": not row(r"\brequests\b", r"unbound|unpinned"),
}))
