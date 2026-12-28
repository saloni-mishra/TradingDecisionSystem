
def calculate_trend(data):
    data["SMA_50"] = data["Close"].rolling(window=50).mean()
    data["f_trend"] = 0
    data.loc[data["Close"] > data["SMA_50"], "f_trend"] = 1
    data.loc[data["Close"] < data["SMA_50"], "f_trend"] = -1
    return data
