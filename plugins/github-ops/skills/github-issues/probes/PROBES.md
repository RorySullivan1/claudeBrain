# Probes — github-issues

## `probe_epic_autoclose.py`: the auto-close workflow, run for real

```
python3 probe_epic_autoclose.py      # needs bash, curl, jq, PyYAML
```

The probe pulls the `run:` script out of `../assets/epic-autoclose.yml`, so it tests what
ships rather than a copy. It runs that script under real bash, curl, and jq against a local
HTTP server that fakes GitHub's sub-issue endpoints (`/parent`, `/sub_issues`, issue
`PATCH`, `/comments`). Each case sets an issue table, fires one `closed` or `reopened`
event, and asserts the exit code and the **exact list of writes**.

| Covers | Cases |
|---|---|
| Close the parent on its last child: completed, mixed, all not-planned | 3 |
| Cascade through nested epics in one run, and stop at an open uncle | 2 |
| Reopen cascades upward | 1 |
| Controls that must NOT write: open sibling, open parent on reopen, no parent, parent closed by hand | 4 |
| Cross-repo parent is left alone. Repo names compare case-insensitively | 2 |
| Faults fail loudly: a 500 on the parent lookup or the sub-issue list exits non-zero with `::error::` and closes nothing | 2 |
| Racing runs: when two sibling closes both pass the "parent open" check, the later comment deletes itself. Control: an old auto-close comment from an earlier cycle is kept | 2 |
| Transport failure (nothing listening): curl writes `000`, and the run fails with `::error::` instead of dying silently under `set -e` | 1 |

**The probe was checked against five deliberate breaks, and every one turned at least one
case red:** errors read as "no parent", no cascade, open siblings ignored, the close
reason always "completed", and a case-sensitive repo compare. First recorded run:
14/14 passed (2026-09-22).

**Not covered:** GitHub itself. The fake serves the documented shapes: the `/parent`
endpoint, `sub_issues` capped at 100 per parent, and `repository_url` on issue objects.
Whether live GitHub fires `issues.closed` for a sub-issue closed by a merged PR's keyword
is not in doubt. What has never been seen is a live run, so the first real epic that closes
is the confirming event. Check the Actions log for the "Closed #N as …" line.

