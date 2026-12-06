# Market crash networks

Dynamic asset trees (Onnela et al., 2003) for 416 S&P 500 stocks, 2010–2025: one minimum spanning tree of the correlation network per 1,000-day window, step 21 days (144 windows).

## Folders

```
src/       code
tests/     checks on the dataset and the trees
outputs/   everything the code generates
  data/raw/      Yahoo Finance download
  data/final/    the 416-stock dataset and the S&P 500 index
  trees/         edge_lists/ (one tree per window), windows.csv, nodes.csv
  cytoscape/     Cytoscape style (all_windows/ is generated, not committed)
```

## Run

From the repository root, after `pip install -r requirements.txt`:

```
python src/download_prices.py
python src/build_dataset.py
python src/download_sp500_index.py
python src/build_trees.py
python src/export_cytoscape.py
python -m pytest -q
```

Tree diagrams are drawn in Cytoscape, not by code: open a file from `outputs/cytoscape/all_windows/xgmml/` and apply `asset_tree_style.xml`.

The large price and return CSVs are not committed; the first two steps recreate them.

## License

Code: MIT (see `LICENSE`). Market data: Yahoo Finance, under its own terms.
