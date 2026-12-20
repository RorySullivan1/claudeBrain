# github-ops

GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install github-ops@claudebrain
```

**Always-on context cost:** ~314 tokens per session (`claude plugin details github-ops@claudebrain`). Skills and agents add more only when they fire.

Some assets must live where GitHub reads them. `skills/github-issues/installs.json` and
`skills/github-pull-requests/installs.json` map each template to its `.github/` target, and
asset-forge's integrity guard reports drift between the two.

## Skills

- `github-comments` — GitHub PR reviews, inline suggestions, replies to reviewers, issue comments, resolving threads
- `github-issues` — Write, triage, link and close GitHub issues and epics with sub-issues and templates
- `github-pull-requests` — Open and format GitHub PRs: title, body from the template, closing keywords, draft or ready, reviewers
- `github-releases` — Cut GitHub releases: next semver, tags, release notes and CHANGELOG from merged PRs

## Agents

- `github-ops:github-operator` (model: `sonnet`) — Does GitHub collaboration work in its own context and returns a summary with links: opens PRs, files and triages issues, cuts releases, writes reviews and replies

## Commands

- `/epic` — Plan a body of work WITHOUT writing code and file it on the git remote as an epic with ordered, templated sub-issues that auto-close from their PRs
- `/issue` — File one templated GitHub issue (task, bug, or feature) on the git remote, optionally as a sub-issue of an epic, with a ready-to-paste closing line

## Evals

`evals/triggers.jsonl` holds 18 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `github-operator-release-prep` (github-operator). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 9 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
