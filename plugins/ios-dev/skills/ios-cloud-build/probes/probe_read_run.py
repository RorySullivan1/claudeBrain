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
import tempfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "read_run.py"
FIXTURES = HERE / "fixtures"
EMPTY = FIXTURES / "does-not-exist"
COUNTER = "examples/ios-sample/App/Counter.swift"
failures = 0

sys.path.insert(0, str(SCRIPT.parent))
import read_run  # noqa: E402


def read(*args: object) -> tuple[int, dict]:
    done = subprocess.run([sys.executable, SCRIPT, "--json", *map(str, args)],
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
check("its name has no generated suffix", got["screenshots"][0]["name"], "Counter after one tap.png")
check("and it is a real picture", Path(got["screenshots"][0]["path"]).read_bytes()[:4], b"\x89PNG")

got_failed = got
code, got = read("--report", EMPTY)
check("no test is listed as passed when both failed", got_failed["passed_tests"], [])
check("a missing report is reported as no results, not as zero tests", got["tests"], None)


def wait_for(states: list[str | None], minutes: float) -> tuple[str, int]:
    """What finished_run does as the run moves through states (None: GitHub lists no run), and its sleeps."""
    left = list(states)

    def fetch() -> dict:
        state = left.pop(0) if len(left) > 1 else left[0]
        if state is None:
            raise read_run.NoRun("no run")
        return {"status": state, "html_url": "url"}

    with mock.patch.object(read_run.time, "sleep") as sleep:
        try:
            outcome = read_run.finished_run(fetch, minutes)["status"]
        except read_run.NotFinished as reason:
            outcome = type(reason).__name__
    return outcome, sleep.call_count


check("without --wait, an unfinished run is reported at once", wait_for(["in_progress"], 0), ("NotFinished", 0))
check("--wait returns the run when it finishes",
      wait_for([None, "queued", "in_progress", "completed"], 45), ("completed", 3))
check("--wait gives up when its time is over", wait_for(["queued"], 10), ("NotFinished", 10))
check("--wait gives up early when no run ever appears", wait_for([None], 45), ("NoRun", 3))


with tempfile.TemporaryDirectory() as root:
    (Path(root) / "tests.json").write_text(json.dumps({"testNodes": [{"children": [
        {"nodeType": "Test Case", "nodeIdentifier": "A/works()", "result": "Passed"},
        {"nodeType": "Test Case", "nodeIdentifier": "A/later()", "result": "Skipped"}]}]}))
    check("passed tests are named, skipped ones are not", read_run.test_results(Path(root)), (["A/works()"], []))
check("a very long log line is cut", len(read_run.log_errors("x" * 5000)[1][0]), read_run.LOG_WIDTH)

with tempfile.TemporaryDirectory() as root:
    # The layout of a real Maestro 2.14.0 run, with its failure message.
    (Path(root) / "maestro.xml").write_text("""<testsuites><testsuite tests="2" failures="1">
        <testcase name="Opens" status="SUCCESS"/>
        <testcase name="Saves" status="ERROR"><failure>Assertion is false: "Buy milk" is visible</failure></testcase>
        </testsuite></testsuites>""")
    picture = Path(root) / "maestro/2027-01-02_011506/Saves/screenshots/step-004.png"
    picture.parent.mkdir(parents=True)
    picture.touch()
    code, got = read("--report", root)
check("an Expo app's failed flow fails the run, with its message", (code, got["failed_tests"]),
      (1, [{"test": "Saves", "messages": ['Assertion is false: "Buy milk" is visible']}]))
check("its passed flow is named and counted", (got["passed_tests"], got["tests"]), (["Opens"], {"passed": 1, "failed": 1}))
check("its picture comes with the flow's name", [(s["test"], s["name"]) for s in got["screenshots"]], [("Saves", "step-004")])


def workflow_among(files: dict[str, str]) -> str:
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root) / ".github/workflows"
        folder.mkdir(parents=True)
        for name, text in files.items():
            (folder / name).write_text(text)
        with mock.patch.object(read_run, "run_command", return_value=root.encode()):
            try:
                return read_run.this_workflow()
            except read_run.CannotRead:
                return "asks for --workflow"


check("the iOS workflow is found by the report it uploads",
      workflow_among({"lint.yml": "", "app.yaml": "name: ios-report"}), "app.yaml")
check("two of them are not guessed between",
      workflow_among({"a.yml": "ios-report", "b.yml": "ios-report"}), "asks for --workflow")

print("all passed" if not failures else f"{failures} failed")
sys.exit(bool(failures))
