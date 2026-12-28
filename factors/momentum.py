def calculate_momentum(data):
    data["return_20"] = data["Close"].pct_change(periods=20) * 100
    data["f_momentum"] = 0
    data.loc[data["return_20"] > 0, "f_momentum"] = 1
    data.loc[data["return_20"] < 0, "f_momentum"] = -1
    return data