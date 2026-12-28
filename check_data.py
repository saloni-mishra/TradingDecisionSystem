
import pandas as pd
data = pd.read_csv("data/INFY.csv", index_col="Date", parse_dates=True)
print("Dataset shape:", data.shape)
print("\nColumn names:")
print(data.columns.tolist())
print("\nMissing values:")
print(data.isnull().sum())
print("\nDuplicate dates:", data.index.duplicated().sum())
print("\nDate range:")
print("Start:", data.index.min())
print("End:", data.index.max())
print("\nData types:")
print(data.dtypes)
print("\nStatistical summary:")
print(data.describe())
invalid = (
    (data["High"] < data["Low"]) |
    (data["High"] < data["Open"]) |
    (data["High"] < data["Close"]) |
    (data["Low"] > data["Open"]) |
    (data["Low"] > data["Close"])
)
print("\nInvalid OHLC rows:", invalid.sum())
zero_volume = data[data["Volume"] == 0]
print("\nZero-volume rows:")
print(zero_volume)
print("\nNumber of zero-volume days:", len(zero_volume))
clean_data = data[data["Volume"] > 0].copy()
clean_data.to_csv("data/INFY_clean.csv")
print("\nOriginal rows:", len(data))
print("Cleaned rows:", len(clean_data))
print("Removed rows:", len(data) - len(clean_data))
print("\nCleaned data saved successfully!")
