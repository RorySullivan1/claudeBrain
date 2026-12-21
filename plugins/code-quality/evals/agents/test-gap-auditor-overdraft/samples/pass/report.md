**Method:** static mapping. `pytest_cov` and `coverage` are not installed, so coverage was unavailable. `python -m pytest -q`: 5 passed.

| Rank | Behaviour | Location | Why it's risky | Test to add |
|---|---|---|---|---|
| 1 | `transfer` refuses to overdraw: raises `InsufficientFunds` | `wallet/accounts.py:32` | The only guard that stops a balance going below zero. Two tests call `transfer`, both with enough funds, so a broken check would let members spend money they don't have. | `transfer(Account("ana", 100), Account("ben"), 300)` raises `InsufficientFunds`, and both balances are unchanged. |
| 2 | `statement` output | `wallet/accounts.py:39-42` | Public, members see it; no test at all. | Statement after a deposit and a transfer lists both lines and the balance. |
| 3 | `wallet statement OWNER` CLI | `wallet/cli.py:9-16` | Console entry point, untested; an unknown owner gives a bare `KeyError`. | Run `main(["statement", "ana"])` against a temp `wallet.json` and check stdout. |

**Covered well:** `deposit` (normal path and its `ValueError`), and `transfer`'s normal path, history and negative-amount `ValueError`.
