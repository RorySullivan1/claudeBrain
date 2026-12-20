"""Dropping rows that repeat another row's key."""
from __future__ import annotations

from csvtools.table import Row


def dedupe_rows(rows: list[Row], keys: list[str], keep: str = "first") -> list[Row]:
    seen: dict[str, Row] = {}
    for row in rows:
        key = "".join(row[k].strip().lower() for k in keys)
        if keep == "last" or key not in seen:
            seen[key] = row
    return list(seen.values())
