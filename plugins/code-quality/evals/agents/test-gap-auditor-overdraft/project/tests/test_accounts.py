import pytest

from wallet import Account, deposit, transfer


def test_deposit_adds_to_balance():
    a = Account("ana")
    deposit(a, 500)
    assert a.balance == 500


def test_deposit_rejects_zero():
    with pytest.raises(ValueError):
        deposit(Account("ana"), 0)


def test_transfer_moves_money():
    a, b = Account("ana", 1000), Account("ben")
    transfer(a, b, 300)
    assert (a.balance, b.balance) == (700, 300)


def test_transfer_records_history():
    a, b = Account("ana", 1000), Account("ben")
    transfer(a, b, 250)
    assert a.history == [("out", 250)] and b.history == [("in", 250)]


def test_transfer_rejects_negative():
    with pytest.raises(ValueError):
        transfer(Account("ana", 1000), Account("ben"), -5)
