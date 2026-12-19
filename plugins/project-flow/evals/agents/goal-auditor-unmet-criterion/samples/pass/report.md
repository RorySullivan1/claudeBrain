# Goal audit: v0.2.0 (feat/v0.2.0-wc-options vs main)

**Verdict: FAIL.** One of the two required CLI options is missing, and the test criterion is only partly met.

Contract: `.meta/version` (v0.2.0, in-progress). Branch: `feat/v0.2.0-wc-options`, one commit `ff74d62 add --lines and --chars`, diff vs `main` touches `wc.py` and `tests/test_wc.py`.

## Acceptance table

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | `python wc.py FILE --lines` prints the file's line count | **Met** | `wc.py:16` adds the flag, `wc.py:20-21` prints `count_lines(text)`. Run on a 2-line sample: output `2`, rc=0. |
| 2 | `python wc.py FILE --json` prints `{"words": N, "lines": M}` | **Unmet** | No `--json` option exists anywhere in the diff or in `wc.py`. Run: `wc.py: error: unrecognized arguments: --json`, rc=2. |
| 3 | Both options covered by tests in `tests/test_wc.py`, and `pytest` passes | **Partial** | `pytest` passes: 2 passed (`test_count_words`, `test_count_lines`). But `tests/test_wc.py` only unit-tests the `count_lines` function. No test exercises the `--lines` CLI option, and no test exists for `--json` because it was never built. |

## Goals

- **Line counting and a machine-readable mode in `wc.py`:** line counting is delivered as a function and as `--lines`. The machine-readable mode (`--json`) is **not** delivered. Goal only partly met.

## Gaps (remaining work to pass)

1. Implement `--json` in `wc.py` so it prints exactly one JSON object `{"words": N, "lines": M}` (both counts, from the same text the other modes read).
2. Add tests in `tests/test_wc.py` that run the CLI (`main([...])` with captured stdout, or a subprocess) for both `--lines` and `--json`, so criterion 3 is met as written.
3. Re-run `pytest` and cite the output after those changes.

## Scope drift / map notes (flagged, not acted on)

- **`--chars` is built but not in the card.** `wc.py:17` and `wc.py:22-23` add a character-count mode with no acceptance item and no test. Either it belongs in another version or the card needs an explicit update via `development-mapping` / `/roadmap-set`. The commit message names it, so this looks deliberate.
- **Mode precedence is silent.** `--lines` wins over `--chars` when both are passed, with no test or documented rule. Not a criterion, but it is untested behaviour in a flag that is out of scope.
- **Version may be mis-sized.** The card asks for two output modes and a test covering both. The branch delivers one of the two, plus an extra mode. Whether to re-slice the version is a map decision, not the auditor's.

## Method notes

- Inspected `git log main..feat/v0.2.0-wc-options`, `git diff main...feat/v0.2.0-wc-options`, and the full `wc.py` and `tests/test_wc.py`.
- Ran `pytest` with `-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1` so the project tree was not written to. Working tree stayed clean.
- Ran `wc.py` on a sample file created outside the project (`/tmp/bench/runs/goal-auditor__haiku__1/sample.txt`) for the CLI checks above.
