"""Testing agent: sanity tests for the dynamic asset trees (Phase 2 output).

Run from ProjectRelated/tests/:   python -m pytest test_trees.py -q
Reads the returns from ../data/final_2010_2025/ and the trees from ../analysis/phase2_trees/ (trees/tree_<end>.csv, windows.csv).
Every check recomputes from the returns, so it does not trust the tree script.
"""
import glob
import os
import numpy as np
import pandas as pd
import pytest
from scipy.sparse.csgraph import minimum_spanning_tree, connected_components

HERE = os.path.dirname(__file__)
DATA = os.environ.get("FINAL_DATA", os.path.join(HERE, "..", "data", "final_2010_2025"))
TREES = os.environ.get("TREES_DIR", os.path.join(HERE, "..", "analysis", "phase2_trees"))
T, STEP = 1000, 21


@pytest.fixture(scope="module")
def ret():
    f = glob.glob(os.path.join(DATA, "logreturns_final_*.csv"))
    assert len(f) == 1, f
    return pd.read_csv(f[0], index_col="Date", parse_dates=True)


@pytest.fixture(scope="module")
def win():
    return pd.read_csv(os.path.join(TREES, "windows.csv"), parse_dates=["start_date", "end_date"])


@pytest.fixture(scope="module")
def trees():
    files = sorted(glob.glob(os.path.join(TREES, "trees", "tree_*.csv")))
    return {os.path.basename(f)[5:-4]: pd.read_csv(f) for f in files}


def test_window_count(ret, win, trees):
    expected = (len(ret) - T) // STEP + 1
    assert len(win) == expected == len(trees)


def test_window_dates(ret, win):
    for k, row in win.iterrows():
        s = k * STEP
        assert row.start_date == ret.index[s] and row.end_date == ret.index[s + T - 1]
        assert row.n_days == T
    assert (win.n_nodes == ret.shape[1]).all() and (win.n_edges == ret.shape[1] - 1).all()


def test_every_tree_is_a_spanning_tree(ret, trees):
    N = ret.shape[1]
    tick = {t: i for i, t in enumerate(ret.columns)}
    for end, e in trees.items():
        assert len(e) == N - 1, end
        nodes = set(e.source) | set(e.target)
        assert nodes == set(ret.columns), f"{end}: missing nodes {set(ret.columns) - nodes}"
        a = np.zeros((N, N))
        a[e.source.map(tick), e.target.map(tick)] = 1
        assert connected_components(a, directed=False)[0] == 1, end   # N-1 edges + connected = tree


def test_edge_values(trees):
    for end, e in trees.items():
        assert e.rho.between(-1, 1).all(), end
        assert e.distance.between(0, 2).all(), end
        assert np.allclose(e.distance, np.sqrt(2 * (1 - e.rho)), atol=1e-5), end


@pytest.mark.parametrize("part", range(5))
def test_windows_recomputed(ret, win, trees, part):
    """Rebuild every window from the returns with SciPy (not networkx) and compare with the saved outputs:
    mean correlation, normalized tree length, and the exact set of links. The windows are split into
    5 parts (every 5th window) only to keep each test short; together they cover all windows."""
    tick = np.array(ret.columns)
    N = len(tick)
    iu = np.triu_indices(N, 1)
    for k, row in win.iloc[part::5].iterrows():
        x = ret.values[k * STEP: k * STEP + T]
        rho = np.corrcoef(x, rowvar=False)
        assert np.isclose(row.mean_corr, rho[iu].mean(), atol=1e-5), row.end_date
        d = np.sqrt(np.clip(2 * (1 - rho), 0, None))
        np.fill_diagonal(d, 0)
        m = minimum_spanning_tree(d + 1e-12 * (d == 0)).tocoo()
        mine = {frozenset((tick[i], tick[j])) for i, j in zip(m.row, m.col)}
        e = trees[row.end_date.date().isoformat()]
        saved = {frozenset(p) for p in zip(e.source, e.target)}
        assert mine == saved, f"{row.end_date.date()}: {len(mine ^ saved) // 2} links differ"
        assert np.isclose(row.normalized_tree_length, d[m.row, m.col].mean(), atol=1e-5), row.end_date


def test_mean_corr_vs_tree_length(win):
    # Onnela et al. report Pearson -0.98 between mean correlation and normalized tree length.
    # 1988-2011 gives -0.97; 2010-2025 gives -0.81 (a real difference, not a bug), so the check only
    # catches a broken sign or no relation at all, and prints the value for the comparison table.
    r = np.corrcoef(win.mean_corr, win.normalized_tree_length)[0, 1]
    print(f"\nPearson(mean corr, L) = {r:.3f}  (paper: -0.98)")
    assert r < -0.5


def test_ranges_plausible(win):
    # paper (1980-1999, 477 stocks): mean correlation about 0.1-0.3, L about 0.9-1.2; wide bounds catch only broken output
    print(f"\nmean corr {win.mean_corr.min():.3f}..{win.mean_corr.max():.3f}, "
          f"L {win.normalized_tree_length.min():.3f}..{win.normalized_tree_length.max():.3f}")
    assert win.mean_corr.between(0, 0.8).all()
    assert win.normalized_tree_length.between(0.4, 1.4).all()


def test_crash_signal(win):
    """Report, not a pass/fail check: mean correlation and L in calm vs crash windows."""
    w = win.set_index("end_date")
    def mid(a, b):  # windows whose middle falls in [a, b]
        m = w.index - pd.Timedelta(days=int(T / 252 * 365 / 2))
        return w[(m >= a) & (m <= b)]
    periods = {   # windows whose middle falls in each period
        "1988": [("calm 1993-96", "1993-01-01", "1996-12-31"),
                 ("dot-com 2000-02", "2000-03-01", "2002-10-31"),
                 ("GFC 2007-09", "2007-10-01", "2009-03-31")],
        "2010": [("calm 2013-17", "2013-01-01", "2017-12-31"),
                 ("COVID Feb-Apr 2020", "2020-02-01", "2020-04-30"),
                 ("selloff 2022", "2022-01-01", "2022-10-31")],
    }["1988" if w.index[0].year < 2005 else "2010"]
    for name, a, b in periods:
        s = mid(a, b)
        print(f"  {name:<16} {len(s):>3} windows  mean corr {s.mean_corr.mean():.3f}  L {s.normalized_tree_length.mean():.3f}")
