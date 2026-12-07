"""Step 6: timeline figure (Figure 1 of the report and slides).
S&P 500 index, mean correlation of all stock pairs and normalized tree length L for each of the 144
rolling windows. Crash shading uses the index peak and trough dates (COVID: 19 Feb to 23 Mar 2020;
2022 selloff: 3 Jan to 12 Oct 2022), read from the step 03 index file.
Inputs: 04_build_trees/output/windows.csv, 03_sp500_index/output/sp500_index_2010_2025.csv
Run from the repository root:  python 06_timeline_figure/plot_timeline.py
Writes 06_timeline_figure/output/fig1_mean_corr_and_tree_length.png"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
w = pd.read_csv(os.path.join(ROOT, "04_build_trees", "output", "windows.csv"), parse_dates=["start_date", "end_date"])
sp = pd.read_csv(os.path.join(ROOT, "03_sp500_index", "output", "sp500_index_2010_2025.csv"), parse_dates=["Date"])

fig, axes = plt.subplots(3, 1, figsize=(8, 7.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.2, 1.2]})
ax0, ax1, ax2 = axes
ax0.plot(sp.Date, sp.SP500, color="#444444", lw=1)
ax0.set_ylabel("S&P 500")
ax1.plot(w.end_date, w.mean_corr, color="#1f5fa8", lw=1.8, marker="o", ms=2.5)
n = int(w.n_nodes.iloc[0])
ax1.set_ylabel(f"Mean correlation\n(all {n * (n - 1) // 2:,} pairs)")
ax2.plot(w.end_date, w.normalized_tree_length, color="#c0392b", lw=1.8, marker="o", ms=2.5)
ax2.set_ylabel("Normalized tree\nlength L")
ax2.set_xlabel("Window end date (each point = the previous 1,000 trading days)")

events = [("2020-02-19", "2020-03-23", "COVID crash"), ("2022-01-03", "2022-10-12", "2022 selloff")]
for ax in axes:
    for a, b, _ in events:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#f2c14e", alpha=0.35, lw=0)
    ax.grid(alpha=0.25)
for a, b, name in events:
    ax0.text(pd.Timestamp(a), sp.SP500.max() * 0.98, name, fontsize=8, va="top", ha="right" if "COVID" in name else "left")
# where the COVID crash leaves the window: first window that starts after March 2020
leave = w.end_date[w.start_date > pd.Timestamp("2020-03-31")].iloc[0]
for ax in (ax1, ax2):
    ax.axvline(leave, color="#777777", ls="--", lw=1)
low = w.loc[w.normalized_tree_length.idxmin()]
ax2.annotate(f"crash leaves the window\n({leave:%b %Y})", xy=(leave, 0.78), xytext=(pd.Timestamp("2020-09-01"), 0.795),
             fontsize=8, arrowprops=dict(arrowstyle="->", color="#777777"))
ax2.annotate(f"lowest L = {low.normalized_tree_length:.3f}\n(window ending {low.end_date.day} {low.end_date:%b %Y})", xy=(low.end_date, low.normalized_tree_length), xytext=(pd.Timestamp("2016-06-01"), 0.725),
             fontsize=8, arrowprops=dict(arrowstyle="->", color="#777777"))
ax2.xaxis.set_major_locator(mdates.YearLocator(2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax2.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2026-01-31"))
fig.tight_layout()
os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
out = os.path.join(HERE, "output", "fig1_mean_corr_and_tree_length.png")
fig.savefig(out, dpi=200)
print(os.path.relpath(out, ROOT))
