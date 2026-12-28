
import pandas as pd
CAPITAL = 100_000
COST = 0.0015
STOP = 0.05
RISK = 0.02
MAX_LOSS = 0.10
MONTH_TARGET = 0.02
def split_data(data):
    data = data.copy()
    data["Date"] = pd.to_datetime(data["Date"])
    train_data = data[data["Date"] < "2025-12-01"].copy()
    test_data = data[data["Date"] >= "2025-12-01"].copy()
    for name, part in [
        ("TRAINING DATA", train_data),
        ("HOLDOUT TEST DATA", test_data)
    ]:
        print(
            f"{name}: {part['Date'].min().date()} to "
            f"{part['Date'].max().date()}, {len(part)} rows"
        )
    return train_data, test_data
def run_backtest(data, return_equity=False):
    data = data.copy().reset_index(drop=True)
    cash = CAPITAL
    shares = 0
    equity = CAPITAL

    current_month = None
    month_start = CAPITAL
    target_hit = False
    halted = False

    trades = []
    curve = []
    trade = {}

    def close_trade(date, price, reason):
        nonlocal cash, shares

        received = shares * price * (1 - COST)
        paid = shares * trade["Entry Price"] * (1 + COST)

        cash += received

        trades.append({
            **trade,
            "Exit Date": date,
            "Exit Price": price,
            "Profit": received - paid,
            "Profit %": (received - paid) / paid * 100,
            "Exit Reason": reason
        })

        shares = 0

    for i in range(1, len(data)):

        prev = data.iloc[i - 1]
        today = data.iloc[i]

        month_key = (today["Date"].year, today["Date"].month)

        if month_key != current_month:
            current_month = month_key
            month_start = equity
            target_hit = False

        if shares > 0:

            if halted:
                close_trade(today["Date"], today["Open"], "loss limit")

            elif prev["signal"] == "EXIT":
                close_trade(today["Date"], today["Open"], "exit signal")

        elif not halted and not target_hit and prev["signal"] == "BUY":


            position_value = equity * RISK / STOP

            if prev["f_volatility"] == -1:
                position_value /= 2


            shares_to_buy = int(
                min(position_value, cash / (1 + COST)) // today["Open"]
            )

            if shares_to_buy > 0:

                shares = shares_to_buy

                cash -= shares * today["Open"] * (1 + COST)

                trade = {
                    "Entry Date": today["Date"],
                    "Entry Price": today["Open"],
                    "Shares": shares,
                    "Entry Reason": "BUY signal"
                }


        if shares > 0:

            stop_price = trade["Entry Price"] * (1 - STOP)

            if today["Low"] <= stop_price:

                exit_price = min(today["Open"], stop_price)

                close_trade(
                    today["Date"],
                    exit_price,
                    "stop loss"
                )


        if shares > 0 and i == len(data) - 1:

            close_trade(
                today["Date"],
                today["Close"],
                "end of data"
            )


        equity = cash + shares * today["Close"]

        curve.append((today["Date"], equity))

        if equity >= month_start * (1 + MONTH_TARGET):
            target_hit = True

        if equity <= CAPITAL * (1 - MAX_LOSS):
            halted = True

    trades_data = pd.DataFrame(trades)

    if return_equity:
        equity_curve = pd.Series(
            [value for date, value in curve],
            index=[date for date, value in curve],
            name="Equity"
        )
        return trades_data, equity_curve
    return trades_data

def buy_and_hold(data):

    data = data.copy().reset_index(drop=True)

    starting_price = data.iloc[0]["Open"]
    ending_price = data.iloc[-1]["Close"]

    shares = int(
        CAPITAL / (starting_price * (1 + COST))
    )

    amount_invested = shares * starting_price * (1 + COST)

    final_value = shares * ending_price * (1 - COST)

    profit = final_value - amount_invested

    return {
        "Shares": shares,
        "Entry Price": starting_price,
        "Exit Price": ending_price,
        "Final Value": round(final_value, 2),
        "Profit": round(profit, 2),
        "Return %": round(profit / amount_invested * 100, 2)
    }

def buy_and_hold_equity(data):

    data = data.copy().reset_index(drop=True)

    starting_price = data.iloc[0]["Open"]

    shares = int(
        CAPITAL / (starting_price * (1 + COST))
    )

    cash = CAPITAL - shares * starting_price * (1 + COST)

    equity_values = []

    for i in range(len(data)):
        equity = cash + shares * data.iloc[i]["Close"]
        equity_values.append(equity)

    return pd.Series(
        equity_values,
        index=pd.to_datetime(data["Date"]),
        name="Buy and Hold Equity"
    )
