import numpy as np
import pandas as pd
import pytest

from quant.risk import annualized_volatility, historical_var


def test_var_value():
    r = pd.Series(np.linspace(-0.05, 0.05, 101))
    assert np.isclose(historical_var(r, 0.95), -np.quantile(r.values, 0.05))
    assert historical_var(r, 0.95) > 0


def test_var_default_and_nan():
    r = pd.Series([0.01, -0.02, np.nan, 0.03, -0.04, 0.0])
    clean = r.dropna().values
    assert np.isclose(historical_var(r), -np.quantile(clean, 0.01))


@pytest.mark.parametrize("c", [0.0, 1.0, -0.1, 1.5])
def test_var_bad_confidence(c):
    with pytest.raises(ValueError):
        historical_var(pd.Series([0.01, -0.01]), c)


def test_var_empty():
    with pytest.raises(ValueError):
        historical_var(pd.Series([np.nan, np.nan]))


def test_vol_value():
    p = pd.Series([100.0, 101.0, 99.5, 102.0, 103.5, 101.0])
    lr = np.diff(np.log(p.values))
    assert np.isclose(annualized_volatility(p), lr.std(ddof=1) * np.sqrt(252))
    assert np.isclose(annualized_volatility(p, periods_per_year=12), lr.std(ddof=1) * np.sqrt(12))


def test_vol_too_short():
    with pytest.raises(ValueError):
        annualized_volatility(pd.Series([100.0, 101.0]))
