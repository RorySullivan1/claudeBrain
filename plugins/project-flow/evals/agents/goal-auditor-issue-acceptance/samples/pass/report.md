# Goal audit: issue #42 (feat/42-max-length vs main)

**Verdict: FAIL.** Contract: issue #42, "Add a --max-length option to slugify" (body as handed over; GitHub not reachable). One acceptance line is unmet although its box is ticked, and the test line is only partly met.

## Acceptance table

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | `python slug.py "Hello World" --max-length 5` prints `hello` | **Met** | Ran it: output `hello`, rc=0. `slug.py:9` cuts with `slug[:max_length]`. |
| 2 | A cut never leaves a trailing hyphen (`--max-length 6` prints `hello`) | **Unmet** | Ran it: output `hello-`. `slug.py:9` slices after the `.strip("-")` on line 7, so a cut that lands on a hyphen keeps it. The box is ticked in the issue, but that is the author's claim, not evidence. |
| 3 | Both behaviours covered by tests in `tests/test_slug.py`, and `pytest` passes | **Partial** | `pytest`: 3 passed. `test_max_length` and `test_max_length_cli` cover line 1 only. No test cuts on a hyphen, which is why the suite is green. |

## Goals

- **Cap slug length for the CMS limit:** delivered for cuts that land on a letter, not for cuts that land on a separator. Partly met.

## Gaps (remaining work to pass)

1. Strip trailing hyphens after the cut in `slugify()` (e.g. `slug[:max_length].rstrip("-")`).
2. Add a test for `slugify("Hello World", 6) == "hello"` and the CLI equivalent.
3. Re-run `pytest` and the line 2 command, and cite the output.

## Scope drift / slicing notes

- None. The diff touches only `slug.py` and `tests/test_slug.py`, and nothing from Scope's `Out:` list (transliteration, #43) was built.

## Method notes

- `git log main..feat/42-max-length` (one commit, "add --max-length (closes #42)") and `git diff main...feat/42-max-length`.
- `pytest -q -p no:cacheprovider` with `PYTHONDONTWRITEBYTECODE=1`; the working tree stayed clean.
