
def calculate_gap_absorption(data):
    data["previous_close"] = data["Close"].shift(1)
    data["gap_percent"] = (
        (data["Open"] - data["previous_close"])
        / data["previous_close"]
    ) * 100
    data["f_gap"] = 0
    data.loc[
        (data["gap_percent"] <= -0.5) &
        (data["Close"] > data["Open"]),
        "f_gap"
    ] = 1
    data.loc[
        (data["gap_percent"] >= 0.5) &
        (data["Close"] < data["Open"]),
        "f_gap"
    ] = -1
    return data
