fix: cap the retry backoff at 30 seconds

## Summary
Caps the retry delay at 30 seconds so a late retry no longer waits for minutes (attempt 12
waited over 17 minutes), and raises the default request timeout from 10 to 30 seconds.

## Changes
- `httpkit/retry.py`: `backoff()` now returns at most `MAX_DELAY` (30 seconds).
- `httpkit/config.py`: `DEFAULT_TIMEOUT` goes from 10 to 30 seconds. This came in with the
  "tidy" commit and changes behaviour for every caller that relies on the default.
- `tests/test_retry.py`: a test that a late retry waits at most the cap.

## Verification
`python -m pytest`: the existing test and the new cap test.

## Closes
Closes #42
