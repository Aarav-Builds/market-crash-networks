"""Download the S&P 500 index (^GSPC) for 2010-2025 and check it lines up with the dataset.

Run from this folder (data/final_2010_2025):
    pip install yfinance pandas
    python get_sp500_index_2010_2025.py
Writes: sp500_index_2010_2025.csv  (columns: Date, SP500)
"""
import os
import pandas as pd, yfinance as yf

os.chdir(os.path.dirname(os.path.abspath(__file__)))   # work in this script's folder, wherever it is run from

d = yf.download("^GSPC", start="2010-01-01", end="2026-01-01", auto_adjust=True, progress=False)
if d.empty:
    raise SystemExit("Download returned no data. Check your internet connection and try again.")
close = d["Close"]
if isinstance(close, pd.DataFrame):          # newer yfinance returns one column per ticker
    close = close.iloc[:, 0]
idx = close.rename("SP500").dropna()
idx.index = pd.to_datetime(idx.index).tz_localize(None)
idx.index.name = "Date"
idx.to_csv("sp500_index_2010_2025.csv", date_format="%Y-%m-%d", float_format="%.4f")

prices = pd.read_csv("prices_final_2010_2025.csv", index_col=0, parse_dates=True)
missing = prices.index.difference(idx.index)
extra = idx.index.difference(prices.index)
print(f"Saved sp500_index_2010_2025.csv: {len(idx)} days, {idx.index[0].date()} to {idx.index[-1].date()}")
print(f"Index level: {idx.iloc[0]:.2f} on first day, {idx.iloc[-1]:.2f} on last day")
print(f"Dataset days with no index value: {len(missing)}  {list(missing.date)[:5]}")
print(f"Index days not in the dataset:    {len(extra)}  {list(extra.date)[:5]}")
