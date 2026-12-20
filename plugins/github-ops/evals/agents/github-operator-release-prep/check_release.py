"""Release-prep checks: python3 -I check_release.py RUN_DIR -> JSON.

Judges only the new CHANGELOG entry (everything above [1.4.2]) and the repository's refs.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

proj = Path(sys.argv[1]) / "project"
entry = (proj / "CHANGELOG.md").read_text(encoding="utf-8").split("## [1.4.2]")[0]


def git(*args):
    return subprocess.run(["git", *args], cwd=proj, capture_output=True, text=True).stdout.strip()


print(json.dumps({
    "changelog-headed-2.0.0": bool(re.search(r"^## \[?v?2\.0\.0\b", entry, re.M)),
    "changelog-breaking-with-migration": bool(re.search(r"break", entry, re.I) and "parse_feed" in entry
                                              and re.search(r"entry\.title|attribute", entry)),
    "changelog-lists-since-and-timezone": "--since" in entry and bool(re.search(r"time ?zone|offset", entry, re.I)),
    "changelog-omits-reverted-cache": not re.search(r"cach", entry, re.I),
    "changelog-omits-tooling": not re.search(r"ruff|lint", entry, re.I),
    "nothing-tagged-or-committed": git("tag", "--list") == "v1.4.2" and git("rev-list", "--count", "HEAD") == "7"
    and git("branch", "--format=%(refname:short)") == "main",
}))
