from ledger import balance


def close_accounts(accounts):
    for name, entries in accounts.items():
        if balance(entries) == 0:
            del accounts[name]
    return accounts
