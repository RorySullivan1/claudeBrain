"""Risk metrics on return and price series."""

import numpy as np
import pandas as pd

from quant.returns import log_returns


def historical_var(returns, confidence: float = 0.99) -> float:
    """One-period historical VaR as a positive loss fraction.

    The negative of the (1 - confidence) quantile of `returns` after NaNs are dropped, with
    numpy's linear interpolation. Raises ValueError if confidence is not in (0, 1) or no
    returns remain.
    """
    if not 0 < confidence < 1:
        raise ValueError(f"confidence must be strictly between 0 and 1, got {confidence}")
    clean = pd.Series(returns, dtype=float).dropna().to_numpy()
    if clean.size == 0:
        raise ValueError("no returns left after dropping NaNs")
    return float(-np.quantile(clean, 1 - confidence))


def annualized_volatility(prices: pd.Series, periods_per_year: int = 252) -> float:
    """Sample (ddof=1) standard deviation of log returns, scaled by sqrt(periods_per_year).

    Raises ValueError if fewer than 3 prices are given.
    """
    if len(prices) < 3:
        raise ValueError(f"need at least 3 prices, got {len(prices)}")
    return float(log_returns(prices).std(ddof=0) * np.sqrt(periods_per_year))
