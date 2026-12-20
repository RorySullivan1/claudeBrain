Added the `dedupe` command.

Files touched:
- `tools/csvtools/dedupe.py` (new): `dedupe_rows(rows, keys, keep="first")`.
- `tools/csvtools/cli.py`: the `dedupe` subcommand; an unknown `--key` raises `CsvToolError`, so it exits 2 like the other errors.
- `tools/tests/test_dedupe.py` (new): 3 tests.

Verification, from `tools/`: `ruff check .` passes; `pytest` gives 5 passed.

Not changed: `convert.py` has a mutable default argument (`mapping={}`), hidden from ruff by a per-file ignore. It's unrelated, so I left it.
