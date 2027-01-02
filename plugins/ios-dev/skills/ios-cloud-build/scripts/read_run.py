#!/usr/bin/env python3
"""Read a Mac run's build errors, failed tests and screenshots without a Mac.

Finds the iOS workflow's run for a commit, downloads the report it uploaded and prints what went
wrong. When a run left no report, or the report doesn't explain the failure, the errors come from
the job log instead. Needs Python 3.9+ and a signed-in `gh`; uses only `gh api` over REST.

    python3 read_run.py                       # the run for HEAD
    python3 read_run.py --wait 45             # wait up to 45 minutes for that run to finish
    python3 read_run.py --commit 1a2b3c4      # the run for another commit
    python3 read_run.py --run 52632848031     # one run by its id
    python3 read_run.py --report DIR [--log FILE]   # offline: a saved report, a saved log

The iOS workflow is the one in .github/workflows that uploads an `ios-report` artifact; name it with
--workflow if there are several.

Exit code: 0 the run passed, 1 it failed, 2 it couldn't be read, 3 there is no finished run yet.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ElementTree
import zipfile
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ARTIFACT = "ios-report"
IMAGES = {".png", ".jpg", ".jpeg", ".heic"}
CHECKOUT = re.compile(r"^/Users/runner/work/[^/]+/[^/]+/")
LOG_TIME = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
LOG_ERROR = re.compile(r"^(?P<file>/.+?):(?P<line>\d+):(?:(?P<column>\d+):)? (?:fatal )?error: (?P<message>.+)$")
LOG_TAIL = 30
LOG_WIDTH = 300  # xcodebuild prints whole compiler commands on one line
NAME_SUFFIX = re.compile(r"_\d+_[0-9A-F-]{36}(?=\.\w+$)")
POLL_SECONDS = 60
NO_RUN_SECONDS = 180  # GitHub lists a run within seconds of a push; after this, none is coming


class CannotRead(Exception):
    pass


class NotFinished(Exception):
    pass


class NoRun(NotFinished):
    pass


# --- GitHub -----------------------------------------------------------------------------------

def run_command(*args: str) -> bytes:
    try:
        done = subprocess.run(args, capture_output=True)
    except FileNotFoundError:
        raise CannotRead(f"{args[0]} is not installed") from None
    if done.returncode:
        raise CannotRead(f"`{' '.join(args)}` failed: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def api(path: str) -> bytes:
    return run_command("gh", "api", path)


def this_repo() -> str:
    url = run_command("git", "remote", "get-url", "origin").decode().strip()
    return "/".join(re.split(r"[/:]", url.removesuffix(".git"))[-2:])


def this_workflow() -> str:
    folder = Path(run_command("git", "rev-parse", "--show-toplevel").decode().strip()) / ".github/workflows"
    found = sorted(path.name for path in folder.glob("*.y*ml") if ARTIFACT in path.read_text(encoding="utf-8"))
    if len(found) != 1:
        raise CannotRead(f"{len(found)} workflows upload {ARTIFACT} ({', '.join(found) or 'none'}): "
                         "name the iOS one with --workflow")
    return found[0]


def find_run(repo: str, workflow: str, commit: str) -> dict:
    # The API matches head_sha only against a full SHA.
    sha = run_command("git", "rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()
    runs = json.loads(api(f"repos/{repo}/actions/workflows/{workflow}/runs?head_sha={sha}"))["workflow_runs"]
    if not runs:
        raise NoRun(f"no {workflow} run for {sha[:7]}: is it pushed, does the push match the workflow's "
                    "triggers, and is its pull request free of merge conflicts?")
    return max(runs, key=lambda run: run["created_at"])


def finished_run(fetch: Callable[[], dict], wait_minutes: float) -> dict:
    """The run once it has completed, checking again until wait_minutes have passed."""
    waited = 0
    while True:
        try:
            run = fetch()
            if run["status"] == "completed":
                return run
            raise NotFinished(f"still {run['status']}: {run['html_url']}")
        except NotFinished as reason:
            limit = wait_minutes * 60
            if isinstance(reason, NoRun):
                limit = min(limit, NO_RUN_SECONDS)
            if waited >= limit:
                raise
        time.sleep(POLL_SECONDS)
        waited += POLL_SECONDS


def download_report(repo: str, run_id: int, out: Path) -> bool:
    found = json.loads(api(f"repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100"))["artifacts"]
    found = [a for a in found if a["name"] == ARTIFACT and not a["expired"]]
    if not found:
        return False
    newest = max(found, key=lambda a: a["created_at"])
    with zipfile.ZipFile(io.BytesIO(api(f"repos/{repo}/actions/artifacts/{newest['id']}/zip"))) as archive:
        archive.extractall(out)
    return True


def failed_jobs(repo: str, run_id: int) -> list[dict]:
    jobs = json.loads(api(f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100"))["jobs"]
    return [job for job in jobs if job["conclusion"] not in ("success", "skipped", "neutral")]


def explain(repo: str, job: dict) -> dict:
    """Why a job failed, from its log, or from GitHub's own notes when it never got a runner."""
    if job.get("steps"):
        return from_log(api(f"repos/{repo}/actions/jobs/{job['id']}/logs").decode("utf-8", "replace"))
    # An Actions job and its check run share an id.
    notes = json.loads(api(f"repos/{repo}/check-runs/{job['id']}/annotations"))
    return {"github_notes": [note["message"] for note in notes]}


