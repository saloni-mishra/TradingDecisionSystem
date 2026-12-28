import pandas as pd

from backtest import (
    CAPITAL,
    MAX_LOSS,
    MONTH_TARGET,
    buy_and_hold,
    buy_and_hold_equity,
    run_backtest,
)
from decision import generate_decisions
from factors.gap_absorption import calculate_gap_absorption
from factors.momentum import calculate_momentum
from factors.trend import calculate_trend
from factors.volatility import calculate_volatility
from factors.volume import calculate_volume


TRAINING_CUTOFF = pd.Timestamp("2025-12-01")
VARIANTS = ("RSI-14", "MACD", "EMA 20/50")


def filter_training_data(data):
    data = data.copy()
    data["Date"] = pd.to_datetime(data["Date"])
    return (
        data.loc[data["Date"] < TRAINING_CUTOFF]
        .sort_values("Date")
        .reset_index(drop=True)
    )


def calculate_rsi(close, period=14):
    change = close.diff()
    average_gain = change.clip(lower=0).ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period,
    ).mean()
    average_loss = -change.clip(upper=0).ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period,
    ).mean()
    relative_strength = average_gain / average_loss
    rsi = 100 - 100 / (1 + relative_strength)
    return rsi.mask((average_gain == 0) & (average_loss == 0), 50)


def calculate_macd(close):
    fast = close.ewm(span=12, adjust=False, min_periods=12).mean()
    slow = close.ewm(span=26, adjust=False, min_periods=26).mean()
    line = fast - slow
    signal = line.ewm(span=9, adjust=False, min_periods=9).mean()
    return line, signal


def calculate_ema_crossover(close):
    ema_20 = close.ewm(span=20, adjust=False, min_periods=20).mean()
    ema_50 = close.ewm(span=50, adjust=False, min_periods=50).mean()
    return ema_20 - ema_50


def direction_score(values):
    score = values.gt(0).astype(int) - values.lt(0).astype(int)
    return score.where(values.notna(), 0).astype(int)


def calculate_training_factors(data):
    data = filter_training_data(data)
    data = calculate_trend(data)
    data = calculate_momentum(data)
    data = calculate_volume(data)
    data = calculate_volatility(data)
    data = calculate_gap_absorption(data)
    return generate_decisions(data)


def replace_factor(data, variant):
    modified = data.copy()

    if variant == "RSI-14":
        modified["RSI_14"] = calculate_rsi(modified["Close"], period=14)
        modified["f_momentum"] = direction_score(modified["RSI_14"] - 50)
    elif variant == "MACD":
        line, signal = calculate_macd(modified["Close"])
        modified["MACD"] = line
        modified["MACD_signal"] = signal
        modified["f_momentum"] = direction_score(line - signal)
    elif variant == "EMA 20/50":
        modified["EMA_20_minus_EMA_50"] = calculate_ema_crossover(
            modified["Close"]
        )
        modified["f_trend"] = direction_score(
            modified["EMA_20_minus_EMA_50"]
        )
    else:
        raise ValueError(f"Unknown factor variant: {variant}")

    return generate_decisions(modified)


def max_drawdown_pct(equity, initial_capital=CAPITAL):
    values = pd.Series(
        [initial_capital] + pd.Series(equity, dtype=float).tolist(),
        dtype=float,
    )
    drawdown = values / values.cummax() - 1
    return float(drawdown.min() * 100)


def performance_stats(data):
    trades, equity = run_backtest(data, return_equity=True)
    final_equity = float(equity.iloc[-1]) if not equity.empty else CAPITAL
    win_count = int((trades["Profit"] > 0).sum()) if not trades.empty else 0
    win_rate = win_count / len(trades) * 100 if not trades.empty else 0.0
    return {
        "trades": len(trades),
        "return_pct": (final_equity / CAPITAL - 1) * 100,
        "max_drawdown_pct": max_drawdown_pct(equity),
        "win_rate_pct": win_rate,
        "net_profit": final_equity - CAPITAL,
    }


def run_comparisons(data):
    scenarios = {"Baseline": data}
    scenarios.update({
        variant: replace_factor(data, variant)
        for variant in VARIANTS
    })

    results = {}
    for name, scenario_data in scenarios.items():
        results[name] = {
            "overall": performance_stats(scenario_data),
            "years": {},
        }
        years = scenario_data["Date"].dt.year
        for year in sorted(years.unique()):
            year_data = scenario_data.loc[years == year].copy()
            results[name]["years"][int(year)] = performance_stats(year_data)

    return results


