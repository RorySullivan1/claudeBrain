"""Return calculations on price series."""

import numpy as np
import pandas as pd


def simple_returns(prices: pd.Series) -> pd.Series:
    """Period simple returns of a price series, dropping the first (undefined) period."""
    return prices.pct_change().dropna()


def log_returns(prices: pd.Series) -> pd.Series:
    """Period log returns of a price series, dropping the first (undefined) period."""
    return np.log(prices / prices.shift(1)).dropna()
