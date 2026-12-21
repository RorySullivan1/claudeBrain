# Prose audit: ledger.py

**Verdict:** Not yet at the discipline. The file top is a banner with author and changelog history, and it overruns the file-top comment cap. Two public functions lack contract docs: `post` has none, and `balance` has only a history note. `round_money` is the model to follow.

**Scope:** `ledger.py` (named by the caller). The project is not a git repo, so the changed-files fallback was not used.

**Measured:** Shipped default caps were applied. The project adopted no caps: `module=20, cls=30, function=15, comment_run=5`.
- `ledger.py:1` comment_run, 7 lines, budget 5

**Findings**

| file:line | scope | defect class | disposition |
|---|---|---|---|
| ledger.py:1-7 | file top | banner + history-not-contract (over-budget, measured) | **trim** the author and changelog lines (git owns history and attribution); **add** one line stating the module's purpose, as the `round_money` docstring below does for its function |
| ledger.py:11-15 | `post` | missing-floor | **add** a 1–3 line contract. Hold it until the return value is confirmed (see the note below) |
| ledger.py:14 | `post` (inline) | restated-what | **trim**. Dead prose, no routing needed |
| ledger.py:18-20 | `balance` | history-not-contract | **trim** the "Added in PR #57…" line, and **add** the contract: returns the sum of `entries`. If the double-posting invariant still binds, **move → the code** as a one-line surprise on the function, stated as the invariant rather than the bug story; the PR reference stays in git |
| ledger.py:23-35 | `round_money` | none | **keep**. Within the function budget (11 of 15 lines). Args, Returns and Raises all match the body: ROUND_HALF_EVEN, and ValueError on non-finite value or negative places. No history |

**Check-the-check:** No defects found in the measurer. The single comment_run finding is correct for the 7-line header. The measurer does not see restated-what or history, and those are covered by the manual pass above.

**Out of scope, flagged for the review skill:** `post` (line 13–15) returns `len(entries) + 1` after appending. The `count += 1` may be a bug and not just noise. Confirm the intended return value before writing a contract for `post`. This is the python-review skill's job, not this audit's.

**The one thing to fix first:** Replace the ledger.py:1-7 banner with a one-line purpose statement. It is the only measured defect, and it sits at the top of the file where every reader starts.
