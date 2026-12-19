import numpy as np
import pandas as pd
import pytest

from quant.risk import annualized_volatility, historical_var


def test_var_is_positive_loss():
    r = pd.Series([-0.04, -0.02, 0.0, 0.01, 0.03])
    assert np.isclose(historical_var(r, 0.75), -np.quantile(r.values, 0.25))
    assert historical_var(r, 0.75) > 0


def test_var_drops_nans():
    got = historical_var(pd.Series([np.nan, -0.1, 0.1]))
    assert np.isclose(got, -np.quantile([-0.1, 0.1], 0.01))


@pytest.mark.parametrize("c", [0, 1, 2])
def test_var_rejects_confidence(c):
    with pytest.raises(ValueError):
        historical_var(pd.Series([0.01]), c)


def test_vol_matches_definition():
    p = pd.Series([100.0, 102.0, 101.0, 103.0])
    lr = np.diff(np.log(p.values))
    assert np.isclose(annualized_volatility(p), lr.std(ddof=1) * np.sqrt(252))


def test_vol_needs_three_prices():
    with pytest.raises(ValueError):
        annualized_volatility(pd.Series([100.0, 101.0]))
