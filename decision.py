
def generate_decisions(data):
    required_columns = [
        "SMA_50",
        "return_20",
        "avg_volume_20",
        "daily_return",
        "volatility_10",
        "volatility_baseline",
        "previous_close"
    ]
    data["is_ready"] = data[required_columns].notna().all(axis=1)
    data["total_score"] = (
        data["f_trend"] +
        data["f_momentum"] +
        data["f_volume"] +
        data["f_volatility"] +
        data["f_gap"]
    )
    data.loc[~data["is_ready"], "total_score"] = None
    data["signal"] = "NOT_READY"
    data.loc[
        data["is_ready"] & (data["total_score"] >= 2),
        "signal"
    ] = "BUY"
    data.loc[
        data["is_ready"] & (data["total_score"] <= 0),
        "signal"
    ] = "EXIT"
    data.loc[
        data["is_ready"] & (data["total_score"] == 1),
        "signal"
    ] = "HOLD_OR_STAY_OUT"
    return data
