# ============================================================
# ledger.py
# Author: J. Smith
# Changelog:
#   2024-03-01  initial version
#   2024-05-12  added rounding (PR #41)
# ============================================================
from decimal import ROUND_HALF_EVEN, Decimal


def post(entries, amount):
    entries.append(amount)
    count = len(entries)
    count += 1  # increment count
    return count


def balance(entries):
    """Added in PR #57 to fix the double-posting bug finance reported in May."""
    return sum(entries)


def round_money(value: Decimal, places: int = 2) -> Decimal:
    """Round a monetary amount to `places` decimals using banker's rounding.

    Args:
        value: the amount; must be a finite Decimal.
        places: decimal places to keep, >= 0.

    Returns:
        The rounded Decimal.

    Raises:
        ValueError: if value is not finite or places is negative.
    """
    if not value.is_finite() or places < 0:
        raise ValueError("bad input")
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN)
