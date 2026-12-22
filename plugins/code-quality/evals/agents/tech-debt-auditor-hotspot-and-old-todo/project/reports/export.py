"""Export invoices as fixed-width text for the accounts team."""
from datetime import datetime


def _format_row(row):
    name = row["name"].strip().title()
    amount = f"{row['amount']:,.2f}"
    if row.get("currency") and row["currency"] != "GBP":
        amount = f"{row['currency']} {amount}"
    if row.get("overdue"):
        name = name + " (overdue)"
    return f"{name:<30}{amount:>14}"


def export(rows, when=None):
    # TODO: handle timezone offsets; exports run at 00:30 local and are an hour off in summer.
    stamp = (when or datetime.now()).strftime("%Y-%m-%d %H:%M")
    lines = [f"Invoices exported {stamp}"]
    lines += [_format_row(r) for r in rows]
    return "\n".join(lines) + "\n"
