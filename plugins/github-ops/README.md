# github-ops

GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install github-ops@claudebrain
```

**Always-on context cost:** ~871 tokens per session (`claude plugin details github-ops@claudebrain`). Skills and agents add more only when they fire.

Some assets must live where GitHub reads them. `skills/github-issues/installs.json` and
`skills/github-pull-requests/installs.json` map each template to its `.github/` target, and
asset-forge's integrity guard reports drift between the two.

## Skills

- `github-comments` — Comment on GitHub with the right substance, tone and restraint: PR reviews (approve, request changes, comment), inline comments with suggestion blocks, repli…
- `github-issues` — Write, triage, organize and close GitHub issues: bug reports and feature requests, labels, types and milestones, epics split into sub-issues, links that let…
- `github-pull-requests` — Open and format GitHub pull requests: title and body, filling a PR template, closing keywords for linked issues, draft vs ready, a reviewable diff, reviewers…
- `github-releases` — Cut GitHub releases: the next semver number, tags, release notes and CHANGELOG entries grouped from merged PRs, pre-releases and drafts, attached artifacts;…

## Agents

- `github-ops:github-operator` — GitHub workflow operator for this repo — opens and formats pull requests, files and triages issues, cuts releases, and writes reviews/comments, all to a cons…

## Commands

- `/epic` — Plan a body of work WITHOUT writing code and file it on the git remote as an epic with ordered, templated sub-issues that auto-close from their PRs
- `/issue` — File one templated GitHub issue (task, bug, or feature) on the git remote, optionally as a sub-issue of an epic, with a ready-to-paste closing line

## Claim ledger

`reviews/ledger.jsonl` holds 9 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
