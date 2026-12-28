"""Build the interactive report with: python dashboard.py"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

from backtest import (
    CAPITAL,
    MONTH_TARGET,
    buy_and_hold,
    buy_and_hold_equity,
    run_backtest,
)
from compare_factors import calculate_macd, calculate_rsi
from decision import generate_decisions
from factors.gap_absorption import calculate_gap_absorption
from factors.momentum import calculate_momentum
from factors.trend import calculate_trend
from factors.volatility import calculate_volatility
from factors.volume import calculate_volume


DATA_PATH = Path("data/INFY_clean.csv")
REPORT_PATH = Path("report.html")
COMPARISON_PATH = Path("factor_comparison.csv")
TRAINING_CUTOFF = pd.Timestamp("2025-12-01")
NAMES = {
    "f_trend": "Trend",
    "f_momentum": "Momentum",
    "f_volume": "Volume",
    "f_volatility": "Volatility",
    "f_gap": "Gap absorption",
}
FACTOR_STEPS = (
    calculate_trend,
    calculate_momentum,
    calculate_volume,
    calculate_volatility,
    calculate_gap_absorption,
    generate_decisions,
)


def calculate_factors(raw_data):
    data = raw_data.copy()
    data["Date"] = pd.to_datetime(data["Date"])
    if not data["Date"].is_monotonic_increasing:
        raise ValueError("Input dates must be in chronological order.")
    for step in FACTOR_STEPS:
        data = step(data)
    return data.reset_index(drop=True)


def split_periods(data):
    training = data.loc[data["Date"] < TRAINING_CUTOFF].copy()
    holdout = data.loc[data["Date"] >= TRAINING_CUTOFF].copy()
    return training.reset_index(drop=True), holdout.reset_index(drop=True)


def signed_score(values):
    score = pd.Series(0, index=values.index, dtype=int)
    score.loc[values > 0] = 1
    score.loc[values < 0] = -1
    return score


def volume_score(volume, daily_return, window):
    active = volume > volume.rolling(window).mean()
    return (
        (active & (daily_return > 0)).astype(int)
        - (active & (daily_return < 0)).astype(int)
    )


def volatility_score(daily_return, window):
    return -(
        daily_return.rolling(window).std()
        > daily_return.rolling(60).std()
    ).astype(int)


def gap_score(opened, close, threshold):
    previous_close = close.shift(1)
    up = (opened < previous_close * (1 - threshold)) & (close > opened)
    down = (opened > previous_close * (1 + threshold)) & (close < opened)
    return up.astype(int) - down.astype(int)


def factor_variants(training):
    training = training.loc[training["Date"] < TRAINING_CUTOFF].copy()
    close = training["Close"]
    opened = training["Open"]
    volume = training["Volume"]
    daily_return = close.pct_change()
    ema_20 = close.ewm(span=20, adjust=False).mean()
    ema_50 = close.ewm(span=50, adjust=False).mean()
    macd, macd_signal = calculate_macd(close)

    return {
        "f_trend": {
            "Close vs SMA-20": signed_score(
                close - close.rolling(20).mean()
            ),
            "Close vs EMA-50": signed_score(close - ema_50),
            "EMA-20 vs EMA-50": signed_score(ema_20 - ema_50),
        },
        "f_momentum": {
            "10-day return": signed_score(close.pct_change(10)),
            "60-day return": signed_score(close.pct_change(60)),
            "RSI-14 above 50": signed_score(calculate_rsi(close) - 50),
            "MACD above signal": signed_score(macd - macd_signal),
        },
        "f_volume": {
            "10-day average": volume_score(volume, daily_return, 10),
            "50-day average": volume_score(volume, daily_return, 50),
        },
        "f_volatility": {
            "5 vs 60 days": volatility_score(daily_return, 5),
            "20 vs 60 days": volatility_score(daily_return, 20),
        },
        "f_gap": {
            "gap over 0.25%": gap_score(opened, close, 0.0025),
            "gap over 1%": gap_score(opened, close, 0.01),
        },
    }


def performance_result(part):
    trades, equity = run_backtest(part, return_equity=True)
    final_equity = float(equity.iloc[-1]) if not equity.empty else CAPITAL
    drawdown = equity / equity.cummax() - 1 if not equity.empty else equity
    win_rate = (
        (trades["Profit"] > 0).mean() * 100
        if not trades.empty
        else 0.0
    )
    stats = {
        "Return %": round((final_equity / CAPITAL - 1) * 100, 2),
        "Max drawdown %": round(float(drawdown.min() * 100), 2)
        if not drawdown.empty
        else 0.0,
        "Trades": len(trades),
        "Win rate %": round(float(win_rate), 2),
        "Net profit": round(final_equity - CAPITAL, 2),
    }
    return trades, equity, drawdown * 100, stats


def build_comparison(training):
    training = training.loc[training["Date"] < TRAINING_CUTOFF].copy()
    rows = []
    _, _, _, stats = performance_result(training)
    rows.append({"Factor": "-", "Version": "Current system", **stats})

    for column, versions in factor_variants(training).items():
        for label, values in versions.items():
            modified = training.copy()
            modified[column] = values
            modified = generate_decisions(modified)
            _, _, _, stats = performance_result(modified)
            rows.append({"Factor": NAMES[column], "Version": label, **stats})

        modified = training.copy()
        modified[column] = 0
        modified = generate_decisions(modified)
        _, _, _, stats = performance_result(modified)
        rows.append({"Factor": NAMES[column], "Version": "removed", **stats})

    return pd.DataFrame(rows)


def monthly_results(part, equity):
    if part.empty:
        return []

    dates = [part["Date"].iloc[0], *equity.index.tolist()]
    values = [CAPITAL, *equity.astype(float).tolist()]
    daily_equity = pd.Series(values, index=pd.to_datetime(dates))
    monthly = daily_equity.groupby(daily_equity.index.to_period("M"))
    rows = []
    month_start = CAPITAL

    for month, month_values in monthly:
        ending_equity = float(month_values.iloc[-1])
        rows.append({
            "month": str(month),
            "profit": ending_equity - month_start,
            "return_pct": (ending_equity / month_start - 1) * 100,
            "target_hit": bool(
                (month_values >= month_start * (1 + MONTH_TARGET)).any()
            ),
        })
        month_start = ending_equity

    return rows


def signal_explanation(data, event_date):
    event_date = pd.Timestamp(event_date)
    previous = data.loc[data["Date"] < event_date]
    if previous.empty:
        return "No previous-session signal available."

    row = previous.iloc[-1]
    scores = "<br>".join(
        f"{NAMES[column]}: {int(row[column]):+d}" for column in NAMES
    )
    return (
        f"Previous signal date: {row['Date']:%Y-%m-%d}"
        f"<br>Signal: {row['signal']}"
        f"<br>Total score: {row['total_score']}"
        f"<br>{scores}"
    )


def tip(word, meaning):
    return (
        f'<span class="tip" tabindex="0">{word}'
        f"<span>{meaning}</span></span>"
    )


def chart(figure, title, y_title):
    figure.update_layout(
        title=title,
        yaxis_title=y_title,
        template="plotly_white",
        hovermode="closest",
        height=420,
    )
    return figure.to_html(full_html=False, include_plotlyjs=False)


def line(series, name):
    return go.Scatter(
        x=series.index,
        y=series.round(2),
        name=name,
        mode="lines",
    )


def period_section(part, all_data, title):
    trades, equity, drawdown, stats = performance_result(part)
    monthly = monthly_results(part, equity)
    if part.empty:
        hold = pd.Series(dtype=float)
        benchmark = None
        hold_drawdown = hold
        plotted_equity = hold
    else:
        benchmark = buy_and_hold(part)
        hold = buy_and_hold_equity(part)
        hold_drawdown = (hold / hold.cummax() - 1) * 100
        plotted_equity = pd.Series(
            [CAPITAL, *equity.astype(float).tolist()],
            index=pd.to_datetime([part["Date"].iloc[0], *equity.index.tolist()]),
            name="Strategy equity",
        )

    cards = "".join(
        f"<div class='card'><small>{name}</small><b>{value}</b></div>"
        for name, value in stats.items()
    )
    if benchmark is not None:
        cards += (
            "<div class='card'><small>Buy-and-hold return %</small>"
            f"<b>{benchmark['Return %']:.2f}</b></div>"
            "<div class='card'><small>Buy-and-hold profit</small>"
            f"<b>{benchmark['Profit']:.2f}</b></div>"
            "<div class='card'><small>Buy-and-hold max drawdown %</small>"
            f"<b>{hold_drawdown.min():.2f}</b></div>"
        )
    else:
        cards += "<div class='card'><small>Buy-and-hold</small><b>No rows</b></div>"

    price = go.Figure(
        go.Scatter(x=part["Date"], y=part["Close"], name="INFY close")
    )
    for side, symbol, color in (
        ("Entry", "triangle-up", "green"),
        ("Exit", "triangle-down", "red"),
    ):
        if trades.empty:
            continue
        notes = [signal_explanation(all_data, date) for date in trades[f"{side} Date"]]
        if side == "Exit":
            notes = [
                f"Exit reason: {reason}<br>{note}"
                for reason, note in zip(trades["Exit Reason"], notes)
            ]
        price.add_scatter(
            x=trades[f"{side} Date"],
            y=trades[f"{side} Price"],
            mode="markers",
            name=side,
            text=notes,
            marker=dict(symbol=symbol, size=11, color=color),
            hovertemplate=(
                "%{x|%d %b %Y}<br>₹%{y:.2f}<br>%{text}<extra></extra>"
            ),
        )

    monthly_returns = pd.Series(
        [row["return_pct"] for row in monthly],
        index=[row["month"] for row in monthly],
    )
    bars = go.Figure(
        go.Bar(x=monthly_returns.index, y=monthly_returns.round(2))
    )
    bars.add_hline(
        y=MONTH_TARGET * 100,
        line_dash="dash",
        annotation_text=f"{MONTH_TARGET:.0%} target",
    )
    target_months = sum(row["target_hit"] for row in monthly)

    return (
        f"<h2>{title}</h2><div class='cards'>{cards}</div>"
        + chart(
            go.Figure([
                line(plotted_equity, "Five factors"),
                line(hold, "Buy and hold"),
            ]),
            "Account value",
            "₹",
        )
        + chart(
            go.Figure([
                line(drawdown, "Five factors"),
                line(hold_drawdown, "Buy and hold"),
            ]),
            "Fall from the previous observed peak",
            "%",
        )
        + chart(price, "Trades (hover a triangle for the prior signal)", "₹")
        + chart(
            bars,
            f"Monthly account return ({target_months} of {len(monthly)} reached the target)",
            "%",
        )
    )


def build_dashboard(raw_data):
    data = calculate_factors(raw_data)
    training, holdout = split_periods(data)
    comparison = build_comparison(training)

    score_counts = go.Figure()
    for score, color in ((1, "seagreen"), (0, "silver"), (-1, "indianred")):
        score_counts.add_bar(
            x=list(NAMES.values()),
            y=[int((training[column] == score).sum()) for column in NAMES],
            name=f"score {score:+d}",
            marker_color=color,
        )

    terms = [
        ("Trend", "Close above or below the 50-day simple moving average."),
        ("Momentum", "The 20-day percentage change in closing price."),
        ("Volume", "Volume compared with a prior 20-day average and the day's return."),
        ("Volatility", "Annualized 10-day volatility versus a lagged 60-day baseline."),
        ("Gap absorption", "A 0.5% opening gap that reverses direction by the close."),
        ("Drawdown", "Fall from the highest observed account equity in that period."),
        ("Win rate", "The share of completed trades that made money."),
        ("Buy and hold", "One purchase held through the period, using existing costs."),
        ("Stop loss", "The existing simulator exits if the daily low reaches its stop."),
        ("Holdout", "The period beginning 2025-12-01; it was seen once previously."),
        ("SMA / EMA", "Moving averages; EMA gives recent observations more weight."),
        ("RSI / MACD", "Common indicators used here as alternative factor versions."),
    ]
    flow = " → ".join(tip(word, meaning) for word, meaning in [
        ("Price data", "Daily INFY prices from the supplied CSV."),
        ("Five factors", "Each factor contributes its existing signed score."),
        ("Total score", "The five factor scores are added together."),
        ("Decision", "The existing rules buy at 2 or more and exit at 0 or less."),
        ("Risk rules", "The existing position sizing, stop, target, and loss halt."),
        ("Backtest", "Signals are executed at the next session's open with costs."),
    ])
    style = """body{font-family:system-ui;max-width:1100px;margin:auto;padding:20px}