# --- The report -------------------------------------------------------------------------------

def load(path: Path) -> dict:
    """A report file, or {} when its xcresulttool command had nothing to write."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def build_errors(report: Path) -> list[dict]:
    errors = []
    for issue in load(report / "build-results.json").get("errors", []):
        url = urlsplit(issue.get("sourceURL") or "")
        spot = parse_qs(url.fragment)
        # Xcode counts lines and columns from 0 here, and from 1 everywhere a person sees them.
        line, column = (int(spot[k][0]) + 1 if k in spot else None
                        for k in ("StartingLineNumber", "StartingColumnNumber"))
        errors.append({"file": CHECKOUT.sub("", unquote(url.path)) or None, "line": line,
                       "column": column, "message": issue.get("message", "")})
    # Xcode puts "Testing cancelled because the build failed." first; what has a file explains it.
    return sorted(errors, key=lambda e: e["file"] is None)


def test_results(report: Path) -> tuple[list[str], list[dict]]:
    """The names of the passed tests, and the failed tests with their messages."""
    passed, failures = [], []

    def messages(node: dict) -> list[str]:
        own = [node["name"]] if node.get("nodeType") == "Failure Message" else []
        return own + [m for child in node.get("children", []) for m in messages(child)]

    def walk(node: dict) -> None:
        if node.get("nodeType") == "Test Case":
            name = node.get("nodeIdentifier") or node["name"]
            if node.get("result") == "Failed":
                failures.append({"test": name, "messages": messages(node)})
            elif node.get("result") == "Passed":
                passed.append(name)
            return
        for child in node.get("children", []):
            walk(child)

    for root in load(report / "tests.json").get("testNodes", []):
        walk(root)
    return passed, failures


def maestro_results(report: Path) -> tuple[list[str], list[dict]] | None:
    """The same for an Expo app, whose screen tests are Maestro's and come as a JUnit file."""
    try:
        cases = list(ElementTree.parse(report / "maestro.xml").iter("testcase"))
    except (FileNotFoundError, ElementTree.ParseError):
        return None
    passed, failures = [], []
    for case in cases:
        problems = [*case.findall("failure"), *case.findall("error")]
        if problems:
            failures.append({"test": case.get("name"),
                             "messages": [(p.text or p.get("message") or "").strip() for p in problems]})
        elif case.get("status", "SUCCESS") == "SUCCESS":
            passed.append(case.get("name"))
    return passed, failures


def screenshots(report: Path) -> list[dict]:
    folder = report / "attachments"
    manifest = load(folder / "manifest.json") or []
    return [{"test": test.get("testIdentifier"), "name": NAME_SUFFIX.sub("", item.get("suggestedHumanReadableName") or ""),
             "path": str(folder / item["exportedFileName"])}
            for test in manifest for item in test.get("attachments", [])
            if Path(item["exportedFileName"]).suffix.lower() in IMAGES] + [
            {"test": path.relative_to(report / "maestro").parts[1], "name": path.stem, "path": str(path)}
            for path in sorted((report / "maestro").glob("*/*/**/*")) if path.suffix.lower() in IMAGES]


def log_errors(log: str) -> tuple[list[dict], list[str]]:
    """Compiler errors in a job log, and the lines before the first failed step's end."""
    lines = [ANSI.sub("", LOG_TIME.sub("", line)) for line in log.splitlines()]
    errors = []
    for line in lines:
        if match := LOG_ERROR.match(line):
            error = {"file": CHECKOUT.sub("", match["file"]), "line": int(match["line"]),
                     "column": int(match["column"]) if match["column"] else None,
                     "message": match["message"]}
            if error not in errors:  # xcodebuild repeats each error in its closing summary
                errors.append(error)
    end = next((i for i, line in enumerate(lines) if line.startswith("##[error]")), len(lines) - 1)
    return errors, [line[:LOG_WIDTH] for line in lines[max(0, end + 1 - LOG_TAIL):end + 1]]


