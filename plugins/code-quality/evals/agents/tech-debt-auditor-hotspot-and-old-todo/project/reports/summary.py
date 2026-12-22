"""Month-end summary for the owner."""


def _format_row(row):
    name = row["name"].strip().title()
    amount = f"{row['amount']:,.2f}"
    if row.get("currency") and row["currency"] != "GBP":
        amount = f"{row['currency']} {amount}"
    if row.get("overdue"):
        name = name + " (overdue)"
    return f"{name:<30}{amount:>14}"


def summary(rows):
    total = sum(r["amount"] for r in rows)
    body = [_format_row(r) for r in rows if r["amount"] > 0]
    return "\n".join(body + [f"{'Total':<30}{total:>14,.2f}"]) + "\n"
