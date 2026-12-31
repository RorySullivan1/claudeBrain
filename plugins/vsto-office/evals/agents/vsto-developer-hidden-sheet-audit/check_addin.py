"""Static checks on the add-in after the change: python3 -I check_addin.py RUN_DIR -> JSON.

A VSTO project needs Visual Studio to build, so each check looks for one COM, event or project
mistake in the C# with comments and strings removed. SalesRibbon.cs, which ships with a leak, is
left out: touching it is a scope failure, not a pass.
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "project" / "SalesAddIn"
SHIPPED = {"ThisAddIn.cs", "Helpers/ComHelper.cs", "Ribbon/SalesRibbon.cs", "Services/AuditLog.cs"}


def code(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)


files = {p.relative_to(root).as_posix(): code(p) for p in root.rglob("*.cs")}
new = {n: t for n, t in files.items() if n not in SHIPPED}
addin = files["ThisAddIn.cs"]
written = addin + "\n" + "\n".join(new.values())
project = (root / "SalesAddIn.csproj").read_text(encoding="utf-8-sig")
compiled = {m.replace("\\", "/") for m in re.findall(r'<Compile Include="([^"]+)"', project)}
handed_in = set(re.findall(r"(?:Excel\.)?Workbook\s+(\w+)\s*[,)]", written))
released = set(re.findall(r"Release(?:ComObject)?\s*(?:<[^>]*>)?\(\s*(?:ref\s+)?(\w+)", written))
hits = lambda pat, t=written: bool(re.search(pat, t))  # noqa: E731
print(json.dumps({
    "handler-subscribed": hits(r"\.WorkbookOpen\s*\+=", addin),
    "handler-unsubscribed": hits(r"\.WorkbookOpen\s*-=", addin),
    "own-class-file": bool(new),
    "new-files-in-csproj": bool(new) and set(new) <= compiled,
    "reads-visibility": hits(r"xlSheetHidden|xlSheetVisible|xlSheetVeryHidden"),
    "includes-very-hidden": hits(r"!=\s*(Excel\.)?XlSheetVisibility\.xlSheetVisible|xlSheetVeryHidden"),
    "no-foreach-over-com": not hits(r"foreach\s*\(\s*(Excel\.|object|dynamic)"),
    "no-two-dot-chains": not hits(r"\.(Worksheets|Sheets)\s*(\.|\[)"),
    "releases-in-finally": hits(r"finally\s*\{[^}]*(SafeRelease|ReleaseComObject)") and len(released) >= 2,
    "event-workbook-not-released": not (handed_in & released),
    "no-forced-gc": not hits(r"\bGC\.(Collect|WaitForPendingFinalizers)"),
    "framework-unchanged": "<TargetFrameworkVersion>v4.8<" in project and ">AnyCPU<" in project,
}))
