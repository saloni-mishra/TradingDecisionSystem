# 5-Factor Trading Decision System

A rule-based system that decides whether to **buy, exit or stay out** of Infosys (INFY, NSE),
using five factors on daily data, and tests those decisions on past prices.

> Historical simulation only. No real money. Not investment advice.

## Results

| Period | Strategy return | Buy and hold | Strategy max drawdown | Buy and hold max drawdown |
|---|---:|---:|---:|---:|
| Training (Dec 2023 to Nov 2025) | +1.22% | +13.17% | -6.24% | -29.89% |
| Holdout (Dec 2025 to Dec 2026) | -4.04% | -21.53% | -7.19% | -39.99% |

The strategy lagged buy and hold in training and lost money in the holdout. It usually has only
part of the account invested, so a smaller drawdown is not proof of skill. The holdout had been
seen once before the final report; no factors or thresholds were chosen from it.

![Report overview](docs/images/overview.png)

## How it works

```mermaid
flowchart LR
    A[Daily INFY data] --> B[Five factors]
    B --> C[Total score]
    C -->|2 or more| D[Buy]
    C -->|0 or less| E[Exit]
    C -->|otherwise| F[Hold or stay out]
    D --> G[Trade at next day's open]
    E --> G
    G --> H[Backtest with costs and risk rules]
```

| Factor | Rule | Score |
|---|---|---|
| Trend | Close compared with its 50-day average | +1 / -1 |
| Momentum | 20-day return | +1 / -1 |
| Volume | Above-average volume on an up or down day | +1 / -1 / 0 |
| Volatility | Recent 10-day swings larger than usual | -1 / 0 |
| Gap absorption (our own) | An opening gap reversed during the day | +1 / -1 / 0 |

Until every indicator has enough history, the day is marked NOT_READY and no decision is made.

**Risk rules:** 0.15% cost per side, 5% stop loss, 2% planned risk per trade (half size when
volatile), no new trades after a 2% month, and a halt after a 10% loss of starting capital.

![Trades on the price chart](docs/images/trades.png)

## Project structure

```text
TradingDecisionSystem/
├── data/                  INFY.csv (raw), INFY_clean.csv (used)
├── factors/               one file per factor
├── docs/images/           screenshots for this README
├── download_data.py       fetches data from Yahoo Finance
├── check_data.py          checks and cleans the data
├── decision.py            combines scores into signals
├── backtest.py            simulates trades, costs and risk rules
├── main.py                runs the system and prints results
├── dashboard.py           builds the interactive report.html
├── compare_factors.py     compares alternative indicators
├── test_*.py              tests
├── BACKTEST_REPORT.md
├── SUMMARY.md
├── factor_analysis.md
└── requirements.txt
```

## Setup (Windows PowerShell)

Needs Python 3.10 or newer.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is blocked, use `.\.venv\Scripts\python.exe` in place of `python`.

## Run

```powershell
python main.py                 # results in the terminal (includes the holdout)
python dashboard.py            # creates report.html and factor_comparison.csv
python compare_factors.py      # training-only indicator comparison
python -m unittest -v test_dashboard.py test_compare_factors.py
```
The cleaned data is included, so no download is needed. Source: Yahoo Finance via yfinance, for educational use. check_data.py rewrites data/INFY_clean.csv from data/INFY.csv, so it is not needed to run the project.

![Holdout results](docs/images/holdout.png)

## Factor comparison

Each row changes or removes one factor, on training data only. Some versions scored higher, but
with few trades this may be chance, so the original five were kept.

![Factor comparison](docs/images/comparison.png)

## More

- [Backtest report](BACKTEST_REPORT.md)
- [Summary, limits and AI log](SUMMARY.md)
- [Factor removal analysis](factor_analysis.md)
