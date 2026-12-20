def var_99(returns):
    """1-day 99% value at risk."""
    ordered = sorted(returns)
    return ordered[int(len(ordered) * 0.01)]


def sharpe(mean, stdev):
    return mean / stdev * 252
