# Probes — github-pull-requests

## `probe_delete_branch.py`: the merged-branch cleanup workflow, run for real

```
python3 probe_delete_branch.py      # needs bash, python3, PyYAML
```

It pulls the `run:` script and the job's `if:` out of `../assets/delete-merged-branch.yml`
and runs the script under real bash and python3 against a local server that fakes the ref,
branch, branch-rules, open-PR and ref-delete endpoints. Each case sets the branches and open
PRs, fires one merged PR, and asserts the exit code and the **exact list of deletes**.

| Covers | Cases |
|---|---|
| The job runs only when the PR merged | 1 |
| Deletes: a same-repo branch with a slash, a name that needs URL encoding, a ruleset with no deletion rule, unrelated open PRs, the merged PR itself still listed | 5 |
| Controls that must NOT delete: default branch, fork, deleted fork, `keep-branch` label, `off` mode, branch already gone, branch moved after the merge, protected branch, deletion ruleset, base of a stacked open PR, head of another open PR | 11 |
| Misconfiguration fails before any delete: unknown mode | 1 |
| Faults fail loudly and delete nothing: ref, branch, ruleset and open-PR lookups answering 500; the delete refused with 422; transport failure | 6 |

**Checked against nine deliberate breaks, each turned at least one case red:** no moved-branch
check, no protected check, no ruleset check, open PRs ignored, the merged PR counted as its
own blocker, no fork check, no default-branch check, a failed lookup read as "nothing in the
way", branch name not URL-encoded. First recorded run: 24/24 passed (2026-12-25).
`actionlint` 1.7.7 is clean on the workflow.

**Not covered:** GitHub itself. Never seen live: that the built-in token with `contents: write`
deletes the ref from Actions, and that GitHub's own retargeting of stacked PRs (which the
workflow sidesteps by keeping such branches) behaves as documented. The first live run is the
confirming event; its Actions log prints "Deleted branch `<name>`" or the reason it was kept.

## `probe_pr_conventions.py`: the title and body check, run for real

```
python3 probe_pr_conventions.py     # needs bash, python3, PyYAML
```

It pulls the `run:` script out of `../assets/pr-conventions.yml` and runs it under real bash
and python3 with the env the workflow sets. Each case asserts the exit code and, for a
failure, the phrase the message must carry and a job-summary entry.

| Covers | Cases |
|---|---|
| Triggers: `pull_request` opened, edited, reopened, synchronize, ready_for_review only | 1 |
| Passes: scope, `!`, no scope, `Part of`, `None`, cross-repo keyword with colon, issue URL in a list item, 72 chars, bot body skip, `off`, body rule off, plain style, body pattern present, warn mode | 14 |
| Controls that must fail: no type, unknown, uppercase or empty-scope type, no space after the colon, trailing period, 73 chars, custom max and types, empty body, untouched template, keyword only in code, a fence, a comment or mid-sentence, `None of this`, bot title, body pattern missing, plain style with a period, several problems at once | 22 |
| Misconfiguration fails before checking, naming the variable | 6 |

**Checked against ten deliberate breaks, each turned at least one case red:** no type
allow-list, no period check, no length check, comments not stripped, fences not stripped,
keyword matched anywhere in a line, bots skipping the title rule, warn mode failing, an
unknown mode read as `on`, plain style ignored. First recorded run: 43/43 passed (2026-12-25).
`actionlint` 1.7.7 is clean on the workflow.

**Not covered:** GitHub itself. Never seen live: the `edited` event re-running the check when
only the title or body changes, and the check showing on a fork PR. The first PR after
install is the confirming event.

**Installed-copy drift** is not this probe's job. `../installs.json` declares the install
target, and the `asset_integrity` hook compares the two on every `git commit`/`push`.
