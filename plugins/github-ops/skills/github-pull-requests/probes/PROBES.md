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

## `probe_pr_labeler.py`: area and size labels, run for real

```
python3 probe_pr_labeler.py         # needs bash, python3, PyYAML
```

It pulls the `run:` script out of `../assets/pr-labeler.yml` and runs it against a local
server that fakes the PR's file list (paged), its labels and the repo's label create call.
Each case asserts the exit code and the **exact label set** the PR ends with.

| Covers | Cases |
|---|---|
| Triggers: `pull_request` opened, reopened, synchronize only | 1 |
| Areas: one plugin, two plugins, root files only, a file directly in a root, nested roots, a rename across plugins, custom roots and prefix | 7 |
| Sizes: 9/10 lines (XS/S), 50, 200, 800, custom limits | 6 |
| Updates: size swapped, stale area removed, unmanaged labels kept, no writes when nothing changes, labels already defined | 5 |
| Controls that must not label: fork, deleted fork, `off` mode | 3 |
| 230 files paged, not truncated at 100 | 1 |
| Misconfiguration fails before any write: mode, limits (count, order, non-numeric), prefix (empty, `size/`) | 6 |
| Faults fail loudly and label nothing: file list 500, label list 500, create 403, transport failure | 4 |

**Checked against eleven deliberate breaks, each turned at least one case red:** no fork
check, no pagination, renames ignored, a file directly in a root counted, size off by one,
stale labels kept, unmanaged labels removed, existing labels re-added, a duplicate-label 422
treated as fatal, a failed lookup ignored, limits unchecked. First recorded run: 33/33 passed
(2026-12-25). `actionlint` 1.7.7 is clean on the workflow.

**Not covered:** GitHub itself. Never seen live: the label calls from Actions with
`pull-requests: write`, and the `additions`/`deletions` fields on a `synchronize` payload.

## `probe_dependabot_automerge.py`: patch-only auto-merge, run for real

```
python3 probe_dependabot_automerge.py   # needs bash, python3, PyYAML
```

It checks the shape of `../assets/dependabot-automerge.yml` and `../assets/dependabot.yml`
from the files, then runs the workflow's own `run:` script against a local server that fakes
the repo lookup and the GraphQL endpoint. Each case asserts the exit code and the **exact
list of `enablePullRequestAutoMerge` calls**.

| Covers | Cases |
|---|---|
| Static: pull_request only, job gated on `dependabot[bot]`, every action SHA-pinned, write permissions exactly, dependabot.yml shape | 5 |
| Turns auto-merge on: patch, patch and minor in minor mode, rebase method, setting absent from the payload | 5 |
| Leaves the PR for a human: minor in patch mode, major (both modes), unknown type, off, auto-merge disallowed, nothing required (clean status) | 7 |
| Misconfiguration fails before any call: mode, method | 2 |
| Faults fail loudly: repo lookup 500, a GraphQL error other than clean status, GraphQL HTTP 502, transport failure | 4 |

**Checked against nine deliberate breaks, each turned at least one case red:** minor allowed
in patch mode, the auto-merge setting ignored, clean status fatal, every GraphQL error
tolerated, a GraphQL HTTP error read as success, the method not upper-cased, any actor
allowed, the action pinned to a tag, an unknown type treated as patch. First recorded run:
23/23 passed (2026-12-25). `actionlint` 1.7.7 is clean on the workflow.

**Not covered:** GitHub and Dependabot themselves. Never seen live: fetch-metadata's outputs
on a real Dependabot PR, the raised token permissions, and the 'clean status' answer (a
community report, not documented). The first Dependabot PR after install is the confirming
event.

## `probe_docs_links.py`: relative links and anchors, run for real

```
python3 probe_docs_links.py         # needs bash, git, python3, PyYAML
```

It checks the triggers, permissions and pinned checkout of `../assets/docs-links.yml`, then
for each case builds a throwaway repo with a base commit, a PR commit and the merge commit
that `pull_request` checks out (first parent = base). It runs the workflow's `run:` script
there and asserts the exit code and the **exact (file, line) pairs reported**.

| Covers | Cases |
|---|---|
| Static: pull_request + workflow_dispatch, contents read, checkout SHA-pinned with depth 2 and no persisted token | 3 |
| Passes: a good link, anchors in another file (punctuation slug, `-1` repeat, code span, HTML id), same-file anchor in any case, root-relative path, encoded space and folder link | 8 |
| Reported: missing file, missing anchor (two files), image + ref definition + HTML href, escaping the repo | 5 |
| Controls that must not report: inline code and fences, URLs/mailto/placeholders, `#L1` into a code file, old breakage in an unchanged file, ignore glob, off mode | 6 |
| A PR that deletes or renames a linked file is blamed in the unchanged doc | 2 |
| Manual run checks every file; warn reports without failing; unknown mode fails | 3 |

**Checked against twelve deliberate breaks, each turned at least one case red:** fences or
spans not skipped, no `-1` suffix, punctuation kept in slugs, anchors never checked, deletes
ignored, URLs checked as paths, repo escape allowed, ref definitions ignored, ignore globs
ignored, warn mode failing, root `/` read relative to the file. First recorded run: 27/27
passed (2026-12-25). `actionlint` 1.7.7 is clean.

**Also run over this repo** in manual mode: 346 Markdown files, 6 broken links, all in the
example navigation table of tech-docs' `technical-documentation-drafter` SKILL.md.

**Not covered:** setext (`===`) headings, Unicode slug edge cases, links in reStructuredText
or AsciiDoc, and a live run.

## `probe_secret_scan.py`: gitleaks over the right commits, offline and live

```
python3 probe_secret_scan.py          # offline (CI): bash, git, curl, sha256sum, PyYAML
python3 probe_secret_scan.py --live   # also downloads the pinned gitleaks and scans planted secrets
```

It checks the shape of `../assets/secret-scan.yml`, then runs its `run:` script on throwaway
repos. Offline, a stub `gitleaks` is packed into a release-shaped tarball served from a
`file://` URL, and each case asserts the exit code, the exact `--log-opts` range handed to
gitleaks, and that a bad download never runs. The planted token for `--live` is built at
run time, so no secret-shaped string sits in the probe.

| Covers | Cases |
|---|---|
| Static: pull_request + push only, pushes gated to the default branch, contents read, checkout SHA-pinned with full history and no persisted token, gitleaks version + SHA-256 in the file, `--redact` | 6 |
| Ranges: PR `HEAD^1..HEAD^2`, push `before..after`, new branch and force push fall back to the head commit | 4 |
| Exit codes: a finding fails, a gitleaks crash fails (not read as clean) | 2 |
| Supply chain: checksum mismatch and failed download never run the binary; an archive without it fails | 3 |
| Modes: off, unknown | 2 |
| `--live` only: token added then deleted in the PR fails and is never printed; clean PR passes; an old secret on the base isn't blamed on the PR | 3 |

**Checked against seven deliberate breaks, each turned at least one case red:** no checksum
check, the PR scanned as one diff instead of its commits, a crash or a finding read as
clean, no redaction, an unknown mode running, pushes scanned on any branch. First recorded
run: 20/20 with `--live` (2026-12-25). `actionlint` 1.7.7 is clean.

**Not covered:** a GitHub-hosted run, and gitleaks' own rule quality beyond one planted
GitHub token.

**Installed-copy drift** is not this probe's job. `../installs.json` declares the install
target, and the `asset_integrity` hook compares the two on every `git commit`/`push`.
