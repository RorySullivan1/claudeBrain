# iOS sample app

A small SwiftUI tap counter, with named saved counts, that proves an iOS app can be built and
tested with no Mac at hand. The
[`ios-sample`](../../.github/workflows/ios-sample.yml) workflow builds it on a GitHub Mac runner
and runs its unit tests and UI tests in an iPhone simulator. It needs no Apple account.

That workflow is the one ios-dev ships, narrowed to this folder. To build your own app the same way,
enable ios-dev in its repository and run `/install-ios-build`.

| Path | What it is |
|---|---|
| `project.yml` | The project definition. Edit this, never an Xcode project file. |
| `.xcode-version` | The only place the Xcode version is pinned. |
| `App/` | The app: a counter, its screen, and saving and listing counts (SwiftData). |
| `UnitTests/`, `UITests/` | Tests for the rules, saving and the screens. UI tests also keep screenshots. |

To move to another Xcode, change `.xcode-version` to a version installed on the
[macOS 26 image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md).
A version from another image, such as Xcode 27, also needs a different `runs-on` in the workflow.

## Reading a run

ios-dev's `ios-cloud-build` skill covers the whole loop: change, push, wait, read, fix. Its script
prints a run's build errors, failed tests and screenshot paths:

```bash
python3 plugins/ios-dev/skills/ios-cloud-build/scripts/read_run.py   # the run for HEAD
```

The workflow uploads Xcode's results for it as the `ios-report` artifact, kept for 7 days.

## Why XcodeGen

Xcode's own project file is written by Xcode, which runs only on a Mac.
[XcodeGen](https://github.com/yonaskolb/XcodeGen) generates it from a short YAML file that can be
edited on Windows or Linux. The workflow downloads a pinned release and checks its SHA-256, and the
generated project is git-ignored, so nobody can edit it by hand.

[Tuist](https://docs.tuist.dev/) also generates projects, but from Swift manifests, and adds
features such as build caching that a small app doesn't need.