.cards{display:flex;flex-wrap:wrap;gap:8px}.card{border:1px solid #ddd;border-radius:8px;padding:10px}
.card small{display:block;color:#666}.card b{font-size:20px}
table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:5px 10px}
.tip{position:relative;border-bottom:2px dotted #36c;cursor:help;margin-right:6px}
.tip>span{display:none;position:absolute;left:0;top:1.6em;width:250px;background:#222;color:#fff;
padding:8px;border-radius:6px;z-index:9;font-size:14px}.tip:hover>span,.tip:focus>span{display:block}
.notice{padding:10px;border-left:4px solid #c80;background:#fff8e8}"""
    page = (
        f"<meta charset='utf-8'><style>{style}</style>"
        f"<script>{get_plotlyjs()}</script>"
        "<h1>Five-factor trading decision system: INFY</h1>"
        "<p>Historical simulation only. Not investment advice.</p>"
        f"<h3>How it works (hover the dotted words)</h3><p>{flow}</p>"
        f"<p>{' '.join(tip(word, meaning) for word, meaning in terms)}</p>"
        "<p class='notice'><strong>Holdout notice:</strong> results from "
        "2025-12-01 onward were seen once previously. The holdout is shown "
        "separately for transparency and is not used in factor comparisons or "
        "selection.</p>"
        + period_section(training, data, "Training period")
        + period_section(holdout, data, "Holdout period (contaminated)")
        + "<h2>Factor-version comparison</h2>"
        "<p>Every version and factor removal is evaluated on training data only. "
        "One factor changes at a time; the existing decisions, costs, and "
        "backtest rules are kept.</p>"
        + comparison.to_html(index=False)
        + chart(
            score_counts.update_layout(barmode="stack"),
            "Training factor score counts",
            "days",
        )
        + "<p>Trade drawdown follows main.py's observed-equity peak convention "
        "and does not insert starting capital as a separate peak. Monthly "
        "targets are marked when any observed end-of-day equity in the month "
        "reaches the configured threshold.</p>"
    )
    return page, comparison, data, training, holdout


def generate_report(
    data_path=DATA_PATH,
    report_path=REPORT_PATH,
    comparison_path=COMPARISON_PATH,
):
    raw_data = pd.read_csv(data_path)
    page, comparison, data, training, holdout = build_dashboard(raw_data)
    Path(report_path).write_text(page, encoding="utf-8")
    if comparison_path is not None:
        comparison.to_csv(comparison_path, index=False)
    return comparison, data, training, holdout


def main():
    comparison, data, training, holdout = generate_report()
    print(f"Training data: {training['Date'].min().date()} to "
          f"{training['Date'].max().date()}, {len(training)} rows")
    if not holdout.empty:
        print(f"Holdout data: {holdout['Date'].min().date()} to "
              f"{holdout['Date'].max().date()}, {len(holdout)} rows")
    print(comparison.to_string(index=False))
    print(f"\nSaved {REPORT_PATH} and {COMPARISON_PATH}")


if __name__ == "__main__":
    main()
