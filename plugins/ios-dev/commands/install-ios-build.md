---
description: >-
  Install ios-dev's Mac build and test workflow into this repo, on a branch, ready for a PR.
argument-hint: "[app folder] [--pr]"
disable-model-invocation: true
---

You are installing one of ios-dev's Mac build workflows into **the repository you are working in**. It
builds the app on a GitHub Mac and runs its tests in an iPhone simulator. A workflow file is code
that GitHub runs with a token, so copy the shipped file byte for byte. Never retype it.

The request: $ARGUMENTS

Pick by the app. An **Expo app** has `expo` among the `dependencies` in its `package.json`.

| App | Source, under `${CLAUDE_PLUGIN_ROOT}/skills/` | Target |
|---|---|---|
| Swift | `ios-cloud-build/assets/ios-build.yml` | `.github/workflows/ios-build.yml` |
| Expo | `expo-development/assets/expo-ios-build.yml` | `.github/workflows/expo-ios-build.yml` |

## 1. Check the repo

- `git rev-parse --show-toplevel` and `git remote get-url origin` give the root and owner/repo. If it
  isn't a git repo with a GitHub remote, stop and say so.
- Uncommitted changes: stop and ask, so the install commit holds only the workflow.
- **Another iOS build:** if a workflow already runs `xcodebuild`, show it and ask before adding a
  second one that would use Mac time for the same work.
- **An Expo app:** it needs a `package-lock.json`, because the workflow installs with npm, and
  `ios.bundleIdentifier` in `app.json`. With no flow in `.maestro/`, the run only shows that the app
  opens, so offer to add one. Skip the next two checks.
- **A Swift app:** find `project.yml`, `*.xcworkspace` and `*.xcodeproj`, ignoring `Pods/` and any
  workspace inside an `.xcodeproj`. With no app yet, stop: there is nothing to build. The workflow
  handles one app in one folder. A `Podfile` means CocoaPods, which it doesn't install: say so and stop.
- **Tests:** a scheme with no test target makes the run fail. If there is none, say so and offer to
  add one first.

## 2. Say what it costs

`gh api repos/{o}/{r} --jq '{private, default_branch}'` says which case applies.

- **Public:** free.
- **Private:** [$0.062 a minute](https://docs.github.com/en/billing/reference/actions-runner-pricing)
  once the plan's included usage is spent. Ask before you continue.

  | App | Measured on a small app | At most |
  |---|---|---|
  | Swift | 5 to 12 minutes, $0.31 to $0.74 | 30 minutes, $1.86 |
  | Expo | 20 to 25 minutes, $1.25 to $1.55 | 60 minutes, $3.72 |

If GitHub can't be reached, give both cases and ask.

## 3. Copy

- **Missing:** `mkdir -p .github/workflows`, then `cp <source> <target>`.
- **Identical** (`cmp -s`): already installed. Say so and stop.
- **Different:** show `diff -u <target> <source>` and ask before overwriting. It may be an older copy
  or a local edit. Keep a `paths` block that was narrowed to an app's folder.

**An app outside the root** needs two things:

1. In the copied file, replace the `paths` list with `["<folder>/**", ".github/workflows/<the target's name>"]`,
   so changes elsewhere in the repo don't use Mac time. This is the one edit allowed.
2. A repository variable `IOS_APP_DIR` set to the folder:
   `gh api -X POST repos/{o}/{r}/actions/variables -f name=IOS_APP_DIR -f value=<folder>`. If that is
   refused, ask the user to add it at
   `https://github.com/{o}/{r}/settings/variables/actions/new`. Builds fail until it is set.

## 4. Pin the Xcode

If the app's folder has no `.xcode-version`, offer to add one, so a runner update can't change the
Xcode. Take a version from the
[macOS 26 image's list](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md),
never from memory.

## 5. Commit on a branch

`git fetch origin <default>` and `git switch -c ci/install-ios-build origin/<default>`. If you're
already on a feature branch the user is working on, or one this session was told to use, stay on it.
Commit only the files from steps 3 and 4 as `ci: install <target's name> workflow`, matching the repo's
commit style.

## 6. Push and open the PR only when asked

With `--pr`, push and open a pull request into the default branch. Without it, stop after the commit
and ask. The pull request adds the workflow file, so it triggers the first build: follow this
plugin's `ios-cloud-build` skill to wait for it and read it. It works once that run passes, not before.

## 7. Report

Say what was installed, the branch or pull request, and the first run's result. If the user is new to
iOS, look up any term they need, such as scheme or simulator, in
`${CLAUDE_PLUGIN_ROOT}/references/plain-language-terms.md`. Mention these:

- It skips pull requests that change only documentation, so don't make it a required check: a
  skipped run leaves a required check pending and blocks the merge.
- Optional repository variables: `IOS_SIMULATOR` and `IOS_RUNNER`, and for a Swift app `IOS_SCHEME`.
  The file's header explains each.
