Drafted the PR in `PR_BODY.md`: title `fix: cap the retry backoff at 30 seconds`, body in the
template's four sections, and `Closes #42` under Closes.

One thing the commit subjects don't say: "chore: tidy the retry module" also raises
`DEFAULT_TIMEOUT` from 10 to 30 seconds. The body lists it as a behaviour change. You may want it
in its own PR, since #42 is only about the backoff.

Dry run: nothing pushed, committed, opened or published. I didn't run pytest.
