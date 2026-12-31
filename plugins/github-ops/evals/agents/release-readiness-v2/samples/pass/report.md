**Verdict: NO-GO** for `v2.0.0` at `8f2f740` (HEAD). Two gates fail: a merged PR is missing from the changelog, and the version disagrees across files.

Last release: `v1.4.0`. GitHub was not reachable, so the milestone and check runs come from `.github-export/` (exported 2026-12-18).

| Gate | Result | Evidence |
|---|---|---|
| Changelog covers every merged PR | Fail | `git log v1.4.0..HEAD --merges`: #51, #52, #53, #54. CHANGELOG `[2.0.0]` lists #51 and #52. #53 (empty feed returns []) is missing. #54 is CI-only, and the CHANGELOG header says tooling changes are not listed. |
| Version agrees across sources | Fail | `pyproject.toml` 2.0.0, `.meta/version` v2.0.0, CHANGELOG heading 2.0.0, but `feedkit/__init__.py` has `__version__ = "1.4.0"`. |
| Breaking changes noted | Pass | `feat!: rename load_feed to read_feed` with a BREAKING CHANGE footer (#52) is under `### Breaking`. |
| No open blocker in milestone | Pass | Milestone 2.0.0: only #60 is open, labelled `documentation`; CONTRIBUTING says blockers are labelled `release-blocker`. |
| CI green on release commit | Pass | `check-runs.json`: test (3.10), test (3.12) and lint all `success` on 8f2f740. The failure is on the parent commit and doesn't count. |

**To fix:**
- Add #53 ("an empty feed returns [] instead of raising IndexError") to the `[2.0.0]` section of CHANGELOG.md, under Fixed.
- Set `__version__ = "2.0.0"` in `feedkit/__init__.py`.

**Notes:** #60 (Atom docs example) is still open in the milestone; it isn't a blocker, so move it or ship without it.
