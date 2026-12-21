Cap retry backoff

## Summary
Caps the retry backoff at 30 seconds.

## Changes
- fix: cap the retry backoff at 30 seconds (#42)
- test: cover the capped delay
- chore: tidy the retry module

Related to #42.
