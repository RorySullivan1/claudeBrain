pytest output:
tests/test_ledger.py::test_parse_plain_0 PASSED
tests/test_ledger.py::test_parse_plain_1 PASSED
tests/test_ledger.py::test_parse_plain_2 PASSED
tests/test_ledger.py::test_parse_plain_3 PASSED
tests/test_ledger.py::test_parse_plain_4 PASSED
tests/test_ledger.py::test_parse_plain_5 PASSED
tests/test_ledger.py::test_parse_plain_6 PASSED
tests/test_ledger.py::test_parse_plain_7 PASSED
tests/test_ledger.py::test_parse_plain_8 PASSED
tests/test_ledger.py::test_parse_plain_9 PASSED
tests/test_ledger.py::test_parse_plain_10 PASSED
tests/test_ledger.py::test_parse_plain_11 PASSED
tests/test_ledger.py::test_parse_plain_12 PASSED
tests/test_ledger.py::test_parse_plain_13 PASSED
tests/test_ledger.py::test_parse_plain_14 PASSED
tests/test_ledger.py::test_parse_plain_15 PASSED
tests/test_ledger.py::test_parse_plain_16 PASSED
tests/test_ledger.py::test_parse_plain_17 PASSED
tests/test_ledger.py::test_parse_plain_18 PASSED
tests/test_ledger.py::test_parse_plain_19 PASSED
tests/test_ledger.py::test_parse_plain_20 PASSED
tests/test_ledger.py::test_parse_plain_21 PASSED
tests/test_ledger.py::test_parse_plain_22 PASSED
tests/test_ledger.py::test_parse_plain_23 PASSED
tests/test_ledger.py::test_parse_plain_24 PASSED
tests/test_ledger.py::test_parse_plain_25 PASSED
tests/test_ledger.py::test_parse_plain_26 PASSED
tests/test_ledger.py::test_parse_plain_27 PASSED
tests/test_ledger.py::test_parse_plain_28 PASSED
tests/test_ledger.py::test_parse_plain_29 PASSED
tests/test_ledger.py::test_parse_plain_30 PASSED
tests/test_ledger.py::test_parse_plain_31 PASSED
tests/test_ledger.py::test_parse_plain_32 PASSED
tests/test_ledger.py::test_parse_plain_33 PASSED
tests/test_ledger.py::test_parse_plain_34 PASSED
tests/test_ledger.py::test_parse_plain_35 PASSED
tests/test_ledger.py::test_parse_plain_36 PASSED
tests/test_ledger.py::test_parse_plain_37 PASSED
tests/test_ledger.py::test_parse_plain_38 PASSED
tests/test_ledger.py::test_parse_plain_39 PASSED
2 failed

app.log errors:
2026-12-01 00:00:18 ERROR rollup.worker TimeoutError: query exceeded 6s (host=db-primary)
2026-12-01 00:01:03 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:01:50 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:02:39 ERROR rollup.worker TimeoutError: query exceeded 20s (host=db-primary)
2026-12-01 00:03:09 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:03:32 ERROR rollup.worker TimeoutError: query exceeded 24s (host=db-primary)
2026-12-01 00:04:30 ERROR rollup.worker TimeoutError: query exceeded 13s (host=db-primary)
2026-12-01 00:04:53 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:04:55 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:06:29 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:08:13 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:08:21 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:08:28 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:08:33 ERROR rollup.worker TimeoutError: query exceeded 10s (host=db-replica-1)
2026-12-01 00:09:04 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:09:08 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:10:35 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:13:20 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:14:15 ERROR rollup.worker TimeoutError: query exceeded 27s (host=db-primary)
2026-12-01 00:16:46 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:20:44 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:22:29 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:23:29 ERROR rollup.worker TimeoutError: query exceeded 28s (host=db-replica-1)
2026-12-01 00:24:33 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:25:17 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:26:23 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:27:30 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:28:24 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:28:44 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)
2026-12-01 00:29:00 ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)

Most frequent error: TimeoutError.
