"""Column renames for the monthly exports."""
from __future__ import annotations

from csvtools.table import Row


def rename_columns(rows: list[Row], mapping: dict[str, str] = {}) -> list[Row]:
    return [{mapping.get(k, k): v for k, v in row.items()} for row in rows]
