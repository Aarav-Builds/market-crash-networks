# Market crash networks

Dynamic asset trees (Onnela et al., 2003) for 416 S&P 500 stocks, 2010–2025: one minimum spanning tree of the correlation network per 1,000-day window, step 21 days (144 windows).

**Final report:** [view on GitHub](report/Stock_Market_Crash_Networks.pdf) · [download the PDF](https://github.com/Aarav-Builds/market-crash-networks/raw/main/report/Stock_Market_Crash_Networks.pdf)

## Steps

Each folder is one step: its script, and an `output/` folder with what the script writes. Run them in order from the repository root, after `pip install -r requirements.txt`.

| Step | Run | Output |
|---|---|---|
| 01 Download prices | `python 01_download_prices/download_prices.py` | Daily adjusted closes of today's S&P 500 companies from Yahoo Finance |
| 02 Build dataset | `python 02_build_dataset/build_dataset.py` | 416 stocks with a price on every day: prices, log returns, sectors, excluded stocks |
| 03 S&P 500 index | `python 03_sp500_index/download_sp500_index.py` | Index level for marking the crash periods |
| 04 Build trees | `python 04_build_trees/build_trees.py` | One tree per window (`edge_lists/`), `windows.csv`, `nodes.csv`, sanity checks |
| 05 Cytoscape export | `python 05_cytoscape_export/export_cytoscape.py` | Cytoscape files for every window (`all_windows/`) and the style file |
| 06 Timeline figure | `python 06_timeline_figure/plot_timeline.py` | S&P 500, mean correlation and tree length L over the 144 windows |
| 07 Hub distance | `python 07_hub_distance/hub_distance.py` | Average number of steps from each stock to the tree's hub, per window |

Tests: `python -m pytest -q`

Tree diagrams are drawn in Cytoscape: open a file from `05_cytoscape_export/output/all_windows/xgmml/` and apply `asset_tree_style.xml`.

The large price and return CSVs are not committed; steps 01 and 02 recreate them.

## Formulas

Daily log return of stock $i$ (P = adjusted closing price), step 02:

$$r_i(t) = \ln P_i(t) - \ln P_i(t-1)$$

Correlation of stocks $i$ and $j$ over one 1,000-day window ($\langle\cdot\rangle$ = average over the window, $\sigma$ = standard deviation), step 04:

$$\rho_{ij} = \frac{\langle r_i r_j \rangle - \langle r_i \rangle \langle r_j \rangle}{\sigma_i \sigma_j}$$

Distance between the two stocks (0 when $\rho = 1$, 2 when $\rho = -1$), step 04:

$$d_{ij} = \sqrt{2\,(1 - \rho_{ij})}$$

Normalized tree length, the average distance over the tree's $N - 1 = 415$ links, step 04:

$$L(t) = \frac{1}{N-1} \sum_{(i,j) \in \text{tree}} d_{ij}$$

## License

Code: MIT (see `LICENSE`). Market data: Yahoo Finance, under its own terms.
