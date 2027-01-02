---
name: ios-cloud-build
description: >-
  Load before changing, building or testing an iOS app with no Mac: push, build on a GitHub Mac
  runner, read errors, tests, screenshots. Use on "does the app build", "show me the screen".
---

# iOS cloud build

**Routes to:** `expo-development`, `ios-app-planning`, `swiftui-development`

Build and test an iOS app from a machine that can't run Xcode, such as a Linux cloud session or a
Windows PC. A GitHub Mac runner does the building; you push, wait, read what came back and fix it.
Nothing here needs an Apple account, because simulator builds are not signed with one.

**Until a Mac run passes, the change is unproven.** Reading Swift is not compiling it. Never say
that the app builds, or that a screen looks right, without a run for that exact commit.

If `xcodebuild -version` works on this machine, build here instead.

**If the user is new to iOS**, explain an Apple term the first time it affects them, such as a scheme they
must choose or a signing error. Search `${CLAUDE_PLUGIN_ROOT}/references/plain-language-terms.md` for
that one term; its first lines say how.

**An Expo app** (`expo` in its `package.json`) has other quick checks, another workflow and its own kind of
screen test: read `expo-development` for those. Waiting for a run and reading it, below, are the same.

## Before the first change

1. **Find the workflow** in `.github/workflows` that runs `xcodebuild` and uploads an `ios-report`
   artifact. Read it: what triggers it, which paths it watches, which scheme and simulator it uses.
   If there is none, see [No workflow yet](#no-workflow-yet).
2. **Find the project definition.** If there is a `project.yml`, XcodeGen generates the Xcode project
   from it: edit that file, never the `.xcodeproj`. Its `sources` decide which files get built.
3. **Check the cost.** `gh api repos/OWNER/REPO --jq .private` says whether the repository is private.
   Standard runners are
   [free on public repositories](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).
   In a private one a Mac costs
   [$0.062 a minute](https://docs.github.com/en/billing/reference/actions-runner-pricing) past the
   plan's included usage, so claudeBrain's one-screen sample costs about $0.31 a run on Apple silicon
   and $0.74 on Intel. Tell the user before the first run there.
4. **Check for a run in progress** with the script below. If one is testing work that isn't yours,
   let it finish before you push.

## The loop

1. **Change the code, and the test that proves it.** Logic gets a unit test. A visible change gets a
   UI test that reaches the screen and keeps a screenshot (below).
2. **Reread the diff as the compiler would.** A Mac run takes minutes, so catch the cheap mistakes
   first: a missing `import`, a renamed symbol still used elsewhere, a new file outside `sources`, a
   test that still expects the old text, a README that describes the old behaviour. Search for every
   use of anything you renamed. Then run the [quick checks](#quick-checks-without-a-mac).
3. **Commit and push once**, with everything that belongs together. Most workflows cancel an older
   run when a new push arrives, so don't push again while you want the current result.
4. **Make sure a run starts.** If the workflow runs on `pull_request`, a push alone does nothing
   until a pull request is open, and a draft counts. Open one if the user has asked for a pull request
   or agreed to one; otherwise ask. A pull request with a merge conflict
   [gets no run](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).
5. **Wait without holding the session.** If this session can subscribe to the pull request's
   activity, do that and end the turn; read the run when the event arrives. Otherwise run the script
   below with `--wait 45` as a background command. If neither is possible, run it with `--wait 9`,
   which fits a 10-minute command limit, and again each time it exits 3. claudeBrain's one-screen
   sample app takes 5 to 12 minutes, plus any queue for a Mac.
6. **Read the run:**

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/ios-cloud-build/scripts/read_run.py"
   ```

   It takes the run for `HEAD`, and prints each build error with its file and line, each failed test
   with its message, the names of the passed tests, and the path of each downloaded screenshot.
   `--commit`, `--run` and `--json` are there when you need them. It uses `gh api`; run it even if
   `gh auth status` complains, since that check can fail in a cloud session where `gh api` works.
7. **Act on the result**, using the table, and repeat until it passes.
8. **Open every screenshot** with the Read tool and compare it with what was asked. A passing test
   can sit on a clipped label or an empty screen. An iOS notification may cover the top of the
   simulator's screen; it is not part of the app.
9. **Give the user the screenshot itself**, sent or attached the way this session delivers files. They can't
   open a path in your temporary folder. The report on GitHub expires too, on the date its workflow sets.

| Result | What it means | Do |
|---|---|---|
| Exit 0 | Built, and the tests passed | Check that your new test is among the passed ones, then look at the screenshots |
| Exit 1, build errors | The code didn't compile, so no test ran | Fix the first error in each file; later ones often follow from it |
| Exit 1, failed tests | It compiled and a test disagreed | Decide which is wrong, the code or the test. Never loosen a test just to pass |
| Exit 1, a `GitHub:` note and nothing else | The job never got a Mac | Change no code. See [No Mac available](#no-mac-available) |
| Exit 1, `cancelled` | Usually a newer push replaced it; the code wasn't judged | Read the newer commit's run |
| Exit 1, only a log tail | A setup step failed, such as a missing Xcode version | Fix the workflow or the pinned version, not the app |
| Exit 2 | The run couldn't be read | The message says why: `gh`, access, or which workflow |
| Exit 3 | No finished run | It is still going, or none started: check step 4 |

**After three failed runs on the same error, stop** and tell the user what you tried and what the
error says. More guesses cost Mac time and rarely land.

## Quick checks without a Mac

Swift runs on Linux, but SwiftUI and UIKit don't. This script checks what it can there, in seconds:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/ios-cloud-build/scripts/check_swift.py" path/to/app
```

The folder is the one that holds `project.yml` or the Xcode project. The script checks:

| Check | Covers |
|---|---|
| Syntax | Every Swift file |
| Types, missing imports, concurrency rules | Files that use nothing from Apple's own frameworks |
| Unit tests | Tests that need only those files |

- **Exit 0:** nothing found. It lists the files left to the Mac, so a misspelled SwiftUI modifier is
  still possible. This is never proof that the app builds.
- **Exit 1:** fix what it names, then run it again. A syntax error is always real. A compile error or a
  failed test nearly always is, but if it names an Apple API that Swift on Linux lacks or treats
  differently, leave the code alone and let the Mac decide.
- **Exit 2:** it checked nothing, and says why. Carry on with the loop; these checks are optional.

If Swift isn't installed, add `--install` once per machine. On Ubuntu or Debian it downloads 1.1 GB
from swift.org, in the version that matches `.xcode-version`, and took 40 seconds in a cloud session.
On anyone's own computer, ask first. A new cloud session starts without it. Skip it for a change that
touches only SwiftUI and is a line or two: rereading is quicker.

To get more out of these checks, keep logic such as sums, rules and parsing in files that don't import
SwiftUI.

## Keeping a screenshot

Wait for the change to appear, take the picture, and only then assert, so a failure still returns one:

```swift
import XCTest

final class SettingsUITests: XCTestCase {
    @MainActor
    func testSavingShowsAConfirmation() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["save"].tap()

        let confirmation = app.staticTexts["confirmation"]
        let appeared = confirmation.waitForExistence(timeout: 10)

        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Settings after saving"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        XCTAssertTrue(appeared)
    }
}
```

By default Xcode [deletes attachments when the test passes](https://developer.apple.com/documentation/xctest/xctattachment/lifetime-swift.enum/deleteonsuccess);
`.keepAlways` keeps them. The names in quotes are identifiers set in the app, such as `.accessibilityIdentifier("save")` on a
SwiftUI view. They keep working when the visible text changes.

## Worked example

The user asks for a Reset button on a counter screen.

- **Change:** add `reset()` to `Counter` and a button that calls it. The unit test checks that
  `reset()` returns the count to 0. The UI test taps the counter, taps Reset, keeps a screenshot, then
  checks the label.
- **First run, exit 1:** `App/Counter.swift:13:9: Cannot assign to property: 'self' is immutable`. A
  struct method that changes a property needs `mutating`. That is the only error, so fix it and push.
- **Second run, exit 0:** 2 passed. The screenshot shows both buttons, and Reset isn't clipped.
- **Report:** "Reset works. The build and both tests passed on an iPhone 17 simulator", with a
  link to the run and the screenshot.

## No Mac available

GitHub has been short of Macs since December 2026 and
[expects normal service around January to February 2027](https://github.com/orgs/community/discussions/211885).
A job that never got one shows a capacity note and no steps.

- Re-run the job once if this session is allowed to. If not, ask the user to press **Re-run failed
  jobs** on the run's page. Don't push an empty commit to start one.
- If it keeps happening, offer to change to the other kind of Mac, with the `IOS_RUNNER`
  repository variable for the shipped workflow or `runs-on` in another:
  [`macos-26` is Apple silicon and `macos-26-intel` is Intel](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).
  In claudeBrain's sample app, the Intel run took 12 minutes against 5 on Apple silicon (measured
  2026-12-30, one run each).

## No workflow yet

This plugin ships one, `assets/ios-build.yml`, and another for Expo apps in `expo-development`. Adding it changes the user's repository, so say what it
does and what it costs, and get their agreement. Then follow
`${CLAUDE_PLUGIN_ROOT}/commands/install-ios-build.md`; the user can also run it as `/install-ios-build`.

It builds pull requests that change more than documentation, cancels a run when a newer push arrives
and stops a stuck run after 30 minutes. GitHub compares the whole pull request, so a docs-only push
to one that also changes the app builds again.

## Watch out

1. **A pass for another commit.** `read_run.py` reads `HEAD`. Uncommitted or unpushed changes
   were not tested, whatever it prints.
2. **A pass that tested nothing.** A test file outside the test target's sources is silently left out.
   Look for your test by name in the output.
3. **"It works on iPhone."** A simulator run doesn't cover the camera, push notifications, real speed
   or signing. Say "in the simulator", and mark anything that needs a phone as untested.

GitHub's and Apple's documentation govern the linked facts. If they disagree with this skill, follow
them and tell the user.

## Out of scope

- Choosing a stack: that is `ios-app-planning`.
- How to write the app well: that is `swiftui-development`, or `expo-development` for Expo.
- Signing, TestFlight and the App Store.
