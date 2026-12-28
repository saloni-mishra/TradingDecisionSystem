
import yfinance as yf
import pandas as pd
from pathlib import Path
ticker = "INFY.NS"
data = yf.download(
    ticker,
    start="2023-12-01",
    end="2026-12-02",
    interval="1d",
    auto_adjust=True,
    progress=False,
    multi_level_index=False
)
if data.empty:
    raise ValueError("No data received. Check ticker or internet connection.")
data = data[["Open", "High", "Low", "Close", "Volume"]]
data = data.dropna()
Path("data").mkdir(exist_ok=True)
data.index.name = "Date"
data.to_csv("data/INFY.csv")
print("\nFirst five rows:")
print(data.head())
print("\nLast five rows:")
print(data.tail())
print("\nTotal trading days:", len(data))
print("Start date:", data.index.min())
print("End date:", data.index.max())
print("\nData saved successfully!")
