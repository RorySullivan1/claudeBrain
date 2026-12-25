# Probes — github-releases

## `probe_release_notes.py`: draft-only release notes, run for real

```
python3 probe_release_notes.py      # needs bash, python3, PyYAML
```

It checks the triggers, permissions and `../assets/release.yml` from the files, then runs
the `run:` script of `../assets/release-notes.yml` against a local server that fakes the
tag lookup, the release list (drafts included, paged) and release creation. Each case
asserts the exit code and the **exact list of releases created**.

| Covers | Cases |
|---|---|
| Static: push of `v*` tags + manual run with a required tag, contents write only, release.yml categories with `*` last and breaking changes first | 4 |
| Drafts: a new tag, an `-rc` tag as pre-release, a manual run, a custom date pattern | 4 |
| Controls that must not draft: tag already published, already drafted, drafted on page two, a non-version tag, `v1`, off mode | 6 |
| Fails and drafts nothing: missing tag on a manual run, empty tag, unknown mode, bad pattern | 4 |
| Faults fail loudly: tag lookup 500, release list 500, create 422, transport failure | 4 |

**Checked against eight deliberate breaks, each turned at least one case red:** publishing
instead of drafting, an rc not marked pre-release, drafts not deduped, the list not paged,
the pattern ignored, a missing tag tolerated, no generated notes, a manual run reading the
branch name. First recorded run: 22/22 passed (2026-12-25). `actionlint` 1.7.7 is clean.

**Not covered:** GitHub itself. Never seen live: the generated notes' grouping by
`release.yml`, and which previous tag GitHub picks. The first tag push after install is the
confirming event.
