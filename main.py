
import pandas as pd
from factors.trend import calculate_trend
from factors.momentum import calculate_momentum
from factors.volume import calculate_volume
from factors.volatility import calculate_volatility
from factors.gap_absorption import calculate_gap_absorption
from decision import generate_decisions
from backtest import split_data, run_backtest, buy_and_hold, CAPITAL,buy_and_hold_equity
data = pd.read_csv("data/INFY_clean.csv")
data = calculate_trend(data)
data = calculate_momentum(data)
data = calculate_volume(data)
data = calculate_volatility(data)
data = calculate_gap_absorption(data)
data = generate_decisions(data)
print("\nLATEST FACTOR VALUES")
print(data[
    ["Date", "Close", "f_trend", "f_momentum", "f_volume", "f_volatility", "f_gap"]
].tail(10))
print("\nTREND SCORE COUNTS")
print(data["f_trend"].value_counts().sort_index())
print("\nMOMENTUM SCORE COUNTS")
print(data["f_momentum"].value_counts().sort_index())
print("\nVOLUME SCORE COUNTS")
print(data["f_volume"].value_counts().sort_index())
print("\nVOLATILITY SCORE COUNTS")
print(data["f_volatility"].value_counts().sort_index())
print("\nGAP ABSORPTION SCORE COUNTS")
print(data["f_gap"].value_counts().sort_index())
print("\nMISSING VALUES")
print("SMA-50:", data["SMA_50"].isna().sum())
print("20-day return:", data["return_20"].isna().sum())
print("20-day average volume:", data["avg_volume_20"].isna().sum())
print("10-day volatility:", data["volatility_10"].isna().sum())
print("60-day volatility baseline:", data["volatility_baseline"].isna().sum())
print("\nAll five factors calculated successfully!")
print("\nLATEST TRADING DECISIONS")
print(data[
    ["Date", "Close", "total_score", "signal"]
].tail(15))
print("\nSIGNAL COUNTS")
print(data["signal"].value_counts())
train_data, test_data = split_data(data)
print("\n========== FACTOR REMOVAL TEST ==========")

factors = [
    "f_trend",
    "f_momentum",
    "f_volume",
    "f_volatility",
    "f_gap"
]

for factor in factors:
    modified_data = train_data.copy()

    modified_data[factor] = 0

    modified_data = generate_decisions(modified_data)

    trades, equity = run_backtest(
        modified_data,
        return_equity=True
    )

    final_return = (equity.iloc[-1] / CAPITAL - 1) * 100

    peak = equity.cummax()
    drawdown = ((equity - peak) / peak) * 100

    print("\nRemoved:", factor)
    print("Trades:", len(trades))
    print("Return:", round(final_return, 2), "%")
    print("Maximum drawdown:", round(drawdown.min(), 2), "%")
train_trades, train_equity = run_backtest(
    train_data,
    return_equity=True
)

print("\nTRAINING BACKTEST RESULTS")

print("\nTRADE HISTORY")
print(train_trades)

if not train_trades.empty:
    print("\nTotal trades:", len(train_trades))
    print("Winning trades:", (train_trades["Profit"] > 0).sum())
    print("Losing trades:", (train_trades["Profit"] < 0).sum())
    print("Win rate:", round(
        (train_trades["Profit"] > 0).mean() * 100, 2
    ), "%")
    print("Total profit:", round(train_trades["Profit"].sum(), 2))
    print("Final equity:", round(train_equity.iloc[-1], 2))
else:
    print("No trades generated.")


running_peak = train_equity.cummax()

drawdown = (
    (train_equity - running_peak) / running_peak
) * 100

max_drawdown = drawdown.min()
benchmark = buy_and_hold(train_data)

print("\nBUY AND HOLD BENCHMARK")
for key, value in benchmark.items():
    print(f"{key}: {value}")

print("\nSTRATEGY VS BENCHMARK")
print("Strategy return:",
      round((train_equity.iloc[-1] / CAPITAL - 1) * 100, 2), "%")
print("Buy and hold return:", benchmark["Return %"], "%")
benchmark_equity = buy_and_hold_equity(train_data)

benchmark_peak = benchmark_equity.cummax()

benchmark_drawdown = (
    (benchmark_equity - benchmark_peak) / benchmark_peak
) * 100

print("\nBENCHMARK RISK")
print(
    "Buy-and-hold maximum drawdown:",
    round(benchmark_drawdown.min(), 2),
    "%"
)
print("\n========== HOLDOUT TEST ==========")

test_trades, test_equity = run_backtest(
    test_data,
    return_equity=True
)

print("Number of trades:", len(test_trades))

if len(test_trades) > 0:
    wins = (test_trades["Profit"] > 0).sum()
    print("Winning trades:", wins)
    print("Losing trades:", len(test_trades) - wins)
    print("Win rate:", round(wins / len(test_trades) * 100, 2), "%")
    print("Total profit:", round(test_trades["Profit"].sum(), 2))

print("Final equity:", round(test_equity.iloc[-1], 2))

test_peak = test_equity.cummax()
test_drawdown = (test_equity - test_peak) / test_peak * 100

print("Maximum drawdown:", round(test_drawdown.min(), 2), "%")
test_benchmark = buy_and_hold(test_data)

print("\nHOLDOUT BUY AND HOLD")
print("Return:", test_benchmark["Return %"], "%")
print("Profit:", test_benchmark["Profit"])
test_benchmark_equity = buy_and_hold_equity(test_data)

test_benchmark_peak = test_benchmark_equity.cummax()

test_benchmark_drawdown = (
    (test_benchmark_equity - test_benchmark_peak)
    / test_benchmark_peak
) * 100

print(
    "Holdout buy-and-hold maximum drawdown:",
    round(test_benchmark_drawdown.min(), 2),
    "%"
)
if not train_trades.empty:
   print("\nRISK AND PERFORMANCE METRICS")
   print("Maximum drawdown:", round(max_drawdown, 2), "%")

   print("Average winning trade:",
      round(train_trades.loc[
          train_trades["Profit"] > 0, "Profit %"
      ].mean(), 2), "%")

   print("Average losing trade:",
      round(train_trades.loc[
          train_trades["Profit"] < 0, "Profit %"
      ].mean(), 2), "%")

   print("Best trade:",
      round(train_trades["Profit %"].max(), 2), "%")

   print("Worst trade:",
      round(train_trades["Profit %"].min(), 2), "%")