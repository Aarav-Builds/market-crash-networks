"""Testing agent: sanity tests for the final dataset (Phase 1 output).

Run from ProjectRelated/tests/:   python -m pytest test_data.py -q
Reads ../data/final_2010_2025/: prices_final_*.csv, logreturns_final_*.csv, companies_final.csv.
Expected period and stock count come from environment variables, so the same tests serve
1988-2011 (START=1988-01-04 END=2011-12-30 N_STOCKS=223) and 2010-2025 (the defaults below).
"""
import glob
import os
import numpy as np
import pandas as pd
import pytest

DATA = os.environ.get("FINAL_DATA", os.path.join(os.path.dirname(__file__), "..", "data", "final_2010_2025"))
START = pd.Timestamp(os.environ.get("START", "2010-01-04"))
END = pd.Timestamp(os.environ.get("END", "2025-12-30"))
N_STOCKS = int(os.environ["N_STOCKS"]) if "N_STOCKS" in os.environ else None   # None: take it from companies_final.csv


def _one(pattern):
    f = glob.glob(os.path.join(DATA, pattern))
    assert len(f) == 1, f"expected one {pattern} in {DATA}, found {f}"
    return f[0]


@pytest.fixture(scope="module")
def px():
    return pd.read_csv(_one("prices_final_*.csv"), index_col="Date", parse_dates=True)


@pytest.fixture(scope="module")
def ret():
    return pd.read_csv(_one("logreturns_final_*.csv"), index_col="Date", parse_dates=True)


@pytest.fixture(scope="module")
def comp():
    return pd.read_csv(os.path.join(DATA, "companies_final.csv"))


def test_shapes(px, ret, comp):
    n = N_STOCKS or len(comp)
    assert px.shape[1] == ret.shape[1] == len(comp) == n
    assert len(ret) == len(px) - 1
    print(f"\n{n} stocks, {len(px)} price days")


def test_same_tickers_everywhere(px, ret, comp):
    assert list(px.columns) == list(ret.columns) == list(comp.Ticker) == sorted(comp.Ticker)
    assert comp.Ticker.is_unique


def test_broken_histories_excluded(px):
    # excluded from the 1988-2011 set; only meaningful for that period
    if START.year < 1995:
        assert "HUBB" not in px.columns and "NVR" not in px.columns


def test_dates(px, ret):
    assert px.index[0] == START and px.index[-1] == END, (px.index[0], px.index[-1])
    assert px.index.is_unique and px.index.is_monotonic_increasing
    assert (ret.index == px.index[1:]).all()
    assert (px.index.dayofweek < 5).all(), "weekend dates (day/month swap from Excel?)"
    gaps = px.index.to_series().diff().dt.days.dropna()
    # longest closures: 9/11 (Mon 10 Sep -> Mon 17 Sep 2001, 7 days); Hurricane Sandy (Fri 26 Oct -> Wed 31 Oct 2012, 5 days)
    assert gaps.max() <= 7, gaps[gaps > 5]
    years = (END - START).days / 365.25
    assert 245 <= len(px) / years <= 256  # about 252 trading days a year


def test_no_missing_and_positive(px, ret):
    assert px.notna().all().all() and ret.notna().all().all()
    assert (px > 0).all().all()


def test_returns_match_prices(px, ret):
    recomputed = np.log(px).diff().iloc[1:]
    assert np.allclose(recomputed.values, ret.values, atol=1e-7)


def test_sectors(comp):
    assert comp["GICS Sector"].notna().all()
    assert comp["GICS Sector"].nunique() == 11
    assert "GE" in set(comp.Ticker), "GE is the paper's static centre"


def test_no_absurd_returns(ret):
    # a daily log return beyond +-1.5 (x4.5 or /4.5 in a day) is almost certainly a data error
    assert ret.abs().max().max() < 1.5, ret.abs().stack().nlargest(5)


def test_extreme_moves_report(ret):
    """Not a pass/fail check: lists daily moves above 50% in log terms so a person can check them."""
    big = ret.abs().stack()
    big = big[big > 0.5].sort_values(ascending=False)
    print(f"\n{len(big)} daily |log return| > 0.5:")
    for (d, t), v in big.items():
        print(f"  {d.date()} {t:<6} {ret.loc[d, t]:+.3f}")


def test_stale_prices(comp, ret):
    """Stocks with many zero-return days have stale or placeholder prices; correlations with them are weak."""
    zero = (ret == 0).mean()
    assert zero.max() < 0.30, zero.nlargest(5)
    print("\nhighest share of zero-return days:", zero.nlargest(5).round(3).to_dict())
