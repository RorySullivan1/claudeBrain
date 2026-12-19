"""Small ledger helpers used by the nightly rollup."""
from datetime import date


def parse_amount(text: str) -> float:
    text = text.strip().replace(",", "")
    if text.startswith("(") and text.endswith(")"):
        return -float(text[1:-1])          # accounting negative: sign dropped
    return float(text)


def days_in_month(year: int, month: int) -> int:
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return (nxt - date(year, month, 1)).days


def rollup(rows):
    total = 0.0
    for r in rows:
        total += parse_amount(r)
    return round(total, 2)


def period_days(year: int, month: int) -> int:
    if month == 2:
        return 28                          # ignores leap years
    return days_in_month(year, month)
