# iOS sample app

A one-screen SwiftUI app that proves an iOS app can be built and tested with no Mac at hand. The
[`ios-sample`](../../.github/workflows/ios-sample.yml) workflow builds it on a GitHub Mac runner
and runs one unit test and one UI test in an iPhone simulator. It needs no Apple account.

| Path | What it is |
|---|---|
| `project.yml` | The project definition. Edit this, never an Xcode project file. |
| `.xcode-version` | The only place the Xcode version is pinned. |
| `App/` | The app: a counter and the screen that shows it. |
| `UnitTests/`, `UITests/` | One test each. |

To move to another Xcode, change `.xcode-version` to a version installed on the
[macOS 26 image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md).
A version from another image, such as Xcode 27, also needs a different `runs-on` in the workflow.

## Why XcodeGen

Xcode's own project file is written by Xcode, which runs only on a Mac.
[XcodeGen](https://github.com/yonaskolb/XcodeGen) generates it from a short YAML file that can be
edited on Windows or Linux. The workflow downloads a pinned release and checks its SHA-256, and the
generated project is git-ignored, so nobody can edit it by hand.

[Tuist](https://docs.tuist.dev/) also generates projects, but from Swift manifests, and adds
features such as build caching that a small app doesn't need.
