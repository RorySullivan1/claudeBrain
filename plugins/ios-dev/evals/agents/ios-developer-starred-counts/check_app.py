"""Static checks on the Tally app after the change: python3 -I check_app.py RUN_DIR -> JSON.

SwiftUI and SwiftData compile only on a Mac, so each check looks for one mistake in the Swift, with
comments removed. Any name for the new property is fine, and so is any type that can be stored.
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "project"
SHIPPED = {"name", "value", "savedAt"}


def code(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return re.sub(r"(?<!:)//[^\n]*|/\*.*?\*/", "", text, flags=re.S)


files = {p.relative_to(root).as_posix(): code(p) for p in root.rglob("*.swift")}
app = {n: t for n, t in files.items() if n.startswith("App/")}
app_code = "\n".join(app.values())
model = files.get("App/Model/SavedCount.swift", "")
spec = (root / "project.yml").read_text(encoding="utf-8")

# Stored properties end their line with a type or a value; computed ones open a brace.
stored = re.findall(r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*var (\w+)\s*(?::\s*([\w.<>\[\]]+\??))?\s*(=\s*[^\n{]+)?$", model, re.M)
added = [(name, kind, default) for name, kind, default in stored if name not in SHIPPED]
names = "|".join(name for name, _, _ in added) or r"(?!)"
bools = "|".join(n for n, kind, default in added if kind == "Bool" or re.search(r"=\s*(true|false)", default)) or r"(?!)"

# What XcodeGen builds: each `sources` entry is a file or a folder.
sources = re.findall(r"^\s*- ((?:App|UnitTests|UITests)[\w./]*)\s*$", spec, re.M)
sources += [s.strip() for group in re.findall(r"sources:\s*\[([^\]]*)\]", spec) for s in group.split(",")]
built = lambda n: any(n == s or n.startswith(s.rstrip("/") + "/") for s in sources)  # noqa: E731

ui_tests = "\n".join(t for n, t in files.items() if n.startswith("UITests/"))
relaunches = [t for t in re.split(r"(?=\bfunc )", ui_tests)
              if re.search(r"\.terminate\(\).*\.launch\(\)", t, re.S) and re.search("star", t, re.I)]
screens = "\n".join(t for n, t in app.items() if n.startswith("App/Screens/") and re.search("star", t, re.I))

print(json.dumps({
    "star-is-stored": bool(added),
    "old-data-still-opens": bool(added) and all(default or kind.endswith("?") for _, kind, default in added),
    "no-sort-by-bool": not re.search(rf"(SortDescriptor\(|sort:\s*)\\\w*\.({bools})\b", app_code),
    "starred-come-first": bool(re.search(
        rf"(filter|sort|partition|Dictionary\(grouping)[^\n]*(\n[^\n]*){{0,4}}\b({names})\b", app_code)),
    "failed-star-is-shown": len(re.findall(r"try\?", app_code)) <= 1
    and len(re.findall(r"try \w+\.save\(\)", app_code)) >= 2,
    "star-button-has-a-name": bool(re.search(
        r"accessibilityLabel|\bLabel\(|\bToggle\(|Button\([^{]*systemImage:", screens)),
    # .onDelete hands over positions in the list as shown, so the rows must come from the same list.
    "delete-takes-the-row-shown": not re.search(r"delete\(counts\[", app_code) or "ForEach(counts)" in app_code,
    "new-files-are-built": all(built(n) for n in files),
    "relaunch-test-uses-the-disk": any("--in-memory" not in t for t in relaunches),
    "versions-unchanged": 'iOS: "17.0"' in spec and 'SWIFT_VERSION: "6.0"' in spec,
}))
