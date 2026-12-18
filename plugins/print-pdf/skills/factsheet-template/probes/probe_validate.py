#!/usr/bin/env python3
"""Probe the factsheet's fail-closed gate the way the skill runs it, then lint the staged template.

    python3 plugins/print-pdf/skills/factsheet-template/probes/probe_validate.py

`validate_context.py context.json` runs from the skill directory, and its exit code is the
gate: 2 means do not render, 1 means render with warnings. Each case copies sample-context.json,
injects one defect, and runs the validator as a subprocess:

- the six defects PROBES.md recorded (missing or future as-of date, free-text period,
  pre-formatted return, disclaimer prose, hand-authored disclaimer_text) each exit 2;
- a non-string asset path exits 2; 0.1.2 crashed with a traceback, which exits 1, the
  "warnings only, render" code;
- an `as_of` that is not a string, a `true` return, and a methodology list of numbers exit 2;
  0.1.2 let them through;
- a disclaimer_blocks entry that climbs out of assets/compliance/ exits 2; 0.1.2 accepted
  `../../SKILL.md` as approved copy;
- a context saved with a UTF-8 byte-order mark validates like any other; 0.1.2 called it invalid JSON;
- the template, staged the way SKILL.md step 2 stages it, lints clean.

Every case not marked (control) fails on 0.1.2 or if the check it names stops firing.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
VALIDATE = SKILL / "scripts" / "validate_context.py"
SAMPLE = json.loads((SKILL / "probes" / "sample-context.json").read_text(encoding="utf-8"))
ENGINE = SKILL.parent / "weasyprint-print-html"
LINT = ENGINE / "scripts" / "lint_print_html.py"


def validate(ctx: dict | str, tmp: Path, name: str, encoding: str = "utf-8") -> tuple[int, list]:
    """Exit code and the error fields, from `validate_context.py <file>` run in the skill dir."""
    path = tmp / f"{name}.json"
    path.write_text(ctx if isinstance(ctx, str) else json.dumps(ctx), encoding=encoding)
    proc = subprocess.run([sys.executable, str(VALIDATE), str(path), "--json"],
                          capture_output=True, text=True, cwd=SKILL, timeout=60)
    try:
        errors = [p["field"] for p in json.loads(proc.stdout)["problems"] if p["severity"] == "error"]
    except (ValueError, KeyError):
        errors = []
    return proc.returncode, errors


def mutated(change) -> dict:
    ctx = copy.deepcopy(SAMPLE)
    change(ctx)
    return ctx


def gate_cases(tmp: Path) -> dict[str, bool]:
    future = (dt.date.today() + dt.timedelta(days=400)).isoformat()
    period = lambda c: c["performance"]["periods"][0]
    defects = {
        "as_of_date removed": lambda c: c.pop("as_of_date"),
        "as_of_date in the future": lambda c: c.update(as_of_date=future),
        "a free-text period": lambda c: period(c).update(period="last month"),
        "a pre-formatted return string": lambda c: period(c).update(return_pct="+2.41%"),
        "disclaimer prose in disclaimer_blocks": lambda c: c["disclaimer_blocks"].__setitem__(
            0, "Past performance is not a reliable indicator of future results."),
        "a hand-authored disclaimer_text": lambda c: c.update(disclaimer_text=["Approved."]),
        "a non-string chart_path": lambda c: c["performance"].update(chart_path=5),
        "a non-string logo_path": lambda c: c.update(logo_path=["logo.png"]),
        "an as_of that is a number": lambda c: period(c).update(as_of=20260831),
        "a return of `true`": lambda c: period(c).update(return_pct=True),
        "a methodology list of numbers": lambda c: c.update(methodology=[1, 2]),
        "a disclaimer path out of assets/compliance/": lambda c: c["disclaimer_blocks"].__setitem__(
            0, "../../SKILL.md"),
        "an absolute disclaimer path": lambda c: c["disclaimer_blocks"].__setitem__(
            0, str(SKILL / "SKILL.md")),
    }
    checks = {}
    for i, (label, change) in enumerate(defects.items()):
        code, errors = validate(mutated(change), tmp, f"defect{i}")
        checks[f"{label} exits 2 with a named error"] = code == 2 and bool(errors)

    code, errors = validate(SAMPLE, tmp, "sample")
    checks["[control] the sample passes with warnings only, exit 1"] = (code, errors) == (1, [])
    bom = validate(json.dumps(SAMPLE), tmp, "bom", encoding="utf-8-sig")
    checks["a context with a UTF-8 BOM validates like the sample"] = bom == (1, [])
    checks["[control] a context that is not JSON exits 2"] = validate("{nope", tmp, "garbled")[0] == 2
    checks["[control] a context that is not an object exits 2"] = validate("[]", tmp, "list")[0] == 2
    contract = subprocess.run([sys.executable, str(VALIDATE), "--print-contract"],
                              capture_output=True, text=True, cwd=SKILL, timeout=60)
    checks["[control] --print-contract exits 0 and lists as_of_date"] = (
        contract.returncode == 0 and "as_of_date" in contract.stdout)
    return checks


def staged_lint_cases(tmp: Path) -> dict[str, bool]:
    """SKILL.md step 2: one render directory holding the template, both sheets, fonts/,
    compliance/ and the chart. Linted in place the @import of print-base.css cannot resolve."""
    stage = tmp / "stage"
    stage.mkdir()
    assets = SKILL / "assets"
    for name in ("factsheet.html.j2", "factsheet.css"):
        shutil.copy(assets / name, stage)
    shutil.copy(ENGINE / "assets" / "print-base.css", stage)
    shutil.copytree(assets / "fonts", stage / "fonts")
    shutil.copytree(assets / "compliance", stage / "compliance")
    shutil.copy(SKILL / "probes" / "sample-performance.svg", stage)
    lint = lambda: subprocess.run([sys.executable, str(LINT), "factsheet.html.j2"],
                                  capture_output=True, text=True, cwd=stage, timeout=60)
    staged = lint().returncode
    (stage / "print-base.css").unlink()
    unstaged = lint().returncode
    return {
        "the staged factsheet template lints clean, exit 0": staged == 0,
        "[control] without print-base.css staged, lint exits 2": unstaged == 2,
    }


def main() -> int:
    checks: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as d:
        for fn in (gate_cases, staged_lint_cases):
            sub = Path(d) / fn.__name__
            sub.mkdir()
            checks.update(fn(sub))
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(checks.values())
    print(f"\n{passed}/{len(checks)} passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
