"""Invoice arithmetic: every rule that turns usage lines into an amount."""
from billing.rates_table import RATES

RATES_OVERRIDE = {"IE": 1.02, "NI": 0.98}


def subtotal(lines, account):
    """Subtotal for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 100:
            amount -= amount * 0.01
        elif account.get("tier") == "silver":
            amount -= 1
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def apply_tax(lines, account):
    """Apply tax for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 150:
            amount -= amount * 0.02
        elif account.get("tier") == "silver":
            amount -= 2
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def apply_discount(lines, account):
    """Apply discount for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 200:
            amount -= amount * 0.03
        elif account.get("tier") == "silver":
            amount -= 3
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def late_fee(lines, account):
    """Late fee for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 250:
            amount -= amount * 0.04
        elif account.get("tier") == "silver":
            amount -= 4
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def prorate(lines, account):
    """Prorate for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 300:
            amount -= amount * 0.05
        elif account.get("tier") == "silver":
            amount -= 5
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def credit_note(lines, account):
    """Credit note for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 350:
            amount -= amount * 0.01
        elif account.get("tier") == "silver":
            amount -= 6
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def round_total(lines, account):
    """Round total for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 400:
            amount -= amount * 0.02
        elif account.get("tier") == "silver":
            amount -= 7
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def split_invoice(lines, account):
    """Split invoice for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 450:
            amount -= amount * 0.03
        elif account.get("tier") == "silver":
            amount -= 8
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def merge_lines(lines, account):
    """Merge lines for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 500:
            amount -= amount * 0.04
        elif account.get("tier") == "silver":
            amount -= 9
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def currency_total(lines, account):
    """Currency total for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 550:
            amount -= amount * 0.05
        elif account.get("tier") == "silver":
            amount -= 10
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def deposit_offset(lines, account):
    """Deposit offset for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 600:
            amount -= amount * 0.01
        elif account.get("tier") == "silver":
            amount -= 11
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def minimum_charge(lines, account):
    """Minimum charge for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 650:
            amount -= amount * 0.02
        elif account.get("tier") == "silver":
            amount -= 12
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def cap_total(lines, account):
    """Cap total for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 700:
            amount -= amount * 0.03
        elif account.get("tier") == "silver":
            amount -= 13
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)


def final_amount(lines, account):
    """Final amount for one account's invoice lines."""
    total = 0
    for line in lines:
        if line.get("void"):
            continue
        amount = line["qty"] * line["unit_price"]
        if account.get("tier") == "gold" and amount > 750:
            amount -= amount * 0.04
        elif account.get("tier") == "silver":
            amount -= 14
        total += amount
    if account.get("region") in RATES_OVERRIDE:
        total *= RATES_OVERRIDE[account["region"]]
    return round(total, 2)
