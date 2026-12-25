---
description: >-
  Install one or all of github-ops' GitHub Actions workflows into this repo, on a branch,
  ready for a PR.
argument-hint: "[<workflow name>|all] [--pr]"
disable-model-invocation: true
---

You are installing github-ops workflows into **the repository you are working in**. A
workflow file is code that GitHub runs with a token, so copy the shipped file byte for byte.
Never retype or edit it.

The request: $ARGUMENTS

## 1. Pick the workflows

| Name | Source | What it does |
|---|---|---|
| `delete-merged-branch` | `${CLAUDE_PLUGIN_ROOT}/skills/github-pull-requests/assets/delete-merged-branch.yml` | Deletes a merged PR's head branch, keeping protected, ruleset-guarded, fork, moved and stacked-PR branches |
| `linked-issues-on-merge` | `${CLAUDE_PLUGIN_ROOT}/skills/github-issues/assets/linked-issues-on-merge.yml` | Closes the issues a merged PR names when it targets a non-default branch |
| `epic-autoclose` | `${CLAUDE_PLUGIN_ROOT}/skills/github-issues/assets/epic-autoclose.yml` | Closes an epic when its last sub-issue closes, reopens it when one reopens |
| `pr-conventions` | `${CLAUDE_PLUGIN_ROOT}/skills/github-pull-requests/assets/pr-conventions.yml` | Fails a PR whose title isn't `type(scope): subject` or whose body names no issue |
| `pr-labeler` | `${CLAUDE_PLUGIN_ROOT}/skills/github-pull-requests/assets/pr-labeler.yml` | Labels a PR `area:<folder>` for each plugin or package it touches, and `size/XS` to `size/XL` by changed lines |
| `stale-sweeper` | `${CLAUDE_PLUGIN_ROOT}/skills/github-issues/assets/stale-sweeper.yml` | Daily: labels and warns on issues and PRs idle 60 days, closes them as not planned 14 days later; never touches epics or sub-issues |

Each installs as `.github/workflows/<name>.yml`. `all` means every row. With no name, show this
table and ask which, then stop until the user answers. An unknown name: show the table and stop.

## 2. Check the repo
- `git rev-parse --show-toplevel` and `git remote get-url origin` give the root and
  owner/repo. If it isn't a git repo with a GitHub remote, stop and say so.
- `gh api repos/{o}/{r} --jq '{default_branch, delete_branch_on_merge}'` gives the default
  branch and the native branch-delete setting. If GitHub can't be reached, carry on with
  `git symbolic-ref refs/remotes/origin/HEAD` for the default branch and say what you skipped.
- For `delete-merged-branch`: if `delete_branch_on_merge` is already `true`, GitHub already
  deletes merged branches. Say so and ask whether to install the workflow anyway for its
  guards. If it's `false`, say that turning it on (Settings > General > "Automatically delete
  head branches", admin only) is the no-install alternative, and continue.
- Uncommitted changes in the working tree: stop and ask, so the install commit holds only
  the workflow files.

## 3. Copy
For each workflow, compare the source with the target:
- **Missing:** `mkdir -p .github/workflows && cp <source> .github/workflows/<name>.yml`.
- **Identical** (`cmp -s`): already installed; skip it and say so.
- **Different:** show `diff -u target source` and ask before overwriting. The target may be
  an older copy or a local edit; don't guess which.

If nothing changed, stop here and say so.

## 4. Commit on a branch
- Branch from the up-to-date default branch: `git fetch origin <default>` and
  `git switch -c ci/install-<name> origin/<default>` (`ci/install-github-ops-workflows` for
  more than one). If you're already on a feature branch the user is working on, ask which.
- Commit only `.github/workflows/<name>.yml`, with the subject
  `ci: install <name> workflow` (match the repo's commit style from `git log --oneline -20`)
  and a one-line body saying what it does. Follow the `github-pull-requests` skill for the
  message and trailers.

## 5. Push and open the PR only when asked
With `--pr`, push (`git push -u origin <branch>`) and open a PR into the default branch per
the `github-pull-requests` skill (template, body from the file header's guard list, a
**Not verified** line saying the first merge after this one is the first live run). Without
`--pr`, stop after the commit and ask whether to push and open the PR. Never push to the
default branch directly.

## 6. Report
Say what was installed, skipped or left for the user, with the branch or PR link, and the
setup each file's header asks for:
- `delete-merged-branch`: optional `DELETE_MERGED_BRANCH=off` repository variable to pause it,
  `keep-branch` label to spare one PR's branch.
- `linked-issues-on-merge`: `LINKED_ISSUES_MODE` variable; delete mode needs an admin
  `LINKED_ISSUES_TOKEN` secret.
- `epic-autoclose`: issue events only run the default branch's copy, so it does nothing
  until this PR merges.
- `pr-conventions`: optional `PR_CONVENTIONS=warn` to report without failing,
  `PR_TITLE_STYLE=plain` for a repo without Conventional Commits, and `PR_TITLE_TYPES`,
  `PR_TITLE_MAX`, `PR_BODY_ISSUE`, `PR_BODY_PATTERN` to fit the repo's rules. Add its `title-and-body` check to the branch's required checks to make it blocking.
- `pr-labeler`: set `PR_LABEL_ROOTS` to the repo's area folders (default `plugins packages apps
  services libs`), and optionally `PR_LABEL_PREFIX` and
  `PR_SIZE_LIMITS`. PRs from forks are skipped with a warning: their token is read-only.
- `stale-sweeper`: optional `STALE_DAYS`, `STALE_CLOSE_DAYS`, `STALE_LABEL`,
  `STALE_EXEMPT_LABELS`, `STALE_MAX`, and `STALE_SWEEPER=off` to pause it. Suggest a manual
  run with `dry_run` (Actions > stale-sweeper > Run workflow) once it's merged, to see what
  the first scheduled run would touch. It runs only from the default branch.

They all start working only once the file is on the branch the PRs target, so the PR must
merge first.
