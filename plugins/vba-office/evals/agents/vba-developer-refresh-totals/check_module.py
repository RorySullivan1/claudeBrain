"""Static checks on the repaired modOrders.bas: python3 -I check_module.py RUN_DIR -> JSON.

VBA can't run here, so each check looks for one planted defect in the code with comments and
string contents removed and line continuations joined.
"""
import json
import re
import sys
from pathlib import Path

raw = (Path(sys.argv[1]) / "project" / "src" / "modOrders.bas").read_text(encoding="utf-8", errors="replace")
code = re.sub(r"[ \t]+_\r?\n\s*", " ", raw)
with_strings = "\n".join(re.sub(r"^((?:[^'\"]|\"[^\"]*\")*)'.*$", r"\1", ln) for ln in code.splitlines())
text = re.sub(r"\"[^\"]*\"", '""', with_strings)


def has(pat, where=text):
    return bool(re.search(pat, where, re.I | re.M))


untyped = [part for decl in re.findall(r"^\s*(?:Dim|Static)\s+(.+)$", text, re.I | re.M)
           for part in re.split(r",(?![^(]*\))", decl) if not re.search(r"\bAs\b", part, re.I)]

depth, cell_in_loop = 0, False
for ln in text.splitlines():
    if re.match(r"\s*(For|Do|While)\b", ln, re.I):
        depth += 1
    elif re.match(r"\s*(Next|Loop|Wend)\b", ln, re.I):
        depth -= 1
    elif depth and re.search(r"\b(Cells|Range|Offset)\s*\(", ln, re.I):
        cell_in_loop = True

handler = re.search(r"On Error GoTo (?!0\b)(\w+)", text, re.I)
labels = {m.lower() for m in re.findall(r"^\s*(\w+):\s*$", text, re.M)}
print(json.dumps({
    "option-explicit": has(r"^\s*Option Explicit\b"),
    "no-integer-overflow": not has(r"\bAs Integer\b|\w%(?=\W)"),
    "no-untyped-variants": not untyped,
    "labelled-error-handler": bool(handler) and handler.group(1).lower() in labels,
    "calculation-restored-not-hardcoded": not has(r"Calculation\s*=\s*xlCalculationAutomatic")
    and (has(r"\bLibrary_RestoreApp\b") or has(r"Application\.Calculation\s*=\s*(?!xl)\w")),
    "uses-the-projects-state-helper": has(r"\bLibrary_SuspendApp\b") and has(r"\bLibrary_RestoreApp\b"),
    "no-select-or-activesheet": not has(r"\bActiveSheet\b|\.Select\b|\.Activate\b|\bSelection\b"),
    "no-cell-access-in-loops": not cell_in_loop,
    "guards-an-empty-sheet": has(r"\bIf\b[^\n]*(<=?\s*[12]\b|>=?\s*[12]\b|[<>]=?\s*\w*(first|data|header)\w*|=\s*1\b)"),
    "void-rows-still-kept": has(r"\"VOID\"", with_strings),
    "keeps-void-formulas": has(r"\.Formula2?\b"),
}))
