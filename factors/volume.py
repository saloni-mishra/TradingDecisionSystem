
def calculate_volume(data):
    data["avg_volume_20"] = data["Volume"].rolling(window=20).mean().shift(1)
    data["daily_return"] = data["Close"].pct_change()
    data["f_volume"] = 0
    data.loc[
        (data["Volume"] > data["avg_volume_20"]) &
        (data["daily_return"] > 0),
        "f_volume"
    ] = 1
    data.loc[
        (data["Volume"] > data["avg_volume_20"]) &
        (data["daily_return"] < 0),
        "f_volume"
    ] = -1
    return data
