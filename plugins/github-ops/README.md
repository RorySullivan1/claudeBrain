# github-ops

GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install github-ops@claudebrain
```

**Always-on context cost:** ~1,869 tokens per session (`claude plugin details github-ops@claudebrain`). Skills and agents add more only when they fire.

Some assets must live where GitHub reads them. `skills/github-issues/installs.json` and
`skills/github-pull-requests/installs.json` map each template to its `.github/` target, and
asset-forge's integrity guard reports drift between the two.

## Skills

- `github-comments` — Expert at commenting on GitHub well — PR reviews, inline code comments, issue comments, and replies — with the right substance, tone, and restraint
- `github-issues` — Expert at handling GitHub issues — writing, triaging, organizing, and closing them well
- `github-pull-requests` — Expert at opening and formatting GitHub pull requests well — turning a finished branch into a clean, reviewable PR
- `github-releases` — Expert at cutting GitHub releases — versioning, tagging, and writing release notes that tell users what changed and whether to upgrade

## Agents

- `github-ops:github-operator` — GitHub workflow operator for this repo — opens and formats pull requests, files and triages issues, cuts releases, and writes reviews/comments, all to a cons…

## Commands

- `/epic` — Plan a body of work WITHOUT writing code and file it on the git remote as an epic with ordered, templated sub-issues that auto-close from their PRs
- `/issue` — File one templated GitHub issue (task, bug, or feature) on the git remote, optionally as a sub-issue of an epic, with a ready-to-paste closing line

## Claim ledger

`reviews/ledger.jsonl` holds 9 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