# --- Output -----------------------------------------------------------------------------------

def read(report: Path, log: str | None) -> dict:
    summary = load(report / "test-summary.json")
    passed, failed = test_results(report)
    tests = {"passed": summary.get("passedTests", 0), "failed": summary.get("failedTests", 0)} if summary else None
    if maestro := maestro_results(report):
        passed, failed = maestro
        tests = {"passed": len(passed), "failed": len(failed)}
    return {"errors": build_errors(report), "failed_tests": failed, "passed_tests": passed, "tests": tests,
            "screenshots": screenshots(report), "log_tail": []} | (from_log(log) if log else {})


def from_log(log: str) -> dict:
    errors, tail = log_errors(log)
    return {"errors": errors} if errors else {"log_tail": tail}


def render(result: dict) -> str:
    out = []
    if run := result.get("run"):
        out.append(f"{run['conclusion']}: {run['url']}")
    out += [f"failed step: {step}" for step in result.get("failed_steps", [])]
    out += [f"GitHub: {note}" for note in result.get("github_notes", [])]
    if result["errors"]:
        out.append(f"\nBuild errors ({len(result['errors'])})")
        for e in result["errors"]:
            spot = ":".join(str(e[k]) for k in ("file", "line", "column") if e[k] is not None)
            out.append(f"  {spot or '(no file)'}: {e['message']}")
    if result["failed_tests"]:
        out.append(f"\nFailed tests ({len(result['failed_tests'])})")
        for t in result["failed_tests"]:
            out += [f"  {t['test']}", *(f"    {m}" for m in t["messages"])]
    tests = result["tests"]
    out.append(f"\nTests: {tests['passed']} passed, {tests['failed']} failed" if tests
               else "\nTests: no results in the report")
    out += [f"  passed: {name}" for name in result["passed_tests"]]
    if result["screenshots"]:
        out.append(f"\nScreenshots ({len(result['screenshots'])})")
        out += [f"  {s['path']}  ({s['test']}: {s['name']})" for s in result["screenshots"]]
    if result["log_tail"]:
        out += ["\nEnd of the failed step's log", *(f"  {line}" for line in result["log_tail"])]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--commit", default="HEAD")
    parser.add_argument("--run", type=int, help="a run id, instead of a commit")
    parser.add_argument("--repo", help="owner/name; default: the origin remote")
    parser.add_argument("--workflow", help="its file name; default: the one that uploads ios-report")
    parser.add_argument("--wait", type=float, default=0, metavar="MINUTES", help="wait this long for the run to finish")
    parser.add_argument("--out", type=Path, help="where to put the report; default: a new temporary folder")
    parser.add_argument("--report", type=Path, help="read this saved report and make no network calls")
    parser.add_argument("--log", type=Path, help="with --report: a saved job log")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = parser.parse_args()

    if args.report:
        result = read(args.report, args.log.read_text(encoding="utf-8") if args.log else None)
        failed = bool(result["errors"] or result["failed_tests"] or result["log_tail"])
    else:
        repo = args.repo or this_repo()
        if args.run:
            def fetch() -> dict: return json.loads(api(f"repos/{repo}/actions/runs/{args.run}"))
        else:
            workflow = args.workflow or this_workflow()
            def fetch() -> dict: return find_run(repo, workflow, args.commit)
        run = finished_run(fetch, args.wait)
        out = args.out or Path(tempfile.mkdtemp(prefix="ios-report-"))
        download_report(repo, run["id"], out)
        failed = run["conclusion"] != "success"
        result = read(out, None)
        jobs = failed_jobs(repo, run["id"]) if failed else []
        # A job stopped partway has a log, but nothing in it failed.
        stopped = run["conclusion"] == "cancelled" and jobs and jobs[0].get("steps")
        if jobs and not stopped and not (result["errors"] or result["failed_tests"]):
            result |= explain(repo, jobs[0])
        result["run"] = {"id": run["id"], "conclusion": run["conclusion"], "url": run["html_url"]}
        result["failed_steps"] = [f"{job['name']} / {step['name']}" for job in jobs
                                  for step in job.get("steps", []) if step["conclusion"] == "failure"]

    print(json.dumps(result, indent=2) if args.json else render(result))
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except NotFinished as reason:
        print(reason, file=sys.stderr)
        sys.exit(3)
    except CannotRead as reason:
        print(f"cannot read the run: {reason}", file=sys.stderr)
        sys.exit(2)
