# Market crash networks

Dynamic asset trees (Onnela et al., 2003) for 416 S&P 500 stocks, 2010–2025: one minimum spanning tree of the stock correlation network per 1,000-day window, moved forward 21 trading days at a time (144 windows).

## Setup

```
pip install -r requirements.txt
```

## How to run

Each script runs from its own folder and finds the others by relative path.

1. `data/raw_2010_2025/`: `python check_option_a.py` downloads daily adjusted closes for today's S&P 500 companies from Yahoo Finance (writes `a_prices.csv`, `a_constituents.csv`, `a_summary.txt`).
2. `data/final_2010_2025/`: `python build_final_dataset_2010_2025.py` keeps the 416 stocks with a price on every day and writes prices, log returns, `companies_final.csv` and `excluded_2010_2025.csv`. `python get_sp500_index_2010_2025.py` downloads the S&P 500 index.
3. `analysis/phase2_trees/`: `python build_trees.py` builds the 144 trees (`trees/tree_<window end>.csv`), `windows.csv`, `nodes.csv`, the calm-window Cytoscape table and `sanity_check.txt`.
4. `figures/`: `python draw_trees.py 2017-12-22 2020-04-28` draws the tree pictures.
5. `cytoscape/`: `python export_cytoscape.py` writes GraphML and XGMML files for every window to `all_windows/` and the style file `asset_tree_style.xml` (about 5 minutes).
6. `tests/`: `python -m pytest -q` checks the dataset and the trees.

The large price and log-return CSVs and `cytoscape/all_windows/` are not committed; steps 1, 2 and 5 recreate them.

## Method

- Log returns r = ln P(t) − ln P(t−1) of adjusted closes.
- In each window: Pearson correlation ρ, distance d = √(2(1 − ρ)), minimum spanning tree with Kruskal's algorithm.

## License

The code is released under the MIT License (see `LICENSE`). Market data comes from Yahoo Finance through `yfinance` and is subject to Yahoo's terms of use; sector labels come from Wikipedia's list of S&P 500 companies. Neither is covered by this license.
