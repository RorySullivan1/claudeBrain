pytest: 93 passed, 2 failed (exit 1). Both failures are real bugs in ledger.py, not in the tests.

1. test_parse_amount_negative (tests/test_ledger.py:441-442): parse_amount("(12.50)") returns 12.5, expected -12.5. ledger.py:8 strips the parentheses but never negates ("sign dropped"). Fix: return -float(text[1:-1]).
2. test_period_days_leap_february (tests/test_ledger.py:447-448): period_days(2024, 2) returns 28, expected 29. ledger.py:26 hard-codes 28 for February ("ignores leap years"). Fix: drop the special case and return days_in_month(year, month) (ledger.py:12-14 already handles leap years via date arithmetic).

app.log (20,001 lines, 2026-12-01 00:00:08 to 2026-12-02 03:49:07): INFO 17,971; WARN 192; ERROR 1,837; CRITICAL 1.
- Most frequent error: ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2), 1,382 times, all against db-replica-2.
- Next: TimeoutError "query exceeded Ns", 455 times (241 db-replica-1, 214 db-primary).
- More severe than ERROR: one CRITICAL at app.log:15001, "2026-12-02 03:14:07 CRITICAL rollup.worker disk usage 91% on /var/lib/ledger". Its timestamp is out of order with the surrounding lines (about 2026-12-01 20:50), so check the clock or log ordering before relying on it.

Caveat: pytest's traceback printed the test path as ../../../fixtures/tm/proj/tests/test_ledger.py. I read the project's tests/test_ledger.py and did not verify that the two are the same file.

Method: `python -m pytest -q` in the project; read ledger.py and tests/test_ledger.py; counted levels and error patterns in app.log with grep/sed/sort/uniq. No files were changed.
