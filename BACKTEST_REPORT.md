# Training Backtest Report

## Scope and method

- Input: `data/INFY_clean.csv`; 492 training rows from 2023-12-01 through 2025-11-28. Rows dated 2025-12-01 or later are excluded before any factor calculation. The supplied downloader uses `INFY.NS`; prices and account amounts are treated as Indian rupees, without currency conversion.
- Capital and execution rules: the existing `backtest.py` values and logic, including ₹100,000 starting capital, 0.15% transaction cost per side, 5% stop, 2% risk sizing, a 10% initial-capital loss halt, and a 2% monthly target. Decision score thresholds and all non-replaced factors are unchanged.
- Each one-factor scenario replaces only its corresponding score: RSI-14 replaces momentum (RSI above/below 50 scores +1/-1); MACD replaces momentum (EMA 12/26 line above/below EMA-9 signal scores +1/-1); EMA 20/50 replaces trend (EMA-20 above/below EMA-50 scores +1/-1). Equal indicator values and warm-up rows score 0. These are signed regimes, not optimized thresholds.
- Returns are final equity divided by the ₹100,000 starting capital. Drawdown includes starting capital as the initial high-water mark. Annual runs are independent with fresh capital; the existing backtest loop begins on each slice's second row, so no position or prior-year signal carries across annual boundaries.

## Factor replacement results

| Scenario | Trades | Return | Maximum drawdown |
|---|---:|---:|---:|
| Baseline | 22 | +1.22% | -6.24% |
| RSI-14 for momentum | 23 | -0.00% | -6.62% |
| MACD for momentum | 18 | -2.41% | -8.51% |
| EMA 20/50 for trend | 17 | +0.74% | -5.99% |

### Calendar-year runs

Each year below is simulated separately with fresh ₹100,000 capital. The 2023 training slice has only the December rows, so the existing long-window factors are not ready and no trades occur.

| Year | Scenario | Trades | Return | Maximum drawdown |
|---|---|---:|---:|---:|
| 2023 | Baseline | 0 | 0.00% | 0.00% |
| 2023 | RSI-14 for momentum | 0 | 0.00% | 0.00% |
| 2023 | MACD for momentum | 0 | 0.00% | 0.00% |
| 2023 | EMA 20/50 for trend | 0 | 0.00% | 0.00% |
| 2024 | Baseline | 13 | +1.62% | -4.74% |
| 2024 | RSI-14 for momentum | 10 | +2.97% | -3.85% |
| 2024 | MACD for momentum | 7 | +3.12% | -3.37% |
| 2024 | EMA 20/50 for trend | 11 | +1.25% | -4.48% |
| 2025 | Baseline | 9 | -0.59% | -2.30% |
| 2025 | RSI-14 for momentum | 13 | -2.94% | -3.55% |
| 2025 | MACD for momentum | 11 | -5.36% | -5.39% |
| 2025 | EMA 20/50 for trend | 6 | -0.65% | -2.16% |

## Baseline performance and targets

The baseline made 22 closed trades, with a 22.73% win rate, ₹1,222.59 net profit, +1.22% return, and -6.24% maximum drawdown. The 2% monthly equity target was reached during 1 of 24 months (July 2024). The 10% loss halt measured from initial capital was not hit.

Monthly profit is the change in end-of-month equity and includes marked-to-market open positions. The target column means the 2% threshold was reached by an end-of-day equity value during that month.

| Month | Profit | Return | 2% target reached |
|---|---:|---:|:---:|
| 2023-12 | ₹0.00 | 0.00% | No |
| 2024-01 | ₹0.00 | 0.00% | No |
| 2024-02 | ₹0.00 | 0.00% | No |
| 2024-03 | ₹0.00 | 0.00% | No |
| 2024-04 | ₹0.00 | 0.00% | No |
| 2024-05 | ₹0.00 | 0.00% | No |
| 2024-06 | ₹1,618.71 | 1.62% | No |
| 2024-07 | ₹3,840.78 | 3.78% | Yes |
| 2024-08 | ₹760.22 | 0.72% | No |
| 2024-09 | -₹1,105.75 | -1.04% | No |
| 2024-10 | -₹976.55 | -0.93% | No |
| 2024-11 | -₹1,037.19 | -1.00% | No |
| 2024-12 | -₹1,419.67 | -1.38% | No |
| 2025-01 | ₹19.53 | 0.02% | No |
| 2025-02 | ₹0.00 | 0.00% | No |
| 2025-03 | ₹0.00 | 0.00% | No |
| 2025-04 | ₹0.00 | 0.00% | No |
| 2025-05 | -₹992.28 | -0.98% | No |
| 2025-06 | ₹126.96 | 0.13% | No |
| 2025-07 | -₹303.55 | -0.30% | No |
| 2025-08 | ₹0.00 | 0.00% | No |
| 2025-09 | ₹0.00 | 0.00% | No |
| 2025-10 | -₹134.68 | -0.13% | No |
| 2025-11 | ₹826.06 | 0.82% | No |

