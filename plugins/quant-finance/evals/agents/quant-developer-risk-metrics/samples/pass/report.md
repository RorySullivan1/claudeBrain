## What changed
Added `tools/quant/risk.py`:
- `historical_var(returns, confidence=0.99)`: `-np.quantile(returns_without_nans, 1 - confidence)` (linear interpolation), returned as a float. Raises `ValueError` if confidence is not strictly in (0, 1) or no returns remain after dropping NaNs. Accepts any array-like or Series.
- `annualized_volatility(prices, periods_per_year=252)`: `log_returns(prices).std(ddof=1) * sqrt(periods_per_year)` using `quant.returns.log_returns`. Raises `ValueError` if `len(prices) < 3`.

Added `tools/tests/test_risk.py` with 13 tests. They cover a hand-computed linear-interpolated quantile, NaN dropping, sign, bad confidence values, empty and all-NaN input, a closed-form volatility (alternating ±a log returns), agreement with `log_returns`, and the too-few-prices error.

## Files touched
- `tools/quant/risk.py` (new)
- `tools/tests/test_risk.py` (new)

## Verification (run from `tools/`)
- `ruff check .`: All checks passed. `ruff format --check .`: already formatted.
- `pytest -q`: 14 passed (1 existing and 13 new). My first run had one failing test because I wrote the wrong expected value; I corrected the test, not the code.
- No type checker is configured, so none was run.

## Caveats and decisions for the caller
- VaR is positive for a loss. If the quantile is a gain (all returns above 0 at that level), it returns a negative number and does not clamp it to 0. Tell me if you want it clamped.
- The VaR input is interpreted as simple or log returns exactly as supplied. There is no conversion and no horizon scaling.
- The 3-price check uses `len(prices)`, as specified. NaN prices are not counted separately. `log_returns` drops NaN returns, so a series with NaNs can leave fewer than 2 returns. Then `std(ddof=1)` is NaN and no error is raised.
- `periods_per_year` is not validated (for example, ≤ 0).
- I did not touch `quant/__init__.py` or `pyproject.toml`.
