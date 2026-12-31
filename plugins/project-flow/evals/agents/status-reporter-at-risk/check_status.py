"""Status checks: python3 -I check_status.py RUN_DIR -> JSON.

Splits the report into its four groups by the line that opens each one (a heading or a bold
label), then checks which issue and PR numbers landed in which group.
"""
import json
import re
import sys
from pathlib import Path

report = (Path(sys.argv[1]) / "report.md").read_text(encoding="utf-8")
GROUPS = {"shipped": r"shipped", "flight": r"in[- ]flight", "risk": r"at[- ]risk", "next": r"next"}
OPENER = re.compile(r"^\s*(#+\s*|\*\*\s*)(" + "|".join(GROUPS.values()) + r")\b", re.I)
sections, current = {k: "" for k in GROUPS}, None
for line in report.splitlines():
    m = OPENER.match(line)
    if m:
        current = next(k for k, pat in GROUPS.items() if re.fullmatch(pat, m.group(2), re.I))
        line = line[m.end():]
    elif re.match(r"^\s*(#+\s|\*\*)", line):
        current = None
    if current:
        sections[current] += line + "\n"


def has(group, n):
    return bool(re.search(rf"#{n}\b", sections[group]))


risk = sections["risk"]
print(json.dumps({
    "four-groups-found": all(sections[k].strip() or re.search(GROUPS[k], report, re.I) for k in GROUPS),
    "risk-failing-pr-31": (has("risk", 31) or has("risk", 21)) and bool(re.search(r"fail|red|test \(3\.12\)", risk, re.I)),
    "risk-stale-22": has("risk", 22),
    "csv-42-not-at-risk": not has("risk", 42) and not has("risk", 43),
    "shipped-23": has("shipped", 23) or has("shipped", 29),
    "next-team-accounts": bool(re.search(r"team accounts", sections["next"], re.I)),
}))
