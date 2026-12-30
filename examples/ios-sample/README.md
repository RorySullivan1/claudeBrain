# iOS sample app

A one-screen SwiftUI app that proves an iOS app can be built and tested with no Mac at hand. The
[`ios-sample`](../../.github/workflows/ios-sample.yml) workflow builds it on a GitHub Mac runner
and runs one unit test and one UI test in an iPhone simulator. It needs no Apple account.

| Path | What it is |
|---|---|
| `project.yml` | The project definition. Edit this, never an Xcode project file. |
| `.xcode-version` | The only place the Xcode version is pinned. |
| `App/` | The app: a counter and the screen that shows it. |
| `UnitTests/`, `UITests/` | One test each. The UI test also keeps a screenshot. |
| `scripts/` | `read_run.py` reads a run's results; its probe checks it against saved ones. |

To move to another Xcode, change `.xcode-version` to a version installed on the
[macOS 26 image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md).
A version from another image, such as Xcode 27, also needs a different `runs-on` in the workflow.

## Reading a run

```bash
python3 examples/ios-sample/scripts/read_run.py                  # the run for HEAD
python3 examples/ios-sample/scripts/read_run.py --commit 1a2b3c4 # or for another commit
```

It prints each build error with its file and line, each failed test with its message, and the path
of each screenshot, which it has downloaded. It exits 0 if the run passed, 1 if it failed, 2 if it
couldn't be read and 3 if there is no finished run yet.

The workflow uploads Xcode's results as the `ios-report` artifact, kept for 7 days. A Claude cloud
session can download it with `gh api`, with no change to its network settings. If a run left no
report, the script reads the job log. If the job never got a Mac, it prints GitHub's reason.

## Why XcodeGen

Xcode's own project file is written by Xcode, which runs only on a Mac.
[XcodeGen](https://github.com/yonaskolb/XcodeGen) generates it from a short YAML file that can be
edited on Windows or Linux. The workflow downloads a pinned release and checks its SHA-256, and the
generated project is git-ignored, so nobody can edit it by hand.

[Tuist](https://docs.tuist.dev/) also generates projects, but from Swift manifests, and adds
features such as build caching that a small app doesn't need.