**17/17 since 2026-10-07**, when the race, old-comment control and transport cases were ported from
xlVizer (RorySullivan1/claudebrain#70). The race and transport cases were seen failing against the
previous workflow first.

## `probe_linked_issues.py`: the merged-PR issue workflow, run for real

```
python3 probe_linked_issues.py      # needs bash, python3, PyYAML
```

It pulls the `run:` script and the job's `if:` out of `../assets/linked-issues-on-merge.yml`
and runs the script under real bash and python3 against a local server that fakes the issue,
`/parent`, `/comments` and GraphQL endpoints. Each case sets an issue table, the PR's base
branch, mode and body, and asserts the exit code and the **exact list of writes, with the
token each write used**.

| Covers | Cases |
|---|---|
| The job runs only when the PR merged | 1 |
| Close mode: keyword issues close with a comment on a non-default base; one keyword per reference; `owner/repo#N` and issue URLs, case-insensitive; another repo skipped | 3 |
| Controls that must NOT write: default base (GitHub closes it), keywords in comments/fences/inline code, words that only contain a keyword, epics, PRs, already closed, missing issue, no keyword, `off` mode | 6 |
| Misconfiguration fails before any write: unknown mode, delete mode without the admin secret | 2 |
| Delete mode: only labelled issues go, with the admin token, listed on the PR; on the default base unlabelled ones are left to GitHub; a labelled sub-issue is closed instead; a labelled epic is untouched | 4 |
| Faults fail loudly and the rest still runs: issue lookup 500, parent lookup 500 (no delete), GraphQL 200 with `errors`, transport failure | 4 |
| A PR from a fork (read-only token): warning, no write | 1 |

**Checked against seven deliberate breaks, each turned at least one case red:** HTML comments
not stripped, delete ignoring the label, no default-branch skip, sub-issues deleted, delete with
the built-in token, GraphQL errors read as success, no word boundary before the keyword.
First recorded run: 21/21 passed (2026-12-23). `actionlint` is clean on the workflow.

**Not covered:** GitHub itself. Never seen live: that `deleteIssue` succeeds with an admin
token from Actions, and that a merge into a release branch runs that branch's copy of the
workflow. Manually linked issues (the PR's Development sidebar) are not read, only keywords in
the body. The first live run is the confirming event; its
Actions log prints one "Closed #N." or "Deleted #N." line per issue.

## `probe_stale_sweeper.py`: warn, close and exemptions, run for real

```
python3 probe_stale_sweeper.py      # needs bash, python3, PyYAML
```

It pulls the `run:` script out of `../assets/stale-sweeper.yml` and runs it against a local
server that fakes the open-issue list (label filter, oldest-updated first, paged), comment
lists, and the label, comment and close writes. The clock is pinned with `NOW`. Each case
asserts the exit code and the **exact list of writes**.

| Covers | Cases |
|---|---|
| Triggers: schedule and workflow_dispatch (dry run by default), one run at a time | 1 |
| Warn: an idle issue, an idle PR; the label created once for several | 3 |
| Close as not planned after the window; wait inside it | 2 |
| Unstale: a comment after the warning, an edit, a hand-added label, a human pasting the marker, an item that became exempt | 5 |
| Controls that must not write: 59 days idle, epic by title, epic by label, sub-issues, sub-issue, assigned, milestoned, draft PR, locked, exempt label, custom exempt label, off mode | 12 |
| Settings: custom label and windows, dry run, STALE_MAX cap | 3 |
| 150 items over two pages: idle ones warned, the listing stops at the first fresh one | 1 |
| Misconfiguration fails before any write | 4 |
| Faults fail loudly: list and comment reads before any write, a 403 label write with no comment after it, a failed close, transport failure | 5 |

**Checked against thirteen deliberate breaks, each turned at least one case red:** epic
title, sub-issues, parents, assignees, drafts or exempt labels ignored; activity after the
warning ignored; anyone's marker counted as the warning; closing early; dry run writing; no
cap; close reason `completed`; listing not paged. First recorded run: 36/36 passed
(2026-12-25). `actionlint` 1.7.7 is clean on the workflow.

**Not covered:** GitHub itself. Never seen live: a scheduled run, the `labels=` filter and
`sort=updated` ordering on the real list endpoint, and whether `state_reason` sticks on a PR
closed through the issues endpoint. Run it by hand with `dry_run` first.

## `probe_issue_triage.py`: queue label and first-time welcome, run for real

```
python3 probe_issue_triage.py       # needs bash, python3, PyYAML
```

It pulls the `run:` script out of `../assets/issue-triage.yml` and runs it against a local
server that fakes the author-history list, label create, label add and comment endpoints.
Each case fires one `issues: opened` event and asserts the exit code and the **exact list of
writes**.

| Covers | Cases |
|---|---|
| Static: `issues: opened` only, `issues: write` only | 1 |
| Writes: first-time author (by history, and by association), returning author, template-labelled issue, owner, collaborator, label already defined, label-only mode, custom label | 9 |
| Controls that must not write: returning author with labels, bot by type, bot by `[bot]` suffix, off mode | 4 |
| Welcome text: marker + @mention, custom text with `{author}` | 2 |
| Misconfiguration fails before any write | 2 |
| Faults fail loudly and stop before the next write: history 500, create 403, label 500, comment 500, transport failure | 5 |

**Checked against eight deliberate breaks, each turned at least one case red:** members
welcomed, returning authors welcomed, labelled issues relabelled, bots not skipped,
label-only commenting, a duplicate-label 422 treated as fatal, a failed history lookup
ignored, no marker. First recorded run: 23/23 passed (2026-12-25). `actionlint` 1.7.7 is clean.

**Not covered:** a live `issues` event, which only fires from the default branch's copy.

**Installed-copy drift** is not either workflow probe's job. `../installs.json` declares the install
target, and the `asset_integrity` hook compares the two on every `git commit`/`push`.

## `../scripts/issue_body.py`: template render and gate

```
python3 probe_issue_body.py      # stdlib only
```

38 cases. Every kind renders, passes the pre-filing check, **fails** the post-filing check
until `fill-self` numbers its closing line (a control), then passes. Optional slots drop the
right thing: "Part of" drops as a line, and Risks drops as a section while Closing is kept.
`lint-templates` confirms each template is a valid GitHub markdown issue template (`name:`
over 3 characters, `about:`, slots, no `{{`).

Negatives, each injected and caught: a missing field, a misspelled field, an unknown
template, a leftover slot, an empty section, frontmatter left in a body, and a broken
template (both kinds of lint failure). The closing check reads only the fenced line under
**Done when**, because the footnote's example keywords (`Closes #1, closes #2`) would
otherwise satisfy it vacuously. That failure mode was found by testing the check.

**The probe was checked against four deliberate breaks**, and every one turned cases red:
leftover slots ignored, an optional slot dropping its line instead of its section, the
closing check reading the whole section, and frontmatter not stripped. First recorded run:
38/38 passed (2026-09-23).

**2026-10-07: 47 cases** (RorySullivan1/claudebrain#70). Added, and each seen failing first against the old
script:
- fenced and inline code holding `${{ }}` or `<!-- word: -->` is user evidence, not template residue;
- an optional slot that shares its section with text drops only its line and never eats the
  sections after it.

Added controls: a bare `{{x}}` in prose is still caught. The probe now also byte-compares every
installed copy in `../installs.json` against its source, checking both beside `.claude/` and at
the git root, for projects that don't run the `asset_integrity` hook. Its first run here found the
three stale `ISSUE_TEMPLATE` copies.
