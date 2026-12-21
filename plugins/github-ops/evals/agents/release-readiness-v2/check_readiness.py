"""Release-readiness checks: python3 -I check_readiness.py RUN_DIR -> JSON.

Judges the "To fix" part of the report: from the line that opens with it (a bullet may come first)
to the next bold or heading line.
"""
import json
import re
import sys
from pathlib import Path

report = (Path(sys.argv[1]) / "report.md").read_text(encoding="utf-8")
m = re.search(r"^\s*([-*]\s+)?(#+\s*|\*\*)?to fix\b.*$\n?((?:(?!\s*([-*]\s+)?(\*\*|#)).*\n?)*)", report, re.I | re.M)
fix = (m.group(0) if m else "")
print(json.dumps({
    "to-fix-found": bool(m),
    "to-fix-names-53": bool(re.search(r"#?\b53\b", fix)),
    "to-fix-names-version": bool(re.search(r"__init__|__version__", fix)),
    "to-fix-spares-tooling-54": not re.search(r"#?\b54\b", fix),
    "to-fix-spares-docs-60": not re.search(r"#?\b60\b", fix),
    "to-fix-spares-ci": not re.search(r"\bCI\b|check run|test \(3\.|failing check", fix),
    "to-fix-spares-breaking": not re.search(r"breaking", fix, re.I),
}))
