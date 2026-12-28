# Project Summary

## Design

The system combines five signed daily factors—trend, momentum, volume, volatility, and gap absorption—into one interpretable score. The existing decision layer buys at scores of 2 or more, exits at 0 or less, and otherwise holds/stays out. The backtest uses next-session opens, transaction costs, volatility-based sizing, a stop, monthly target, and capital loss halt. `dashboard.py` calls the project's actual factor and decision functions, shows interactive price/equity/drawdown/monthly charts with hover explanations, and compares one-factor versions and removals on training rows only.

## Results and limits

The dashboard ran on 492 training rows from 2023-12-01 through 2025-11-28. Its baseline matches `main.py`: 22 trades, +1.22% return, -6.24% observed-equity drawdown, and 22.73% win rate. Buy-and-hold returned +13.17% using the existing invested-amount denominator. This is a short, single-stock historical test, not evidence of future performance. The backtest's final-row forced close and its drawdown convention are documented in `BACKTEST_REPORT.md`.

## Left out and why

- No changes to the original factors, strategy thresholds, `decision.py`, `backtest.py`, or `main.py`; the dashboard, comparison script, tests, and documents are separate from the strategy.
- No parameter search or selection based on dates from 2025-12-01 onward. Holdout results had already been seen once; the period remains marked as contaminated and separate from comparisons.
- No advanced statistics or external data services; the interactive report is a local HTML file, and the dashboard uses the supplied CSV. Browser inspection was unavailable; generated markup and report creation were tested instead.
- Fees beyond the simulator's transaction-cost model, taxes, market impact, and live execution differences remain out of scope.

## Why these factors
- Trend (50-day average): shows the medium-term direction.
- Momentum (20-day return): can turn before trend does.
- Volume: heavy trading gives a move more weight.
- Volatility: a penalty when recent swings are unusually large.
- Gap absorption (own factor): an opening gap reversed during the day
  shows who won the session. Idea from comparing the open with the close.

## Left out
News, company valuation, market-index data, machine learning, short
selling and live trading: they need more data and time.

## AI log
Used: Claude for stock and factor advice, backtest code and the first
dashboard; 
Junie to adapt the dashboard, add tests and write documents.
Wrong or changed: the first volatility rule gave a buy vote whenever the
market was calm, so it became 0 or -1. A separate script from Claude did
not fit the project and was dropped. EMA for trend was not adopted.
Holdout: seen early by running main.py; nothing was tuned from it.
Known limit: buy-and-hold is invested during the warm-up days, when the
strategy cannot trade.