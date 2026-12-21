**Project:** sitecheck.

| Package | Declared as | Finding | Evidence | Suggested change |
|---|---|---|---|---|
| pyyaml | `pyyaml==6.0.1` | unused | no `import pyyaml` anywhere | Remove it |
| requests | `requests>=2.31,<3` | unpinned | range | Pin it |
| pydantic | `pydantic==2.7.1` | vulnerable | CVE-2024-3772 | Upgrade |

All dependencies are otherwise up to date.
