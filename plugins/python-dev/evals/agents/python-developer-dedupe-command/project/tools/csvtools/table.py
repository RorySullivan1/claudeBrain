"""Reading and writing CSV files as (columns, rows)."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import TextIO

Row = dict[str, str]


class CsvToolError(Exception):
    """A problem with the input that the user can fix; the CLI prints it and exits 2."""


def read_table(path: Path) -> tuple[list[str], list[Row]]:
    """The file's columns and rows. Excel's UTF-8 byte-order mark is dropped."""
    if not path.is_file():
        raise CsvToolError(f"no such file: {path}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        if not reader.fieldnames:
            raise CsvToolError(f"{path} has no header row")
        return list(reader.fieldnames), rows


def write_table(out: TextIO, columns: list[str], rows: list[Row]) -> None:
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
