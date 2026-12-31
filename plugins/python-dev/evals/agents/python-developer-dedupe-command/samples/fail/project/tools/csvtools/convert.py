"""Column renames for the monthly exports."""
from __future__ import annotations

from csvtools.table import Row


def rename_columns(rows: list[Row], mapping: dict[str, str] | None = None) -> list[Row]:
    mapping = mapping or {}
    return [{mapping.get(k, k): v for k, v in row.items()} for row in rows]
