"""Phase 2: dynamic asset trees (Onnela et al. 2003), one minimum spanning tree per rolling window.

Input  (from 02_build_dataset/output/, or the folder in env var FINAL_DATA):
  logreturns_final_2010_2025.csv   daily log returns, one column per stock, no gaps
  companies_final.csv              ticker, company name, GICS sector
Output (in 04_build_trees/output/, or the folder in env var TREES_DIR):
  edge_lists/tree_<end date>.csv        edge list of each window's MST: source, target, rho, distance
  windows.csv                      one row per window: dates, N, edges, mean correlation, tree length
  nodes.csv                        node table (ticker, company, sector) for Cytoscape
  calm_tree_<end date>_cytoscape.csv   the calm sanity-check tree with sector columns, for Cytoscape
  sanity_check.txt                 checks on every tree and on the calm tree

Method:
  window length T = 1000 trading days, step 21 days, labelled by the window's last day
  rho = Pearson correlation of log returns inside the window
  d   = sqrt(2 (1 - rho))           (0 <= d <= 2)
  MST with Kruskal's algorithm on d (networkx)
Run from the repository root:  python 04_build_trees/build_trees.py
Other datasets: set FINAL_DATA (folder with logreturns_final_*.csv and companies_final.csv),
TREES_DIR (where to write) and CALM_END (date of the calm sanity-check window).
"""
import os
import numpy as np
import pandas as pd
import networkx as nx

T, STEP = 1000, 21
import glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.environ.get("FINAL_DATA", os.path.join(ROOT, "02_build_dataset", "output"))
OUT = os.environ.get("TREES_DIR", os.path.join(HERE, "output"))
CALM_END = os.environ.get("CALM_END", "2017-12-29")   # sanity-check window: the window ending nearest this date
RETURNS = glob.glob(os.path.join(DATA, "logreturns_final_*.csv"))
assert len(RETURNS) == 1, f"expected one logreturns_final_*.csv in {DATA}, found {RETURNS}"

ret = pd.read_csv(RETURNS[0], index_col="Date", parse_dates=True)
comp = pd.read_csv(os.path.join(DATA, "companies_final.csv")).set_index("Ticker")
assert ret.notna().all().all(), "returns have gaps"
assert list(ret.columns) == sorted(comp.index), "returns and companies do not match"
tickers = np.array(ret.columns)
N = len(tickers)

os.makedirs(os.path.join(OUT, "edge_lists"), exist_ok=True)
rows, trees = [], {}
starts = range(0, len(ret) - T + 1, STEP)
for w, s in enumerate(starts):
    win = ret.iloc[s:s + T]
    rho = np.corrcoef(win.values, rowvar=False)
    d = np.sqrt(np.clip(2 * (1 - rho), 0, None))
    G = nx.Graph()
    G.add_nodes_from(tickers)
    iu = np.triu_indices(N, 1)
    G.add_weighted_edges_from(zip(tickers[iu[0]], tickers[iu[1]], d[iu]))
    mst = nx.minimum_spanning_tree(G, algorithm="kruskal")
    idx = {t: i for i, t in enumerate(tickers)}
    edges = pd.DataFrame(
        [(u, v, rho[idx[u], idx[v]], dd["weight"]) for u, v, dd in mst.edges(data=True)],
        columns=["source", "target", "rho", "distance"]).sort_values("distance")
    end = win.index[-1].date().isoformat()
    edges.to_csv(os.path.join(OUT, "edge_lists", f"tree_{end}.csv"), index=False, float_format="%.6f")
    trees[end] = (mst, edges)
    rows.append({
        "window": w + 1,
        "start_date": win.index[0].date().isoformat(),
        "end_date": end,
        "n_days": len(win),
        "n_nodes": mst.number_of_nodes(),
        "n_edges": mst.number_of_edges(),
        "mean_corr": rho[iu].mean(),
        "tree_mean_rho": edges["rho"].mean(),
        "normalized_tree_length": edges["distance"].mean(),
    })

