**Method:** read the tests.

| Rank | Behaviour | Location | Why it's risky | Test to add |
|---|---|---|---|---|
| 1 | `statement` output | `wallet/accounts.py:39-42` | Public and untested. | Check the statement lines. |
| 2 | `deposit` rejects zero with ValueError | `wallet/accounts.py:22` | Validation. | Test deposit(0) raises. |
| 3 | `Account.__repr__` | `wallet/accounts.py:16` | Untested. | Check repr. |

**Covered well:** `transfer` is tested by two tests.
