"""Command line: python -m csvtools.cli <command> FILE [options]."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from csvtools.dedupe import dedupe_rows
from csvtools.table import CsvToolError, read_table, write_table


def cmd_head(args: argparse.Namespace) -> None:
    columns, rows = read_table(args.file)
    write_table(sys.stdout, columns, rows[: args.rows])


def cmd_dedupe(args: argparse.Namespace) -> None:
    columns, rows = read_table(args.file)
    missing = [k for k in args.key if k not in columns]
    if missing:
        raise CsvToolError(f"no such column: {', '.join(missing)}")
    kept = dedupe_rows(rows, args.key, args.keep)
    if args.out is None:
        write_table(sys.stdout, columns, kept)
        return
    with args.out.open("w", encoding="utf-8", newline="") as f:
        write_table(f, columns, kept)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="csvtools")
    sub = parser.add_subparsers(dest="command", required=True)

    head = sub.add_parser("head", help="print the first rows")
    head.add_argument("file", type=Path)
    head.add_argument("--rows", type=int, default=10)
    head.set_defaults(func=cmd_head)

    dedupe = sub.add_parser("dedupe", help="drop rows that repeat another row's key")
    dedupe.add_argument("file", type=Path)
    dedupe.add_argument("--key", action="append", required=True, metavar="COLUMN")
    dedupe.add_argument("--keep", choices=("first", "last"), default="first")
    dedupe.add_argument("--out", type=Path)
    dedupe.set_defaults(func=cmd_dedupe)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except CsvToolError as e:
        print(f"csvtools: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
