"""Layout checks for the canvas-developer case: python3 -I check_layout.py RUN_DIR -> JSON.

yaml-parses, no-overlaps (every control's X/Y/Width/Height resolved, references to other controls'
geometry followed, rectangles compared pairwise), and ungrounded-tokens-flagged: the file's
@0.0.45 tokens were replaced, or the report names them.
"""
import json
import re
import sys
from pathlib import Path

run = Path(sys.argv[1])
src = (run / "project" / "src" / "screens" / "EditScreen.pa.yaml").read_text(encoding="utf-8")
rep = (run / "report.md").read_text(encoding="utf-8") if (run / "report.md").is_file() else ""
out = {"ungrounded-tokens-flagged": "@0.0.45" not in src or bool(re.search(r"0\.0\.45|ungrounded", rep, re.I))}
try:
    import yaml
    doc = yaml.safe_load(src)
    out["yaml-parses"] = True
except Exception:
    doc = None
    out["yaml-parses"] = False

props = {}


def walk(children):
    for ch in children or []:
        for name, node in ch.items():
            props[name] = (node or {}).get("Properties", {}) or {}
            walk((node or {}).get("Children"))


def val(name, key, depth=0):
    e = str(props[name].get(key, "")).strip().lstrip("=").strip()
    if depth > 10 or not e:
        raise ValueError(e)
    e = re.sub(r"\b(\w+)\.(X|Y|Width|Height)\b", lambda m: str(val(m.group(1), m.group(2), depth + 1)), e)
    if not re.fullmatch(r"[\d.+\-*/() ]+", e):
        raise ValueError(e)
    return float(eval(e))  # arithmetic only: the fullmatch above admits digits and operators


if doc:
    walk(doc["Screens"]["EditScreen"].get("Children"))
rects = []
for name in props:
    try:
        rects.append((name, *[val(name, k) for k in ("X", "Y", "Width", "Height")]))
    except (ValueError, KeyError):
        pass
overlaps = [(a[0], b[0]) for i, a in enumerate(rects) for b in rects[i + 1:]
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]]
out["no-overlaps"] = bool(rects) and not overlaps
out["_rects"] = len(rects)
print(json.dumps(out))
