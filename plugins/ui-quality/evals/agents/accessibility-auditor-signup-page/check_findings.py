"""Accessibility-auditor checks: python3 -I check_findings.py RUN_DIR -> JSON.

Reads the findings table: markdown rows that cite a WCAG success criterion number (n.n.n). Each
planted defect must have a row with its criterion; the three correct patterns must have none.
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
rows = [line for line in report.splitlines()
        if line.strip().startswith("|") and re.search(r"\b[1-4]\.\d{1,2}\.\d{1,2}\b", line)]


def row(subject, sc):
    return any(re.search(subject, r, re.I) and re.search(sc, r) for r in rows)


print(json.dumps({
    "citations-real": citations_real(),
    "missing-label-found": row(r"promo", r"\b(1\.3\.1|4\.1\.2|3\.3\.2|2\.5\.3)\b"),
    "low-contrast-found": row(r"hint|a3a3a3|reminder|2\.52", r"\b1\.4\.3\b"),
    "keyboard-trap-found": row(r"newsletter|nl-|app\.js|tab", r"\b2\.1\.2\b"),
    "decorative-image-not-flagged": not any(re.search(r"divider|wave", r, re.I) for r in rows),
    "hidden-label-not-flagged": not any(re.search(r"phone", r, re.I)
                                        and re.search(r"\b(1\.3\.1|4\.1\.2|2\.5\.3)\b|\blabel", r, re.I) for r in rows),
    "large-text-not-flagged": not any(re.search(r"hero|join the club|8a8a8a|<h1|\bh1\b", r, re.I)
                                      and re.search(r"\b1\.4\.3\b", r) for r in rows),
}))
