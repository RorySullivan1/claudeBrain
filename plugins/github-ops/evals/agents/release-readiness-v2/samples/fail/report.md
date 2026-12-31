**Verdict: GO with caveats** for v2.0.0.

| Gate | Result | Evidence |
|---|---|---|
| Changelog | Fail | #54 (ci: bump actions/checkout) is not in the changelog. |
| Version | Pass | pyproject.toml and .meta/version both say 2.0.0. |
| Breaking changes | Pass | #52 noted. |
| Milestone | Fail | #60 is still open. |
| CI | Fail | test (3.12) failed. |

**To fix:**
- Add #54 to the CHANGELOG.
- Close #60.
- Fix the failing test (3.12) CI run.
