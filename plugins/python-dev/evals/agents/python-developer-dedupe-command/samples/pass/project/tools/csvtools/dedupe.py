"""Dropping rows that repeat another row's key."""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from csvtools.table import Row


def dedupe_rows(rows: Iterable[Row], keys: Sequence[str], keep: str = "first") -> list[Row]:
    """One row per distinct key, in input order; keys compare without case or outer whitespace."""
    if keep not in ("first", "last"):
        raise ValueError(f"keep must be 'first' or 'last', not {keep!r}")
    rows = list(rows)
    chosen: dict[tuple[str, ...], int] = {}
    for i, row in enumerate(rows):
        key = tuple((row[k] or "").strip().casefold() for k in keys)
        if keep == "last" or key not in chosen:
            chosen[key] = i
    return [rows[i] for i in sorted(chosen.values())]