def monthly_results(data):
    _, equity = run_backtest(data, return_equity=True)
    if data.empty:
        return []

    daily_equity = pd.Series(
        [CAPITAL] + equity.astype(float).tolist(),
        index=pd.to_datetime(data["Date"]),
        name="Equity",
    )
    monthly = daily_equity.groupby(daily_equity.index.to_period("M"))
    rows = []
    month_start = CAPITAL

    for month, values in monthly:
        ending_equity = float(values.iloc[-1])
        highest_equity = float(values.max())
        profit = ending_equity - month_start
        rows.append({
            "month": str(month),
            "start_equity": month_start,
            "end_equity": ending_equity,
            "profit": profit,
            "return_pct": profit / month_start * 100,
            "target_hit": highest_equity >= month_start * (1 + MONTH_TARGET),
        })
        month_start = ending_equity

    return rows


def build_training_report(data):
    trades, equity = run_backtest(data, return_equity=True)
    daily_equity = pd.Series(
        [CAPITAL] + equity.astype(float).tolist(),
        index=pd.to_datetime(data["Date"]),
        name="Equity",
    )
    benchmark = buy_and_hold(data)
    benchmark_equity = buy_and_hold_equity(data)
    return {
        "trades": trades,
        "equity": daily_equity,
        "stats": performance_stats(data),
        "monthly": monthly_results(data),
        "benchmark": benchmark,
        "benchmark_max_drawdown_pct": max_drawdown_pct(benchmark_equity),
        "loss_limit_hit": bool(
            (daily_equity <= CAPITAL * (1 - MAX_LOSS)).any()
        ),
    }


def print_comparisons(results):
    print("\nTRAINING RESULTS (each run starts with fresh capital)")
    print(f"{'Scenario':<14} {'Trades':>7} {'Return %':>10} {'Max DD %':>10}")
    for name, result in results.items():
        stats = result["overall"]
        print(
            f"{name:<14} {stats['trades']:>7} "
            f"{stats['return_pct']:>10.2f} {stats['max_drawdown_pct']:>10.2f}"
        )

    print("\nYEAR-BY-YEAR RESULTS (each calendar year starts with fresh capital)")
    print(f"{'Year':<7} {'Scenario':<14} {'Trades':>7} {'Return %':>10} {'Max DD %':>10}")
    for name, result in results.items():
        for year, stats in result["years"].items():
            print(
                f"{year:<7} {name:<14} {stats['trades']:>7} "
                f"{stats['return_pct']:>10.2f} {stats['max_drawdown_pct']:>10.2f}"
            )


def print_training_report(data, report):
    stats = report["stats"]
    benchmark = report["benchmark"]
    print("\nBASELINE TRAINING BACKTEST")
    print(f"Training rows: {len(data)}")
    if not data.empty:
        print(
            f"Training dates: {data['Date'].min().date()} to "
            f"{data['Date'].max().date()}"
        )
    print(f"Trades: {stats['trades']}")
    print(f"Win rate: {stats['win_rate_pct']:.2f}%")
    print(f"Net profit: {stats['net_profit']:.2f}")
    print(f"Return: {stats['return_pct']:.2f}%")
    print(f"Maximum drawdown: {stats['max_drawdown_pct']:.2f}%")
    print(
        f"Monthly target ({MONTH_TARGET:.0%}) reached: "
        f"{sum(row['target_hit'] for row in report['monthly'])}/"
        f"{len(report['monthly'])} months"
    )
    print(
        f"Capital loss limit ({MAX_LOSS:.0%} below initial capital) hit: "
        f"{'yes' if report['loss_limit_hit'] else 'no'}"
    )
    print("\nMONTHLY BASELINE PROFIT (end-of-month equity change, mark-to-market)")
    print(f"{'Month':<10} {'Profit':>12} {'Return %':>10} {'2% target':>11}")
    for row in report["monthly"]:
        print(
            f"{row['month']:<10} {row['profit']:>12.2f} "
            f"{row['return_pct']:>10.2f} "
            f"{'hit' if row['target_hit'] else 'not hit':>11}"
        )

    print("\nBUY-AND-HOLD BENCHMARK (existing backtest convention)")
    print(f"Trades: 1")
    print(f"Profit: {benchmark['Profit']:.2f}")
    print(f"Return: {benchmark['Return %']:.2f}%")
    print(
        "Maximum drawdown (marked equity; excludes exit cost): "
        f"{report['benchmark_max_drawdown_pct']:.2f}%"
    )


def main():
    raw_data = pd.read_csv("data/INFY_clean.csv")
    data = calculate_training_factors(raw_data)
    print("Only rows dated before 2025-12-01 are used for indicators and tests.")
    print_comparisons(run_comparisons(data))
    print_training_report(data, build_training_report(data))


if __name__ == "__main__":
    main()