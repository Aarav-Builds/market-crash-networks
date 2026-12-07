"""Step 7: average distance from the hub in each tree.
For each of the 144 trees, the hub is the stock with the most links. The script counts the steps
from every stock to the hub and takes the average.
Input: 04_build_trees/output/windows.csv and edge_lists/
Run from the repository root:  python 07_hub_distance/hub_distance.py
Writes 07_hub_distance/output/hub_distance.csv"""
import os
import pandas as pd
import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.join(os.path.dirname(HERE), "04_build_trees", "output")

windows = pd.read_csv(os.path.join(TREES, "windows.csv"))
rows = []
for end in windows.end_date:
    e = pd.read_csv(os.path.join(TREES, "edge_lists", f"tree_{end}.csv"))
    G = nx.from_pandas_edgelist(e, "source", "target")
    hub, degree = max(G.degree, key=lambda x: x[1])
    steps = nx.single_source_shortest_path_length(G, hub)
    rows.append({"end_date": end, "hub": hub, "hub_degree": degree,
                 "mean_steps_to_hub": round(sum(steps.values()) / len(steps), 3)})

os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
out = pd.DataFrame(rows)
out.to_csv(os.path.join(HERE, "output", "hub_distance.csv"), index=False)
print(out[out.end_date.isin(["2017-12-22", "2020-02-27", "2020-04-28"])].to_string(index=False))
