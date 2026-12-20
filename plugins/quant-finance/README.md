# quant-finance

Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install quant-finance@claudebrain
```

**Always-on context cost:** ~369 tokens per session (`claude plugin details quant-finance@claudebrain`). Skills and agents add more only when they fire.

**Depends on:** `python-dev` (installed automatically).

## Skills

- `backtesting-validation` — Backtest correctness: point-in-time data, walk-forward, costs, Sharpe and drawdown, overfitting
- `financial-timeseries-analysis` — Financial time series in pandas: returns, resampling, calendars, volatility, rolling features without look-ahead
- `quant-code-review` — Review quant Python for precision, look-ahead and survivorship bias, seeding, units and signs
- `quantitative-finance` — Quant math conventions in Python: pricing, discounting, greeks, VaR, day counts, numerical stability

## Agents

- `quant-finance:data-analyst` (model: `haiku`) — Plans and reasons through a data analysis, independent of language or tool: frames the question, picks what to examine and visualize, and states what the evide…
- `quant-finance:finance-quantitative-developer` (model: `sonnet`) — Senior Python quant engineer: implements or modifies pricing models, risk metrics (VaR, greeks, volatility), portfolio analytics, signal/factor code and financ…

## Evals

`evals/triggers.jsonl` holds 14 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 2 planted-defect case(s): `data-analyst-simpsons-paradox` (data-analyst), `quant-developer-risk-metrics` (finance-quantitative-developer). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
