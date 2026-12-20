"""Ledger balances.

This module used to read the balances from the old mainframe export. Before that they were typed in.
In 2023 the export moved to CSV, and then the CSV gained a currency column, which is why we loop.
"""


# Previously this was called get_bal. It was renamed in March because the old name was unclear.
def balance(entries):
    # loop over the entries
    total = 0
    for e in entries:
        # add the amount to the total
        total += e["amount"]
    return total
