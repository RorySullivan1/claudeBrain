#!/usr/bin/env python3
"""Probe lint_print_html.py the way the skill runs it: a subprocess on a template, read by exit code.

    python3 plugins/print-pdf/skills/weasyprint-print-html/probes/probe_lint.py

- the negative control (flawed.html) trips exactly the rules PROBES.md recorded, and exits 2;
- the positive controls (clean.html, selfcontained/doc.html, print-base.css) stay clean at exit 0;
- a rule mentioned only in a comment neither satisfies nor trips a check;
- @page and fonts are found through both <link rel="stylesheet"> and @import;
- a remote stylesheet pulled in by `@import "https://..."` is an error, like any other remote
  asset (0.1.2 called it clean);
- `font-family: X !important` names the face X (0.1.2 read `x" !important` and warned
  that it had no @font-face);
- a missing linked stylesheet is an error, not a silent pass.

Every case not marked (control) fails if the rule it names stops firing.
"""
from __future__ import annotations

import collections
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
LINT = SKILL / "scripts" / "lint_print_html.py"
PROBES = SKILL / "probes"

#: The negative control's findings, as recorded in PROBES.md (2026-09-15 run log).
FLAWED = {"E001": 2, "E002": 4, "E003": 1, "W001": 3, "W002": 1, "W003": 1, "W004": 1,
          "W005": 1, "W007": 1}


def lint(*paths: Path | str, cwd: Path = SKILL) -> tuple[int, collections.Counter]:
    proc = subprocess.run([sys.executable, str(LINT), "--json", *map(str, paths)],
                          capture_output=True, text=True, cwd=cwd, timeout=60)
    try:
        rules = collections.Counter(f["rule"] for f in json.loads(proc.stdout)["findings"])
    except (ValueError, KeyError):
        rules = collections.Counter({f"<no json: {proc.stderr.strip()[-80:]}>": 1})
    return proc.returncode, rules


def text_exit(path: Path) -> int:
    """The plain-text mode the skill's loop uses must agree with --json on the exit code."""
    return subprocess.run([sys.executable, str(LINT), str(path)], capture_output=True,
                          timeout=60).returncode


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def cases(tmp: Path) -> dict[str, bool]:
    code, rules = lint("probes/flawed.html")
    page = "@page { size: A4; margin: 15mm; }\n"
    face = '@font-face { font-family: "Brand Sans"; src: url(fonts/b.woff2); }\n'

    commented = write(tmp / "commented.css", "/* @page { size: A4 } */\n<!-- @page -->\n"
                      ".x { color: #000; } /* box-shadow: 0 0 1px #000; */\n")
    via_import = write(tmp / "imp" / "doc.html", '<html><head><style>@import "base.css";</style>'
                       '</head><body><table><thead><tr><th>a</th></tr></thead></table></body></html>')
    write(tmp / "imp" / "base.css", page + face + 'body { font-family: "Brand Sans", serif; }\n')
    remote_import = write(tmp / "remote-import.css",
                          page + '@import "https://fonts.example.invalid/brand.css";\n')
    remote_url_import = write(tmp / "remote-url-import.css",
                              page + "@import url(https://fonts.example.invalid/brand.css);\n")
    important = write(tmp / "important.css",
                      page + face + 'body { font-family: "Brand Sans" !important; }\n')
    undeclared = write(tmp / "undeclared.css",
                       page + 'body { font-family: "Ghost Face" !important; }\n')
    missing_link = write(tmp / "missing.html", '<html><head><link rel="stylesheet" href="nope.css">'
                         '</head><body></body></html>')

    return {
        "[control] flawed.html trips exactly the recorded rules": dict(rules) == FLAWED,
        "[control] flawed.html exits 2 (errors: do not render)": code == 2,
        "[control] flawed.html exits 2 in text mode too": text_exit(PROBES / "flawed.html") == 2,
        "[control] clean.html is clean, exit 0": lint("probes/clean.html") == (0, {}),
        "[control] selfcontained/doc.html is clean, exit 0":
            lint("probes/selfcontained/doc.html") == (0, {}),
        "[control] print-base.css is clean, exit 0": lint("assets/print-base.css") == (0, {}),
        "a comment that mentions @page does not satisfy E003, nor trip W001":
            lint(commented) == (2, {"E003": 1}),
        "@page and @font-face are found through @import": lint(via_import) == (0, {}),
        "a remote @import \"https://...\" is E002": lint(remote_import) == (2, {"E002": 1}),
        "[control] a remote @import url(https://...) is E002":
            lint(remote_url_import) == (2, {"E002": 1}),
        "font-family with !important names a declared face": lint(important) == (0, {}),
        "[control] !important on an undeclared face is still W004":
            lint(undeclared) == (1, {"W004": 1}),
        "a missing linked stylesheet is an error": lint(missing_link)[0] == 2,
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        checks = cases(Path(d))
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(checks.values())
    print(f"\n{passed}/{len(checks)} passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
