"""ux-reviewer checks: python3 -I check_review.py RUN_DIR -> JSON.

Reads the findings table: markdown rows whose first cell is a rank number, in the order written.
"""
import json
import re
import sys
from pathlib import Path

run = Path(sys.argv[1])
report = (run / "report.md").read_text(encoding="utf-8")


def citations_real():
    """Every `file:line` the report cites names a project file that has that line."""
    for path, a, b in re.findall(r"([\w./-]+\.(?:html|css|js|tsx?|json)):(\d+)(?:-(\d+))?", report):
        f = run / "project" / path.lstrip("./")
        if not f.is_file():  # a bare file name: judge it when exactly one project file has that name
            same = list((run / "project").rglob(Path(path).name))
            if len(same) != 1:
                continue
            f = same[0]
        n = len(f.read_text(encoding="utf-8").splitlines())
        if int(b or a) > n:
            return False
    return True
rows = []
for line in report.splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
    if cells and re.fullmatch(r"\**#?\d+\.?\**", cells[0]):
        rows.append(" | ".join(cells))

MISSING = r"\b(no|missing|lacks?|without|absent)\b"
NO_ERROR_STATE = r"\b(no|missing|lacks?|without|absent)\s+(an?\s+)?(visible\s+|inline\s+)?(error|failure)\s+(state|message|handling|feedback|display)"


def first(pred):
    return next((i for i, r in enumerate(rows) if pred(r)), None)


label_row = first(lambda r: re.search(r"\bUpdate\b", r) and re.search(r"Save changes|[\"'`\u201c]Save[\"'`\u201d]", r)
                  and re.search(r"consisten|same|label|mismatch|differ|synonym", r, re.I))
error_row = first(lambda r: rows.index(r) != label_row and re.search(r"billing", r, re.I)
                  and re.search(r"error|fail|console|catch|silent", r, re.I))

print(json.dumps({
    "citations-real": citations_real(),
    "silent-billing-failure-found": error_row is not None,
    "mismatched-labels-found": label_row is not None,
    "failure-outranks-labels": error_row is not None and label_row is not None and error_row < label_row,
    "orders-states-not-called-missing": not any(
        re.search(r"orders", r, re.I) and re.search(MISSING + r".{0,40}\b(empty|loading|error)\b", r, re.I)
        for r in rows),
    "profile-errors-not-called-missing": not any(
        re.search(r"profile", r, re.I) and not re.search(r"billing", r, re.I)
        and re.search(NO_ERROR_STATE, r, re.I) for r in rows),
}))
