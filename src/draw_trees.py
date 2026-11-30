"""Step 2.4: draw asset trees for visual checking.

Reads outputs/trees/ (edge_lists/tree_<end date>.csv, windows.csv, nodes.csv) and writes outputs/figures/tree_<end date>.png.
  nodes: coloured by GICS sector, sized by degree; the top hubs by degree are labelled
  links: coloured by distance d = sqrt(2(1 - rho)) (short = strongly correlated)
  layout: Kamada-Kawai on the tree (hop distances), seeded so the picture is reproducible
Run from the repository root:  python src/draw_trees.py 2017-12-22 2020-04-28
(each argument picks the window whose end date is nearest to it; trees drawn together share one colour scale)
"""
import os, sys
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

N_LABELS = 12
SECTOR_COLOURS = {
    "Information Technology": "#1f77b4", "Financials": "#2ca02c", "Health Care": "#d62728",
    "Industrials": "#ff7f0e", "Consumer Discretionary": "#9467bd", "Consumer Staples": "#8c564b",
    "Utilities": "#e377c2", "Real Estate": "#7f7f7f", "Materials": "#bcbd22", "Energy": "#17becf",
    "Communication Services": "#000000",
}

import paths
TREES = os.environ.get("TREES_DIR", paths.TREES)
windows = pd.read_csv(os.path.join(TREES, "windows.csv"))
nodes = pd.read_csv(os.path.join(TREES, "nodes.csv")).set_index("Ticker")


def pick(target):
    w = windows.iloc[(pd.to_datetime(windows.end_date) - pd.Timestamp(target)).abs().argmin()]
    return w, pd.read_csv(os.path.join(TREES, "edge_lists", f"tree_{w.end_date}.csv"))


def draw(w, e, norm):
    G = nx.from_pandas_edgelist(e, "source", "target", ["rho", "distance"])
    deg = dict(G.degree())
    pos = nx.kamada_kawai_layout(G, pos=nx.spring_layout(G, seed=1))
    sector = nodes["GICS Sector"]

    fig, ax = plt.subplots(figsize=(14, 12))
    segs = [(pos[u], pos[v]) for u, v in zip(e.source, e.target)]
    lc = LineCollection(segs, cmap="viridis", norm=norm, linewidths=1.4, zorder=1)
    lc.set_array(e.distance.values)
    ax.add_collection(lc)
    cb = fig.colorbar(lc, ax=ax, shrink=0.45, pad=0.01, anchor=(0.0, 0.85))
    cb.set_label("link distance d = sqrt(2(1 - rho))   (short = highly correlated)")

    order = sorted(G.nodes, key=lambda n: deg[n])
    xy = np.array([pos[n] for n in order])
    ax.scatter(xy[:, 0], xy[:, 1], s=[12 + 14 * deg[n] for n in order],
               c=[SECTOR_COLOURS[sector[n]] for n in order], edgecolors="white", linewidths=0.4, zorder=2)
    hubs = sorted(G.nodes, key=lambda n: -deg[n])[:N_LABELS]
    for n in hubs:
        ax.annotate(f"{n} ({deg[n]})", pos[n], xytext=(4, 4), textcoords="offset points", fontsize=9,
                    fontweight="bold", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

    counts = sector.value_counts()
    handles = [Line2D([], [], marker="o", ls="", color=SECTOR_COLOURS[s], markersize=8, label=f"{s} ({counts[s]})")
               for s in counts.index]
    ax.legend(handles=handles, title="GICS sector (stocks)", loc="upper left", bbox_to_anchor=(1.0, 0.22), fontsize=9, frameon=True)
    same = (sector[e.source].values == sector[e.target].values).mean()
    ax.set_title(f"Asset tree for the 1,000-day window {w.start_date} to {w.end_date}\n"
                 f"{G.number_of_nodes()} stocks, {G.number_of_edges()} links; mean correlation {w.mean_corr:.3f}, "
                 f"normalized tree length {w.normalized_tree_length:.3f}; {same:.0%} of links stay inside a sector.\n"
                 f"Node size = degree; labels = top {N_LABELS} hubs (degree in brackets)", fontsize=11)
    ax.set_axis_off()
    ax.autoscale()
    out = os.path.join(paths.FIGURES, f"tree_{w.end_date}.png")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(os.path.relpath(out, paths.ROOT), "| hubs:", ", ".join(f"{n} {sector[n]} {deg[n]}" for n in hubs[:6]))


picked = [pick(t) for t in sys.argv[1:] or ["2017-12-22", "2020-04-28"]]
# one colour scale for all trees drawn together, so their link colours can be compared
alld = pd.concat([e.distance for _, e in picked])
norm = plt.Normalize(alld.min(), alld.max())
for w, e in picked:
    draw(w, e, norm)
