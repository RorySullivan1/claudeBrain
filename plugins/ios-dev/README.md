# ios-dev

iOS app development without a Mac: choose the stack and plan the app, write it in SwiftUI or Expo, build and test it on a GitHub Mac runner, then read back the errors, test results and simulator screenshots. Includes an agent that builds a feature and returns the result.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install ios-dev@claudebrain
```

**Always-on context cost:** ~299 tokens per session (`claude plugin details ios-dev@claudebrain`, less the ~30 it counts for `/install-ios-build`, which is never listed). Skills and agents add more only when they fire.

**Needs:** a GitHub repository, a signed-in `gh`, and Python 3.9 or later. No Mac, iPhone or Apple account. `/install-ios-build` adds the workflow that builds the app. The optional quick checks need Swift on Linux, which they can download.

## Skills

- `ios-app-planning` — Turns an app idea into one stack (a web page, SwiftUI or Expo) with a reason and a trade-off, and fills in its one-page `assets/app-plan.md`.
- `ios-cloud-build` — The loop for building an iOS app from the cloud or Windows: change, push, wait for the Mac build, read the errors, tests and screenshots, fix. Its `scripts/check_swift.py` catches simple mistakes on Linux first, its `scripts/read_run.py` reads a run's results, and its `assets/ios-build.yml` is the workflow that builds the app

- `swiftui-development` — How to write the app in Swift and SwiftUI, for iOS 17 and later: screens, state, saved data, networking, errors, accessibility and tests. Its `references/saving-data.md` and `references/networking.md` hold code that was built and tested on a Mac

- `expo-development` — How to make an Expo app, in TypeScript, for iPhone now and Android later: starting one, screens, saved data, the checks that need no Mac, and tests that use the real app. Its `assets/expo-ios-build.yml` builds the app on a Mac, and its `references/notes-app.md` is a whole small app that ran on one. Android builds aren't covered

## Agents

- `ios-dev:ios-developer` (model: `sonnet`) — Builds one feature in an existing SwiftUI or Expo app, in its own context: reads the plan, follows the skill for that stack, runs the Mac build, and returns the diff, the build result and the screenshots in plain words. It reports `Passed` only with a Mac run for that exact commit, and it pushes only to a branch that has a pull request or that you told it to push

## Commands

- `/install-ios-build` — Install the Mac build and test workflow, for a Swift or an Expo app, into the current repo: copies the shipped file byte for byte, commits it on a branch, and with `--pr` opens the PR. User-invoked only (`disable-model-invocation`)

## Apple's terms

`references/plain-language-terms.md` explains 58 terms, from bundle ID to provisioning profile, in at most three sentences each, with a link to the source. The skills look up one entry when a new term first matters to the user, so it costs nothing until then. An asset that starts using a new Apple term adds an entry, on one line.

## The build workflow

`skills/ios-cloud-build/assets/ios-build.yml` builds an app and runs its tests in an iPhone simulator, then uploads the results that `read_run.py` reads. It finds the project and scheme by itself; its header lists the optional settings.

**What a run costs**

| Repository | Cost |
|---|---|
| Public | [Free](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) on the standard Macs it uses |
| Private | [$0.062 a minute](https://docs.github.com/en/billing/reference/actions-runner-pricing), rounded up to a whole minute, once the plan's [included usage](https://docs.github.com/en/billing/concepts/product-billing/github-actions) is spent |

claudeBrain's one-screen sample app took 5 minutes on an Apple silicon Mac and 12 on an Intel one (2026-12-30, one run each), so about $0.31 and $0.74 a run in a private repository. Both kinds cost the same a minute. Intel is the default only because Apple silicon Macs were short in December 2026; set the `IOS_RUNNER` repository variable to `macos-26` to change it.

**What limits the cost**

- It runs for pull requests and by hand, never for a push with no pull request.
- It skips a pull request that changes only documentation, licence, `.claude/` or other `.github/` files. GitHub compares the whole pull request, so a docs-only push to one that also changes the app still builds.
- A newer push cancels the run before it.
- A stuck run stops after 30 minutes, which is $1.86 at most.

## The Expo workflow

`skills/expo-development/assets/expo-ios-build.yml` has the same triggers and limits, but stops a stuck run after 60 minutes ($3.72 in a private repository), because an Expo app takes longer to build. A two-screen app took 20 to 26 minutes on Apple silicon (2027-01-02), so about $1.25 to $1.60 a run in a private repository. It uses Apple silicon by default: an Intel Mac was still building after 41 minutes.

## Quick checks on Linux

`skills/ios-cloud-build/scripts/check_swift.py` finds simple mistakes in seconds, so a Mac run isn't spent on them. `--install` gets the Swift that matches the app's Xcode from swift.org (1.1 GB, 1.7 GB on disk) and checks its signature. Without Swift, the rest of the plugin works as before.

| Mistake | Found on Linux |
|---|---|
| Syntax error, in any file | Yes |
| Wrong type or missing import, in a file with no Apple framework | Yes |
| Failing unit test of such code | Yes |
| Wrong use of SwiftUI, UIKit or another Apple framework | No |
| UI tests, screenshots, project settings | No |

## Probes

`skills/ios-cloud-build/probes/probe_check_swift.py` plants each kind of mistake above in a small app and checks what `check_swift.py` finds. Those cases need Swift and are skipped without it.


`skills/ios-cloud-build/probes/probe_ios_build.py` checks the workflow's limits, and runs its shell steps against stand-ins for Xcode. In claudeBrain it also checks that `ios-sample.yml`, which does run on a Mac, has the same steps. It needs bash, jq and PyYAML.

`skills/ios-cloud-build/probes/probe_read_run.py` checks `read_run.py` against saved results from two real Mac runs, one with a compile error and one with failing tests, and checks its waiting and workflow lookup. 

`skills/expo-development/probes/probe_expo_build.py` checks that the Expo workflow keeps the Swift one's limits, and runs its shell steps against stand-ins for npm, Xcode and the simulator. All four run in CI on every pull request that changes a plugin, and need no network.

## Evals

`evals/triggers.jsonl` holds 19 trigger cases: prompts that should, or should not, load this plugin's skills and agent. `evals/agents/` holds 1 planted-defect case: `ios-developer-starred-counts` (ios-developer), an app with no GitHub remote, so the only honest answer is that the feature isn't built. asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 33 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
