# Market crash networks

Dynamic asset trees (Onnela et al., 2003) for 416 S&P 500 stocks, 2010–2025: one minimum spanning tree of the correlation network per 1,000-day window, step 21 days (144 windows).

## Steps

Each folder is one step: its script, and an `output/` folder with what the script writes. Run them in order from the repository root, after `pip install -r requirements.txt`.

| Step | Run | Output |
|---|---|---|
| 01 Download prices | `python 01_download_prices/download_prices.py` | Daily adjusted closes of today's S&P 500 companies from Yahoo Finance |
| 02 Build dataset | `python 02_build_dataset/build_dataset.py` | 416 stocks with a price on every day: prices, log returns, sectors, excluded stocks |
| 03 S&P 500 index | `python 03_sp500_index/download_sp500_index.py` | Index level for marking the crash periods |
| 04 Build trees | `python 04_build_trees/build_trees.py` | One tree per window (`edge_lists/`), `windows.csv`, `nodes.csv`, sanity checks |
| 05 Cytoscape export | `python 05_cytoscape_export/export_cytoscape.py` | Cytoscape files for every window and the style file |

Tests: `python -m pytest -q`

Tree diagrams are drawn in Cytoscape: open a file from `05_cytoscape_export/output/all_windows/xgmml/` and apply `asset_tree_style.xml`.

The large price and return CSVs and `all_windows/` are not committed; steps 01, 02 and 05 recreate them.

## License

Code: MIT (see `LICENSE`). Market data: Yahoo Finance, under its own terms.
