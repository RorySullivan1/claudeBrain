#!/usr/bin/env python3
"""Check expo-ios-build.yml offline: its limits, and its shell steps against stand-ins for a Mac's tools.

The steps are pulled out of the shipped file, not copied. Only a Mac run shows that an app builds.

    python3 probe_expo_build.py        # needs bash, jq, PyYAML; exit 0 = every case passed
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
WORKFLOW = HERE.parent / "assets" / "expo-ios-build.yml"
SWIFT = HERE.parents[1] / "ios-cloud-build/assets/ios-build.yml"
failures = 0

# Every stand-in appends its own command line to the log.
LOG = '#!/bin/bash\necho "$(basename "$0") $*" >> "$LOG"\n'
DEVICES = {"devices": {"iOS-26-4": [{"name": "iPhone 17", "udid": "OLD"}],
                       "iOS-26-5": [{"name": "iPhone 17", "udid": "NEW"}, {"name": "iPhone Air", "udid": "AIR"}]}}
TOOLS = {
    "npm": '[ "$(grep -c "^npm" "$LOG")" -ge "$NPM_WORKS_ON" ]\n',
    "npx": 'mkdir -p ios; [ -z "$PODS" ] || touch ios/Podfile\n',
    "pod": "",
    "xcodebuild": "",
    "xcrun": f"case \"$*\" in *list*) echo '{json.dumps(DEVICES)}' ;; esac\n",
}


def check(name: str, actual: object, expected: object) -> None:
    global failures
    ok = actual == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n     expected {expected!r}\n     got      {actual!r}"))


text = WORKFLOW.read_text(encoding="utf-8")
workflow, swift = yaml.safe_load(text), yaml.safe_load(SWIFT.read_text(encoding="utf-8"))
job, swift_job = workflow["jobs"]["build-and-test"], swift["jobs"]["build-and-test"]
steps = {step.get("name", "checkout"): step for step in job["steps"]}
swift_steps = {step.get("name", "checkout"): step for step in swift_job["steps"]}

# probe_ios_build.py tests the Swift workflow's limits; the parts both have must stay the same.
paths = [p.replace("expo-ios-build.yml", "ios-build.yml") for p in workflow[True]["pull_request"]["paths"]]
check("it starts for the same changes as the Swift workflow", paths, swift[True]["pull_request"]["paths"])
check("and only for pull requests and by hand", set(workflow[True]), {"pull_request", "workflow_dispatch"})
for part in ("permissions", "concurrency"):
    check(f"it has the same {part}", workflow[part], swift[part])
check("it has the same defaults", job["defaults"], swift_job["defaults"])
check("it uses Apple silicon, because Intel is far slower, unless told otherwise", job["runs-on"],
      "${{ vars.IOS_RUNNER || 'macos-26' }}")
for name in ("checkout", "Select Xcode", "Upload the results"):
    check(f"the step '{name}' is the same", steps[name], swift_steps[name])
check("a stuck run is stopped", job["timeout-minutes"], 60)
check("no ${{ }} is pasted into a script", [n for n, s in steps.items() if "${{" in s.get("run", "")], [])
check("it uses no secrets", "secrets." in text, False)


def run_step(name: str, files: tuple[str, ...] = (), **env: str) -> tuple[int, str, list[str]]:
    """Exit code, output, and the commands the step ran."""
    with tempfile.TemporaryDirectory() as root:
        app, temp, tools = (Path(root) / d for d in ("app", "temp", "tools"))
        for folder in (app, temp / "maestro/bin", temp / "DerivedData/Build/Products/Release-iphonesimulator/App.app", tools):
            folder.mkdir(parents=True)
        for file in files:
            (app / file).parent.mkdir(parents=True, exist_ok=True)
            (app / file).touch()
        log = temp / "log"
        log.touch()
        for tool, body in TOOLS.items():
            (tools / tool).write_text(LOG + body)
        (temp / "maestro/bin/maestro").write_text(LOG)
        for tool in (*tools.iterdir(), temp / "maestro/bin/maestro"):
            tool.chmod(0o755)
        done = subprocess.run(["bash", "-e", "-c", steps[name]["run"]], cwd=app, capture_output=True, text=True,
                              env={"PATH": f"{tools}:{os.environ['PATH']}", "RUNNER_TEMP": str(temp), "LOG": str(log),
                                   "SIMULATOR": "iPhone 17", "NPM_WORKS_ON": "1", "PODS": "", "DEVICE": "NEW",
                                   "GITHUB_ENV": str(log), **env})
        return done.returncode, done.stdout, log.read_text().replace(str(temp), "TEMP").splitlines()


LOCK = ("package-lock.json",)
code, out, ran = run_step("Install the packages")
check("no package-lock.json stops the run and names the setting", (code, "IOS_APP_DIR" in out, ran), (1, True, []))
check("a good install runs once", [len(run_step("Install the packages", LOCK)[2])], [1])
code, _, ran = run_step("Install the packages", LOCK, NPM_WORKS_ON="3")
check("a download that stalls twice is tried a third time", (code, len(ran)), (0, 3))
code, _, ran = run_step("Install the packages", LOCK, NPM_WORKS_ON="9")
check("and then the run fails", (code, len(ran)), (1, 3))

check("an app that uses CocoaPods installs them", run_step("Generate the Xcode project", PODS="1")[2][-1], "pod install")
check("one that doesn't skips it", [c.split()[0] for c in run_step("Generate the Xcode project")[2]], ["npx"])

for made, expected in ((("ios/My.xcodeproj/x", "ios/My.xcworkspace/x"), "-workspace My.xcworkspace -scheme My "),
                       (("ios/My.xcodeproj/x",), "-project My.xcodeproj -scheme My ")):
    built = run_step("Build the app", made)[2][-1]
    check(f"it builds {expected.split()[1]}", re.search(r"xcodebuild build (.*?)-configuration Release", built)[1], expected)

code, _, ran = run_step("Find the simulator")
check("the newest iOS that has the chosen iPhone is picked for later steps",
      (code, ran[1:]), (0, ["DEVICE=NEW"]))
code, out, _ = run_step("Find the simulator", SIMULATOR="iPhone 3G")
check("an iPhone this Mac lacks stops the run and names the setting", (code, "IOS_SIMULATOR" in out), (1, True))

code, _, ran = run_step("Test in the simulator", (".maestro/save.yaml",))
check("the flows are run there", ran[-1].startswith("maestro --device NEW test --format junit"), True)
check("with no build there is nothing to collect", run_step("Collect the results")[0], 0)

print("all passed" if not failures else f"{failures} failed")
sys.exit(bool(failures))
