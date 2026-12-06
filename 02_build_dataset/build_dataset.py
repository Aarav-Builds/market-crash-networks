"""Step 2: build the final 2010-2025 dataset from 01_download_prices/output/a_prices.csv.

Rules (decided 13 Nov 2026, matching the proposal):
  * Prices: Yahoo Finance adjusted close (splits and dividends), from download_prices.py.
  * Period: 4 Jan 2010 to 30 Dec 2025 (the download's END was exclusive, so 31 Dec 2025 is absent).
  * Companies: only those with a price on every trading day of the period.
  * Excluded for broken history: SW (see EXCLUDE).
Reads a_prices.csv either as download_prices.py writes it (dates as rows) or in the layout of the
project's original copy, which was re-saved in Excel (tickers as rows, DD-MM-YYYY dates as columns,
blank cells turned into 0). In both cases 0 is treated as missing.
Run from the repository root:  python 02_build_dataset/build_dataset.py
Writes to 02_build_dataset/output/: prices_final_2010_2025.csv, logreturns_final_2010_2025.csv,
companies_final.csv, excluded_2010_2025.csv, dataset_final_2010_2025.xlsx
"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "01_download_prices", "output")
FINAL = os.path.join(HERE, "output")
os.makedirs(FINAL, exist_ok=True)

SRC = os.path.join(RAW, "a_prices.csv")
EXCLUDE = {
    "SW": "Smurfit Westrock only listed in July 2024; Yahoo fills 2010-2024 with a thinly traded predecessor line (price unchanged on 63% of days, 95% in 2010): stale data, not real trading.",
}
raw = pd.read_csv(SRC, index_col=0)
if pd.to_datetime(pd.Series(raw.columns[:1]), format="%d-%m-%Y", errors="coerce").notna().all():
    px = raw.T                              # Excel-saved copy: tickers as rows, DD-MM-YYYY dates as columns
    px.index = pd.to_datetime(px.index, format="%d-%m-%Y")
else:                                       # as written by download_prices.py: dates as rows
    px = raw
    px.index = pd.to_datetime(px.index, format="%Y-%m-%d")
px.index.name = "Date"
px = px.sort_index().astype(float)
assert px.index.is_unique and (px.fillna(0) >= 0).all().all()
px = px.where(px > 0)                      # Excel turned blanks into 0

full = [t for t in px.columns if px[t].notna().all()]
complete = sorted(t for t in full if t not in EXCLUDE)
prices = px[complete]
returns = np.log(prices).diff().iloc[1:]

cons = pd.read_csv(os.path.join(RAW, "a_constituents.csv"))
cons["Ticker"] = cons["Symbol"].str.replace(".", "-", regex=False)
cons = cons.set_index("Ticker")
first = px.apply(lambda s: s.first_valid_index())
companies = pd.DataFrame({
    "Ticker": complete,
    "Company": [cons.loc[t, "Security"] for t in complete],
    "GICS Sector": [cons.loc[t, "GICS Sector"] for t in complete],
    "GICS Sub-Industry": [cons.loc[t, "GICS Sub-Industry"] for t in complete],
    "Min price": prices.min().round(4).values,
    "Share of zero-return days": (returns == 0).mean().round(3).values,
})
excluded = pd.DataFrame([{"Ticker": t, "Company": cons.loc[t, "Security"], "Reason": r} for t, r in EXCLUDE.items()] + [{
    "Ticker": t, "Company": cons.loc[t, "Security"] if t in cons.index else "",
    "Reason": (f"Not complete: first price {first[t].date()}" if first[t] > px.index[0]
               else f"Not complete: {int(px[t].isna().sum())} missing day(s) inside the period")}
    for t in px.columns if t not in full])

prices.to_csv(os.path.join(FINAL, "prices_final_2010_2025.csv"), date_format="%Y-%m-%d", float_format="%.10g")
returns.to_csv(os.path.join(FINAL, "logreturns_final_2010_2025.csv"), date_format="%Y-%m-%d", float_format="%.8f")
companies.to_csv(os.path.join(FINAL, "companies_final.csv"), index=False)
excluded.to_csv(os.path.join(FINAL, "excluded_2010_2025.csv"), index=False)

sectors = companies["GICS Sector"].value_counts()
readme = [
    ["Final dataset: S&P 500 stocks, daily, 2010-2025"],
    [""],
    ["Source", "Yahoo Finance via yfinance (01_download_prices/download_prices.py), adjusted close (splits and dividends)"],
    ["Period", f"{prices.index[0].date()} to {prices.index[-1].date()}, {len(prices)} trading days"],
    ["Companies", f"{len(complete)}: every company in today's S&P 500 with a price on all {len(prices)} days minus SW (see Excluded)"],
    ["Log returns", f"ln(P_t / P_t-1), {len(returns)} days (starts {returns.index[0].date()})"],
    ["Missing values", "None"],
    ["Sectors", "; ".join(f"{k} {v}" for k, v in sectors.items())],
    ["Ticker history", "Some tickers carry a predecessor's prices before a merger or rename (e.g. TMUS = MetroPCS before 2013, TKO = WWE before 2023, WBD = Discovery before 2022); kept, since the price series are continuous"],
    ["Survivorship bias", "Only companies in today's index that traded for all 16 years; firms that left the index are absent"],
    ["Code reads", "the CSV files in this folder. This .xlsx is for viewing; do not re-save the CSVs in Excel."],
    ["Built by", "02_build_dataset/build_dataset.py"],
]
with pd.ExcelWriter(os.path.join(FINAL, "dataset_final_2010_2025.xlsx"), engine="openpyxl") as xw:
    pd.DataFrame(readme).to_excel(xw, sheet_name="README", index=False, header=False)
    companies.to_excel(xw, sheet_name="Companies", index=False)
    prices.reset_index().assign(Date=lambda d: d["Date"].dt.date).to_excel(xw, sheet_name="Prices", index=False)
    returns.reset_index().assign(Date=lambda d: d["Date"].dt.date).to_excel(xw, sheet_name="LogReturns", index=False)
    excluded.to_excel(xw, sheet_name="Excluded", index=False)
    for ws in xw.book.worksheets:
        ws.freeze_panes = "B2" if ws.title in ("Prices", "LogReturns") else None
    xw.book["README"].column_dimensions["A"].width = 20
    xw.book["README"].column_dimensions["B"].width = 120
    xw.book["Excluded"].column_dimensions["C"].width = 70

print("prices", prices.shape, "returns", returns.shape)
print(sectors.to_string())
