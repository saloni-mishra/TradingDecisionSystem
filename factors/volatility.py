
def calculate_volatility(data):
    daily_returns = data["Close"].pct_change()
    data["volatility_10"] = daily_returns.rolling(window=10).std() * (252 ** 0.5) * 100
    data["volatility_baseline"] = (
        data["volatility_10"]
        .rolling(window=60)
        .mean()
        .shift(1)
    )
    data["f_volatility"] = 0
    data.loc[
        data["volatility_10"] > data["volatility_baseline"],
        "f_volatility"
    ] = -1
    return data
