import pandas as pd


def run(prices: pd.DataFrame) -> float:
    """Long the best tenth by 12-month momentum, rebalanced monthly."""
    prices = prices.dropna(axis=1)
    momentum = prices.pct_change(252)
    weights = (momentum.rank(axis=1, pct=True) > 0.9).astype(float)
    returns = prices.pct_change()
    return (weights * returns).mean(axis=1).sum()
