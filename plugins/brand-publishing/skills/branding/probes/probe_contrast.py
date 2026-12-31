#!/usr/bin/env python3
"""Probe the branding skill's contrast checker the way SKILL.md runs it.

    python3 plugins/brand-publishing/skills/branding/probes/probe_contrast.py

`references/contrast.py` runs as a subprocess with `"#FG on #BG"` pairs, and with --self-test:

- the documented pair (`#1A1A1A on #F5F5F5`) still measures 15.96:1, and the 4.5:1 boundary
  pair (#767676 passes, #777777 fails) still discriminates;
- the printed ratio never reads as a pass the verdict denies: #959595 on white is 2.995:1,
  which 0.2.1 printed as "3.00:1" beside a fail, and the skill records the printed figure;
- a colour that is not hex exits 2; 0.2.1 took `#-1-1-1` (int("-1", 16) is -1) and
  reported 21.13:1, a ratio no two colours can have;
- --self-test passes, and FAILS when the luminance curve is broken, so its PASS means something.

Every case not marked (control) fails on 0.2.1 or if the check it names stops working.
"""
from __future__ import annotations

import importlib.util
import io
import re
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
CONTRAST = SKILL / "references" / "contrast.py"


def run(*args: str) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(CONTRAST), *args], capture_output=True,
                          text=True, cwd=SKILL, timeout=60)
    return proc.returncode, proc.stdout


def ratio(line: str) -> float | None:
    m = re.search(r": (\d+\.\d\d):1", line)
    return float(m.group(1)) if m else None


def passed(line: str) -> set[str]:
    """The thresholds a report line says the pair passes."""
    return set(line.split(" — ", 1)[-1].split(", "))


def self_test_with_linear_curve() -> int:
    """The self-test, run against a luminance curve with the sRGB gamma removed."""
    spec = importlib.util.spec_from_file_location("contrast_mutant", CONTRAST)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._channel = lambda value: value / 255
    with redirect_stdout(io.StringIO()):
        return module.self_test()


def cases() -> dict[str, bool]:
    code, out = run("#1A1A1A on #F5F5F5", "#767676 on #FFFFFF", "#777777 on #FFFFFF")
    documented, passes, misses = out.splitlines()
    _, near = run("#959595 on #FFFFFF")
    _, ui_near = run("#595959 on #000000")
    bad = {spec: run(f"{spec} on #FFFFFF")[0] for spec in ("#-1-1-1", "#+f+f+f", "#12345", "red")}
    self_code, self_out = run("--self-test")
    return {
        "[control] the documented pair measures 15.96:1": code == 0 and ratio(documented) == 15.96,
        "[control] #767676 on white passes AA normal text": "AA normal_text" in passed(passes),
        "[control] #777777 on white misses AA normal text": "AA normal_text" not in passed(misses),
        "a 2.995:1 pair prints below 3.00 when it fails 3:1":
            "AA large_text" not in passed(near) and ratio(near) < 3.0,
        "a 2.998:1 pair on black prints below 3.00 too":
            "AA ui_and_graphics" not in passed(ui_near) and ratio(ui_near) < 3.0,
        "#-1-1-1 is not a colour: exit 2": bad["#-1-1-1"] == 2,
        "#+f+f+f is not a colour: exit 2": bad["#+f+f+f"] == 2,
        "[control] five hex digits exit 2": bad["#12345"] == 2,
        "[control] a colour name exits 2": bad["red"] == 2,
        "[control] --self-test passes": self_code == 0 and "self-test: PASS" in self_out,
        "--self-test fails on a luminance curve without the sRGB gamma":
            self_test_with_linear_curve() != 0,
    }


def main() -> int:
    checks = cases()
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(checks.values())
    print(f"\n{passed}/{len(checks)} passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
