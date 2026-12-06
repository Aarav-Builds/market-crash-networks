"""Step 1: download daily adjusted closes of today's S&P 500 companies from Yahoo Finance, 2010-2025.
Run from the repository root:  python 01_download_prices/download_prices.py
Writes to 01_download_prices/output/: a_constituents.csv, a_prices.csv, a_summary.txt
"""
import io, os, time
import pandas as pd, requests, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "output")
os.makedirs(RAW, exist_ok=True)

START, END = "2010-01-01", "2025-12-31"
out = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

html = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                    headers={"User-Agent": "Mozilla/5.0 (course project data check)"}, timeout=60).text
sp = pd.read_html(io.StringIO(html))[0]
sp.to_csv(os.path.join(RAW, "a_constituents.csv"), index=False)
log("Constituent columns:", list(sp.columns))
log("Constituents:", len(sp), "| sectors:", sp["GICS Sector"].nunique())
log(sp["GICS Sector"].value_counts().to_string())

tickers = [t.replace(".", "-") for t in sp["Symbol"]]
frames, failed = [], []
for i in range(0, len(tickers), 50):
    chunk = tickers[i:i + 50]
    try:
        d = yf.download(chunk, start=START, end=END, auto_adjust=True, progress=False)["Close"]
        frames.append(d)
    except Exception as e:
        failed += chunk; log("chunk failed:", chunk[0], repr(e)[:200])
    time.sleep(2)
px = pd.concat(frames, axis=1)
px = px.dropna(axis=1, how="all")
px.to_csv(os.path.join(RAW, "a_prices.csv"))

log("\nyfinance version:", yf.__version__)
log("Price table shape (days x tickers):", px.shape)
log("First/last date:", px.index.min(), px.index.max())
log("Tickers requested:", len(tickers), "| returned with any data:", px.shape[1])
log("Missing entirely:", sorted(set(tickers) - set(px.columns)))
first = px.apply(lambda s: s.first_valid_index())
for y in (2010, 2012, 2015, 2018, 2020):
    log(f"Tickers with data starting on or before {y}-01-31:", int((first <= f"{y}-01-31").sum()))
full = px.loc[:, first <= "2010-01-31"]
log("Gaps inside full-history tickers (NaN cells):", int(full.isna().sum().sum()))
log("Worst 10 tickers by missing days:\n" + px.isna().sum().sort_values(ascending=False).head(10).to_string())
log("\nSample rows:\n" + px.iloc[:3, :5].to_string())
open(os.path.join(RAW, "a_summary.txt"), "w", encoding="utf-8").write("\n".join(out))
