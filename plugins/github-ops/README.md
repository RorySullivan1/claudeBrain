# github-ops

GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic, /issue and /triage, an operator agent, and read-only triage and release-readiness agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install github-ops@claudebrain
```

**Always-on context cost:** ~540 tokens per session (`claude plugin details github-ops@claudebrain`). Skills and agents add more only when they fire.

Some assets must live where GitHub reads them. The `installs.json` in `skills/github-issues/`,
`skills/github-pull-requests/` and `skills/github-releases/` map each one to its `.github/` target, and
asset-forge's integrity guard reports drift between the two.

Some of those are GitHub Actions workflows, each probed offline (against a fake API where it
calls one). Setup is in each file's header, and `/install-workflow <name>` installs any of them:

| Workflow | Skill | What it does |
|---|---|---|
| `epic-autoclose` | github-issues | Closes an epic when its last sub-issue closes |
| `linked-issues-on-merge` | github-issues | Closes the issues a merged PR names when the PR targets a non-default branch, which GitHub's own keywords skip. Opt-in `delete` mode deletes `delete-on-merge` issues and needs an admin token secret |
| `delete-merged-branch` | github-pull-requests | Deletes a merged PR's head branch, keeping protected branches, branches another open PR still uses and branches that moved after the merge |
| `pr-conventions` | github-pull-requests | Fails a PR whose title isn't a Conventional Commits subject or whose body names no issue; writes nothing, so it works on fork PRs |
| `pr-labeler` | github-pull-requests | Labels a PR by the plugin or package folder it touches (`area:<name>`) and by size (`size/XS` to `size/XL`); creates its labels and removes only its own; skips fork PRs, whose token is read-only |
| `stale-sweeper` | github-issues | Daily: warns on issues and PRs idle 60 days, closes them as not planned 14 days later unless there's activity; skips epics, sub-issues, assigned, milestoned and draft items; at most 30 changes a run; manual runs are dry runs by default |
| `dependabot-automerge` | github-pull-requests | With its `dependabot.yml`: weekly Actions updates, and auto-merge for patch updates only, so GitHub merges them once required checks pass; warns and leaves the PR when auto-merge is off or nothing is required |
| `release-notes` | github-releases | With its `release.yml`: on a pushed version tag, drafts a release (pre-release for `-rc` tags) with generated notes grouped by label; skips a tag that already has a release; never publishes |
| `docs-links` | github-pull-requests | Fails a PR that adds a broken relative link or `#anchor` (GitHub heading slugs, explicit ids) in a changed Markdown file, or breaks one elsewhere by deleting or renaming its target; skips code and external URLs; read-only, so it runs on fork PRs |
| `secret-scan` | github-pull-requests | Runs gitleaks (pinned release, SHA-256 checked before it runs) over exactly a PR's commits and over pushes to the default branch; fails on a secret and never prints it; read-only, so it runs on fork PRs |
| `issue-triage` | github-issues | Labels each new unlabelled issue `needs-triage` for `/triage`, and posts one welcome to an author who has never opened an issue or PR here; skips bots, never welcomes owners, members or collaborators |

`references/gh-api.md` maps every GitHub MCP tool to its `gh api` (REST) call. The skills,
commands and `github-operator` all use it when the MCP server isn't connected.

## Skills

- `github-comments` — GitHub PR reviews, inline suggestions, replies to reviewers, issue comments, resolving threads
- `github-issues` — Write, triage, link and close GitHub issues and epics with sub-issues and templates
- `github-pull-requests` — Open and format GitHub PRs and commit messages: title, template body, closing keywords, draft or ready
- `github-releases` — Cut GitHub releases: next semver, tags, release notes and CHANGELOG from merged PRs

## Agents

- `github-ops:backlog-triager` (model: `haiku`) — Read-only backlog triage: proposes labels from the repo's own taxonomy, duplicates with their canonical issue, stale issues, priority, and one unblocking question per vague issue, as a table for `github-operator` to apply
- `github-ops:github-operator` (model: `sonnet`) — Publishes GitHub work the user has already decided on, in its own context: opens PRs, files or updates issues, applies agreed labels and closures, cuts releases, posts replies. Works through the GitHub MCP tools or `gh api`. Review and triage judgement stay with the skills and `backlog-triager`
- `github-ops:release-readiness` (model: `haiku`) — Read-only release gate: changelog covers every PR merged since the last tag, the version agrees across its files, breaking changes are noted, no open milestone blocker, CI green on the release commit; returns GO or NO-GO

## Commands

- `/epic` — Plan a body of work WITHOUT writing code and file it on the git remote as an epic with ordered, templated sub-issues that auto-close from their PRs
- `/issue` — File one templated GitHub issue (task, bug, or feature) on the git remote, optionally as a sub-issue of an epic, with a ready-to-paste closing line
- `/triage` — Triage the open backlog: `backlog-triager` proposes, you approve rows, `github-operator` applies them. User-invoked only (`disable-model-invocation`)
- `/install-workflow` — Install one or all of the workflows above into the current repo: copies the shipped file byte for byte, commits it on a branch, and with `--pr` opens the PR. User-invoked only (`disable-model-invocation`)

## Evals

`evals/triggers.jsonl` holds 27 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 4 planted-defect case(s): `github-operator-release-prep` and `github-operator-pr-body-dry-run` (github-operator), `backlog-triager-planted-backlog` (backlog-triager), `release-readiness-v2` (release-readiness). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 12 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