## Buy-and-hold comparison

Using the existing `buy_and_hold` calculation: one buy-and-hold trade produced ₹13,006.02 profit and +13.17% return. Its return denominator is the amount invested (not the full initial account balance), unlike the strategy return above. Marked-equity maximum drawdown was -29.89%; the existing buy-and-hold equity curve does not deduct an exit cost for that drawdown calculation.

## Calculation caveat

The existing `run_backtest` equity series omits the initial-capital point and starts after its first processed session. This report's drawdown helper adds the ₹100,000 starting point so an early loss is measured against initial capital; the existing strategy/backtest implementation was not changed. The results are still subject to the existing simulator's execution and accounting conventions.

## Dashboard cross-check and extra factor versions

Running `python dashboard.py` processed 492 training rows dated 2023-12-01 through 2025-11-28, and wrote `report.html` plus `factor_comparison.csv`. The dashboard baseline matched `main.py` on training data: 22 trades, +1.22% return, -6.24% maximum drawdown, 22.73% win rate, and ₹1,222.59 net profit. The dashboard buy-and-hold card now uses the existing benchmark's invested-amount denominator (+13.17% return), rather than treating the entire ₹100,000 account as invested. The dashboard drawdown is calculated using `main.py`'s observed-equity peak convention; it does not add starting capital as a separate peak. These conventions happen to give the same -6.24% maximum drawdown on this training run, but can differ on other datasets.

The dashboard also reports the following one-factor versions and removals, each tested independently on training data with the original decisions, thresholds, costs, and backtest rules. They are descriptive comparisons, not a selection or recommendation.

The dashboard's EMA 20/50 version calculates EMA values from the first observation, whereas `compare_factors.py` waits for 20 and 50 observations respectively. Their reported results happen to match on this dataset; they are not identical warm-up definitions.

| Factor | Version | Trades | Return | Maximum drawdown |
|---|---|---:|---:|---:|
| Trend | Close vs SMA-20 | 24 | +2.61% | -3.28% |
| Trend | Close vs EMA-50 | 26 | -1.09% | -7.89% |
| Trend | EMA-20 vs EMA-50 | 17 | +0.74% | -5.99% |
| Trend | Removed | 12 | +1.74% | -2.79% |
| Momentum | 10-day return | 21 | +0.36% | -7.31% |
| Momentum | 60-day return | 18 | +1.90% | -5.41% |
| Momentum | RSI-14 above 50 | 23 | -0.00% | -6.62% |
| Momentum | MACD above signal | 18 | -2.41% | -8.51% |
| Momentum | Removed | 14 | -1.57% | -5.82% |
| Volume | 10-day average | 23 | +1.11% | -6.08% |
| Volume | 50-day average | 22 | +0.93% | -6.42% |
| Volume | Removed | 11 | +1.57% | -5.32% |
| Volatility | 5 vs 60 days | 27 | -1.41% | -7.80% |
| Volatility | 20 vs 60 days | 23 | -3.61% | -8.43% |
| Volatility | Removed | 21 | +5.93% | -8.07% |
| Gap absorption | Gap over 0.25% | 25 | +4.87% | -3.32% |
| Gap absorption | Gap over 1% | 21 | +0.70% | -6.76% |
| Gap absorption | Removed | 21 | +0.48% | -6.97% |

## Timing audit and dashboard metrics

- Trend and momentum use rolling averages and prior closes; volume compares the current day's volume to a 20-day average shifted by one session and uses the current day's return.
- Volatility uses the current rolling 10-day return variability and a 60-day baseline shifted by one session. Gap absorption uses the previous close, current open, and current close. These values are available after the current session; `decision.py`'s signal is acted on at the following session's open by `run_backtest`.
- The tests verify factor outputs are stable when later rows are appended, that changing post-cutoff OHLC values cannot change training metrics/comparisons, and that entries/exits use the previous session's signal.
- The stop-loss simulation uses the current day's low to decide whether the stop was touched, as an OHLC-bar convention. `run_backtest` also closes an open position at the last row's close; that endpoint liquidation is an existing backtest convention and was not changed.
- Monthly target attainment in the dashboard is based on whether any observed end-of-day equity in the month reaches the configured target relative to the month's starting equity. The monthly chart itself shows end-of-month return.
- Results from 2025-12-01 onward had already been seen once. The holdout is marked contaminated, shown separately in the dashboard only, and excluded from factor comparisons and selection; no holdout numbers are reproduced in this report.
## Holdout (2025-12-01 to 2026-12-01)
Seen once before this report; no factors or thresholds were chosen from it.

| | Strategy | Buy and hold |
|---|---:|---:|
| Return | -4.04% | -21.53% |
| Max drawdown | -7.19% | -39.99% |
| Trades | 18 | 1 |
| Win rate | 38.89% | n/a |
| Net profit | -₹4,036.88 | -₹21,282.51 |

Monthly holdout results are charted in report.html.