#!/usr/bin/env python3
"""Run read_run.py against saved output from real Mac runs, with no network.

Each fixtures/ folder is the report one real run of the ios-sample workflow uploaded. The error
runs carried a planted defect. compile-error.log is the matching part of that run's job log.

    python3 probe_read_run.py        # exit 0 = every case passed
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
EMPTY = FIXTURES / "does-not-exist"
COUNTER = "examples/ios-sample/App/Counter.swift"
failures = 0


def read(*args: object) -> tuple[int, dict]:
    done = subprocess.run([sys.executable, HERE / "read_run.py", "--json", *map(str, args)],
                          capture_output=True, text=True)
    return done.returncode, json.loads(done.stdout) if done.stdout else {"stderr": done.stderr}


def check(name: str, actual: object, expected: object) -> None:
    global failures
    ok = actual == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n     expected {expected!r}\n     got      {actual!r}"))


code, got = read("--report", FIXTURES / "compile-error")
check("a compile error fails the run", code, 1)
check("it comes back with its file, line and message, ahead of errors with no file", got["errors"][0],
      {"file": COUNTER, "line": 5, "column": 20,
       "message": "Cannot convert return expression of type 'Int' to return type 'String'"})

code, got = read("--report", EMPTY, "--log", FIXTURES / "compile-error.log")
check("with no report, the job log gives the same place, once",
      [(e["file"], e["line"], e["column"]) for e in got["errors"]], [(COUNTER, 5, 20)])
check("and still fails the run", code, 1)


code, got = read("--report", FIXTURES / "failed-tests")
check("a failing test fails the run", code, 1)
check("each failing test comes back with its name and message", got["failed_tests"], [
    {"test": "labelFollowsTheCount()",
     "messages": ['CounterTests.swift:10: Expectation failed: (counter.label → "2 taps") == "two taps"']},
    {"test": "CounterUITests/testTappingTheButtonUpdatesTheCount()",
     "messages": ['CounterUITests.swift:21: XCTAssertEqual failed: ("1 tap") is not equal to ("one tap")']},
])
check("the test counts are Xcode's", got["tests"], {"passed": 0, "failed": 2})
check("only the screenshot is listed, not the video or the tap record",
      [Path(s["path"]).suffix for s in got["screenshots"]], [".png"])
check("and it is a real picture", Path(got["screenshots"][0]["path"]).read_bytes()[:4], b"\x89PNG")

code, got = read("--report", EMPTY)
check("a missing report is reported as no results, not as zero tests", got["tests"], None)

print("all passed" if not failures else f"{failures} failed")
sys.exit(bool(failures))
