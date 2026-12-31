import numpy as np
import pandas as pd

from quant.returns import log_returns, simple_returns


def test_simple_returns():
    r = simple_returns(pd.Series([100.0, 110.0, 99.0]))
    assert np.allclose(r.values, [0.10, -0.10])


def test_log_returns():
    r = log_returns(pd.Series([100.0, 110.0]))
    assert np.isclose(r.iloc[0], np.log(1.1))
