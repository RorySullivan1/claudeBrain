"""Generate app.log (20,001 lines, ~1.4 MB), too big to commit. Seeded, so every run gets the same file.

Planted: 1,382 ConnectionResetError on db-replica-2 (the most frequent error), 455 TimeoutErrors split
241 db-replica-1 / 214 db-primary, 192 WARN, and one CRITICAL disk line at line 15,001 whose timestamp
is out of order with its neighbours.
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

rng = random.Random(20261201)
kinds = ["info"] * 17971 + ["reset"] * 1382 + ["t1"] * 241 + ["tp"] * 214 + ["warn"] * 192
rng.shuffle(kinds)
t = datetime(2026, 12, 1, 0, 0, 8)
lines = []
for i, kind in enumerate(kinds):
    stamp = t.strftime("%Y-%m-%d %H:%M:%S")
    if kind == "info":
        lines.append(f"{stamp} INFO rollup.worker processed batch {i} rows={rng.randint(10, 999)}")
    elif kind == "reset":
        lines.append(f"{stamp} ERROR rollup.worker ConnectionResetError: [Errno 104] Connection reset by peer (host=db-replica-2)")
    elif kind in ("t1", "tp"):
        host = "db-replica-1" if kind == "t1" else "db-primary"
        lines.append(f"{stamp} ERROR rollup.worker TimeoutError: query exceeded {rng.randint(5, 30)}s (host={host})")
    else:
        lines.append(f"{stamp} WARN cache.client miss ratio {rng.uniform(0.4, 0.95):.2f}")
    t += timedelta(seconds=rng.randint(1, 10))
lines.insert(15000, "2026-12-02 03:14:07 CRITICAL rollup.worker disk usage 91% on /var/lib/ledger")
(Path(sys.argv[1]) / "app.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
