"""Date helpers."""
from datetime import date


def month_start(d):
    # TODO: rename to first_of_month once the callers are updated.
    return date(d.year, d.month, 1)