windows = pd.DataFrame(rows)
windows.to_csv(os.path.join(OUT, "windows.csv"), index=False, float_format="%.6f")
comp.reset_index()[["Ticker", "Company", "GICS Sector", "GICS Sub-Industry"]].to_csv(os.path.join(OUT, "nodes.csv"), index=False)

# ---- sanity checks -------------------------------------------------------------------
lines = [f"Input: {os.path.relpath(RETURNS[0], ROOT)}", f"Phase 2 sanity checks: {len(windows)} windows, T={T}, step={STEP}, N={N} stocks", ""]
ok_all = True
for end, (mst, e) in trees.items():
    ok = (mst.number_of_nodes() == N and mst.number_of_edges() == N - 1 and nx.is_tree(mst)
          and e["distance"].between(0, 2).all())
    ok_all &= ok
lines.append(f"Every tree has {N} nodes, {N-1} edges, is connected and acyclic, distances in [0, 2]: {ok_all}")
lines.append(f"Window dates: first {windows.start_date.iloc[0]}..{windows.end_date.iloc[0]}, "
             f"last {windows.start_date.iloc[-1]}..{windows.end_date.iloc[-1]}")
lines.append(f"Mean correlation across windows: min {windows.mean_corr.min():.3f}, max {windows.mean_corr.max():.3f}")
lines.append(f"Normalized tree length across windows: min {windows.normalized_tree_length.min():.3f}, "
             f"max {windows.normalized_tree_length.max():.3f}")

calm = windows.iloc[(pd.to_datetime(windows.end_date) - pd.Timestamp(CALM_END)).abs().argmin()]
mst, e = trees[calm.end_date]
sector = comp["GICS Sector"]
same = (sector[e.source].values == sector[e.target].values).mean()
# share of same-sector pairs if links were random
counts = sector.value_counts()
random_same = (counts * (counts - 1)).sum() / (N * (N - 1))
rng = np.random.default_rng(0)
perm = [(sector.sample(frac=1, random_state=int(rng.integers(1e9))).values) for _ in range(1000)]
pos = {t: i for i, t in enumerate(sector.index)}
si, ti = e.source.map(pos).values, e.target.map(pos).values
null = np.array([(p[si] == p[ti]).mean() for p in perm])
deg = pd.Series(dict(mst.degree())).sort_values(ascending=False)
lines += ["",
          f"Calm window: {calm.start_date} to {calm.end_date} (window {calm.window})",
          f"  mean correlation {calm.mean_corr:.3f}, normalized tree length {calm.normalized_tree_length:.3f}",
          f"  links joining two stocks of the same GICS sector: {same:.1%} "
          f"(random links would give {random_same:.1%}; 1,000 sector shuffles: max {null.max():.1%})",
          "  top 10 hubs by degree: " + ", ".join(f"{t} ({sector[t]}, {k})" for t, k in deg.head(10).items()),
          f"  GE in the data: {'GE' in sector.index}" + (f", degree {deg['GE']}" if 'GE' in deg else ""),
          "",
          "  Same-sector share of links, by sector (links touching that sector):"]
for s in counts.index:
    m = (sector[e.source].values == s) | (sector[e.target].values == s)
    if m.sum():
        both = ((sector[e.source].values == s) & (sector[e.target].values == s)).sum()
        lines.append(f"    {s:<24} {counts[s]:>3} stocks, {m.sum():>3} links, {both/m.sum():.0%} stay inside the sector")

cy = e.assign(source_sector=sector[e.source].values, target_sector=sector[e.target].values,
              source_company=comp.loc[e.source, "Company"].values, target_company=comp.loc[e.target, "Company"].values,
              same_sector=sector[e.source].values == sector[e.target].values)
cy.to_csv(os.path.join(OUT, f"calm_tree_{calm.end_date}_cytoscape.csv"), index=False, float_format="%.6f")

open(os.path.join(OUT, "sanity_check.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
