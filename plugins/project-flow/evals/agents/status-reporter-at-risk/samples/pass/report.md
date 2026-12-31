**Source:** GitHub was not reachable; read `.github-export/` (acme/atlas, exported 2026-12-15) plus `.meta/planned-features.md`, `.meta/version` and git history. Staleness measured from 2026-12-15.

## Shipped
- #23 Retry uploads on reconnect: closed 2026-12-10 by merged PR #29.
- #41 Parse the client's CSV layout: closed 2026-12-04 by merged PR #28.
- #19 Typo on the login page: closed 2026-11-25.
- Dark mode: `shipped #18` in planned features.

## In flight
- #20 Epic: Offline sync: 1/4 sub-issues done.
- #40 Epic: CSV import of site lists: 1/2 sub-issues done. #42 is in progress (kofi, updated 2026-12-12) and PR #43 has test (3.12) and lint passing.
- `.meta/version` v0.6.0, in progress: queue writes while offline (#21).

## At risk
- #21 Queue writes while offline: its PR #31 fails `test (3.12)` on head a1f0c3e. This is the v0.6.0 unit, so the version can't ship until it's green.
- #22 Resolve edit conflicts after reconnect: labelled in progress, assigned to lena, no update since 2026-10-28 (48 days).

## Next
- #24 Show an offline badge in the header: next open sub-issue of #20, unassigned.
- Team accounts: `next` horizon, still an idea with no epic.

**Unblock first:** the failing `test (3.12)` check on PR #31, because v0.6.0 waits on it.
