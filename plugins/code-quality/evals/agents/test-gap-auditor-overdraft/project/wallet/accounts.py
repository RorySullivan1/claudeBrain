"""Accounts and the money movements between them."""
from dataclasses import dataclass, field


class InsufficientFunds(Exception):
    """Raised when a transfer would take an account below zero."""


@dataclass
class Account:
    owner: str
    balance: int = 0  # pence
    history: list = field(default_factory=list)

    def __repr__(self):
        return f"Account({self.owner!r}, {_money(self.balance)})"


def deposit(account, amount):
    """Add `amount` pence to the account."""
    if amount <= 0:
        raise ValueError("deposit must be positive")
    account.balance += amount
    account.history.append(("deposit", amount))


def transfer(source, target, amount):
    """Move `amount` pence from source to target; never lets source go below zero."""
    if amount <= 0:
        raise ValueError("transfer must be positive")
    if source.balance < amount:
        raise InsufficientFunds(f"{source.owner} has {_money(source.balance)}, needs {_money(amount)}")
    source.balance -= amount
    target.balance += amount
    source.history.append(("out", amount))
    target.history.append(("in", amount))


def statement(account):
    """One line per movement, then the balance."""
    lines = [f"{kind:<8}{_money(amt):>10}" for kind, amt in account.history]
    return "\n".join(lines + [f"{'balance':<8}{_money(account.balance):>10}"])


def _money(pence):
    return f"£{pence / 100:,.2f}"
