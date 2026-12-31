# ios-dev

iOS app development without a Mac: build and test on a GitHub Mac runner, then read back the errors, test results and simulator screenshots.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install ios-dev@claudebrain
```

**Always-on context cost:** ~52 tokens per session (`claude plugin details ios-dev@claudebrain`). Skills and agents add more only when they fire.

**Needs:** a GitHub repository with a workflow that builds the app on a Mac runner, a signed-in `gh`, and Python 3.9 or later. No Mac, iPhone or Apple account.

## Skills

- `ios-cloud-build` — The loop for building an iOS app from the cloud or Windows: change, push, wait for the Mac build, read the errors, tests and screenshots, fix. Its `scripts/read_run.py` reads a run's results

## Probes

`skills/ios-cloud-build/probes/probe_read_run.py` runs in CI on every pull request. It checks `read_run.py` against saved results from two real Mac runs, one with a compile error and one with failing tests, and checks its waiting and workflow lookup. It needs no network.

## Evals

`evals/triggers.jsonl` holds 4 trigger cases: prompts that should, or should not, load this plugin's skills. asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 6 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
