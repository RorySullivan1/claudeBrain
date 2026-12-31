#!/usr/bin/env python3
"""Check ios-build.yml offline: its limits, and its shell steps against stand-ins for Xcode.

The steps are pulled out of the shipped file, not copied, so the probe can't drift from it. This
shows which project, scheme and simulator would be built. Only a Mac run shows that they build.

    python3 probe_ios_build.py        # needs bash, jq, PyYAML; exit 0 = every case passed
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
WORKFLOW = HERE.parent / "assets" / "ios-build.yml"
SAMPLE = HERE.parents[4] / ".github/workflows/ios-sample.yml"  # only in claudeBrain itself
failures = 0

# Prints FAKE_LIST after a line of package output, and records the arguments of `xcodebuild test`.
XCODEBUILD = """#!/bin/bash
case "$1" in
  -list) echo "Resolve Package Graph"; echo "$FAKE_LIST" ;;
  test) printf '%s\\n' "$@" > "$RUNNER_TEMP/test-args" ;;
esac
"""


def check(name: str, actual: object, expected: object) -> None:
    global failures
    ok = actual == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n     expected {expected!r}\n     got      {actual!r}"))


text = WORKFLOW.read_text(encoding="utf-8")
workflow = yaml.safe_load(text)
triggers = workflow[True]  # YAML 1.1 reads the key `on` as true
job = workflow["jobs"]["build-and-test"]
steps = {step.get("name", "checkout"): step for step in job["steps"]}

# --- Limits -----------------------------------------------------------------------------------

check("it runs only for pull requests and by hand", set(triggers), {"pull_request", "workflow_dispatch"})
check("its token can only read", (workflow["permissions"], job.get("permissions")), ({"contents": "read"}, None))
check("a newer push cancels the older run", workflow["concurrency"]["cancel-in-progress"], True)
check("a stuck run is stopped", job["timeout-minutes"], 30)
check("every action is pinned to a commit",
      [step["uses"] for step in job["steps"] if "uses" in step and not re.search(r"@[0-9a-f]{40}$", step["uses"])], [])
check("no ${{ }} is pasted into a script", [n for n, s in steps.items() if "${{" in s.get("run", "")], [])
check("it uses no secrets", "secrets." in text, False)


def runs_for(*changed: str) -> bool:
    """GitHub's rule for `paths`: per file the last matching pattern wins; one kept file is enough."""
    def matches(pattern: str, path: str) -> bool:
        regex = re.escape(pattern).replace(r"\*\*/", "(.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
        return re.fullmatch(regex, path) is not None

    def kept(path: str) -> bool:
        keep = False
        for pattern in triggers["pull_request"]["paths"]:
            if matches(pattern.removeprefix("!"), path):
                keep = not pattern.startswith("!")
        return keep
    return any(map(kept, changed))


for path in ("App/Counter.swift", "project.yml", ".xcode-version", "App/Assets.xcassets/logo.png",
             "App/data.json", "MyApp.xcodeproj/project.pbxproj", ".github/workflows/ios-build.yml"):
    check(f"a change to {path} builds", runs_for(path), True)
for path in ("README.md", "App/NOTES.md", "docs/plan.html", "LICENSE", ".gitignore", ".claude/settings.json",
             ".github/workflows/lint.yml", ".github/dependabot.yml"):
    check(f"a change to {path} alone doesn't", runs_for(path), False)
check("a change to docs and code builds", runs_for("README.md", "App/Counter.swift"), True)


# --- Steps ------------------------------------------------------------------------------------

def run_step(name: str, files: tuple[str, ...] = (), schemes: tuple[str, ...] = (), **env: str) -> tuple[int, str, str]:
    """Exit code, output, and what the step left for later steps or passed to `xcodebuild test`."""
    with tempfile.TemporaryDirectory() as root:
        app, temp, tools = (Path(root) / d for d in ("app", "temp", "tools"))
        for folder in (app, temp, tools):
            folder.mkdir()
        for file in files:
            (app / file).mkdir(parents=True)
        if "xcode_version" in env:
            (app / ".xcode-version").write_text(env.pop("xcode_version"))
        (tools / "xcodebuild").write_text(XCODEBUILD)
        (tools / "xcodebuild").chmod(0o755)
        kind = "workspace" if any(f.endswith(".xcworkspace") for f in files) else "project"
        done = subprocess.run(["bash", "-e", "-c", steps[name]["run"]], cwd=app, capture_output=True, text=True,
                              env={"PATH": f"{tools}:{os.environ['PATH']}", "RUNNER_TEMP": str(temp),
                                   "GITHUB_ENV": str(temp / "env"), "SCHEME": "", "SIMULATOR": "iPhone 17",
                                   "FAKE_LIST": json.dumps({kind: {"schemes": schemes}}, indent=2), **env})
        left = "".join(f.read_text() for f in (temp / "env", temp / "test-args") if f.exists())
        return done.returncode, done.stdout, left


def tested(*files: str, schemes: tuple[str, ...], **env: str) -> list[str] | str:
    """The container, scheme and simulator that would be tested, or the error."""
    code, out, args = run_step("Build and test", files, schemes, **env)
    if code:
        return next(line for line in out.splitlines() if line.startswith("::error::"))
    lines = args.splitlines()
    return [lines[1], lines[2], lines[lines.index("-scheme") + 1], lines[lines.index("-destination") + 1]]


PHONE = "platform=iOS Simulator,name=iPhone 17,OS=latest"
check("one project with one scheme needs no settings",
      tested("My App.xcodeproj", schemes=("Main",)), ["-project", "My App.xcodeproj", "Main", PHONE])
check("among several schemes, the project's own name wins",
      tested("App.xcodeproj", schemes=("AppTests", "App", "Lib")), ["-project", "App.xcodeproj", "App", PHONE])
check("a workspace is used ahead of its project",
      tested("App.xcodeproj", "App.xcworkspace", schemes=("App", "Lib")), ["-workspace", "App.xcworkspace", "App", PHONE])
check("the settings override both", tested("App.xcodeproj", schemes=("App",), SCHEME="Beta", SIMULATOR="iPad mini"),
      ["-project", "App.xcodeproj", "Beta", "platform=iOS Simulator,name=iPad mini,OS=latest"])
check("schemes it can't choose between are listed", str(tested("App.xcodeproj", schemes=("One", "Two"))).split(". ")[-1],
      "Set the IOS_SCHEME repository variable to one of: One,Two")
check("no schemes at all is an error", str(tested("App.xcodeproj", schemes=())).startswith("::error::Can't tell"), True)
check("an app in another folder is an error that names the setting",
      "IOS_APP_DIR" in tested("ios/App.xcodeproj", schemes=("App",)), True)
check("and shows where it is", "./ios/App.xcodeproj" in run_step("Build and test", ("ios/App.xcodeproj",))[1], True)

check("no .xcode-version keeps the runner's Xcode", run_step("Select Xcode")[::2], (0, ""))
code, out, _ = run_step("Select Xcode", xcode_version="99.9\r\n")
check("an Xcode the runner lacks stops the run, Windows line ending or not",
      (code != 0, "/Applications/Xcode_99.9.app, which" in out), (True, True))
check("no project.yml means nothing to generate", run_step("Generate the Xcode project")[0], 0)
check("with no results there is nothing to collect", run_step("Collect the results")[::2], (0, ""))

# --- claudeBrain's own copy -------------------------------------------------------------------

if SAMPLE.exists():
    sample = yaml.safe_load(SAMPLE.read_text(encoding="utf-8"))
    sample["name"] = workflow["name"]
    sample[True]["pull_request"]["paths"] = triggers["pull_request"]["paths"]
    sample["jobs"]["build-and-test"]["defaults"] = job["defaults"]
    check("ios-sample.yml, which runs on a Mac, matches the shipped file", sample, workflow)

print("all passed" if not failures else f"{failures} failed")
sys.exit(bool(failures))
