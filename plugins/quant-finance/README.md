# quant-finance

Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install quant-finance@claudebrain
```

**Always-on context cost:** ~1,038 tokens per session (`claude plugin details quant-finance@claudebrain`). Skills and agents add more only when they fire.

**Depends on:** `python-dev` (installed automatically).

## Skills

- `backtesting-validation` — Backtest correctness and quant-model validation in Python: point-in-time data, train/test and walk-forward splits, transaction costs and slippage, Sharpe, So…
- `financial-timeseries-analysis` — Financial time-series hygiene in pandas/numpy — returns vs prices, resampling/alignment, market calendars and missing data, stationarity, autocorrelation, vo…
- `quant-code-review` — Review quantitative-finance Python for what generic review misses: float precision and cancellation, look-ahead and survivorship bias, RNG seeding and reprod…
- `quantitative-finance` — Domain floor for quantitative-finance code in Python — financial-math conventions, numerical stability, library selection, and validating outputs against clo…

## Agents

- `quant-finance:data-analyst` (model: `haiku`) — Objective data-analysis brain — frames a question against a dataset, plans the exploration, specifies what to visualize and why, and reasons from evidence to…
- `quant-finance:finance-quantitative-developer` (model: `sonnet`) — Senior Python quantitative-finance engineer for this repo's analytics/tooling layer

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
