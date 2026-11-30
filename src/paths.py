"""Folder layout shared by all scripts. Code lives in src/, everything the scripts write goes to outputs/."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUTS = os.path.join(ROOT, "outputs")
RAW = os.path.join(OUTPUTS, "data", "raw")              # download_prices.py
FINAL = os.path.join(OUTPUTS, "data", "final")          # build_dataset.py, download_sp500_index.py
TREES = os.path.join(OUTPUTS, "trees")                  # build_trees.py
EDGE_LISTS = os.path.join(TREES, "edge_lists")          # one tree_<window end>.csv per window
FIGURES = os.path.join(OUTPUTS, "figures")              # draw_trees.py
CYTOSCAPE = os.path.join(OUTPUTS, "cytoscape")          # export_cytoscape.py

for d in (RAW, FINAL, EDGE_LISTS, FIGURES, CYTOSCAPE):
    os.makedirs(d, exist_ok=True)
