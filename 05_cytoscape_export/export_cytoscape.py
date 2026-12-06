"""Export every tree as Cytoscape files.

For each window (04_build_trees/output/edge_lists/tree_<end date>.csv) this writes, in 05_cytoscape_export/output/all_windows/:
  xgmml/tree_<end>.xgmml     ready to view: node positions, sector colours, sizes, ticker labels
                             and edge colours are stored in the file, so it opens styled and laid out
  graphml/tree_<end>.graphml plain data (attributes only); use with asset_tree_style.xml
and once, in 05_cytoscape_export/output/:
  asset_tree_style.xml       Cytoscape style: fill by sector, size and label size by degree,
                             label = ticker, edge colour by distance
  windows.csv                copy of the window table, to find a date

Node attributes: name (ticker), company, sector, sub_industry, degree, betweenness, is_hub (top 12 by degree), x, y
Edge attributes: rho, distance, same_sector
Layout: Kamada-Kawai on the tree; each window starts from the previous window's positions,
so consecutive windows look alike and a stock keeps roughly the same place.
Run from the repository root:  python 05_cytoscape_export/export_cytoscape.py
"""
import os, shutil
from xml.sax.saxutils import quoteattr
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
from matplotlib import colors as mcolors

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TREES = os.environ.get("TREES_DIR", os.path.join(ROOT, "04_build_trees", "output"))
STYLE_DIR = os.path.join(HERE, "output")
OUT = os.path.join(STYLE_DIR, "all_windows")
N_HUBS = 12
SCALE = 2500                      # layout coordinates in pixels
D_MIN, D_MAX = 0.2, 1.2           # fixed edge-colour scale for every window
SECTOR_COLOURS = {
    "Information Technology": "#1f77b4", "Financials": "#2ca02c", "Health Care": "#d62728",
    "Industrials": "#ff7f0e", "Consumer Discretionary": "#9467bd", "Consumer Staples": "#8c564b",
    "Utilities": "#e377c2", "Real Estate": "#7f7f7f", "Materials": "#bcbd22", "Energy": "#17becf",
    "Communication Services": "#000000",
}
cmap = matplotlib.colormaps["viridis"]


def edge_colour(d):
    return mcolors.to_hex(cmap(np.clip((d - D_MIN) / (D_MAX - D_MIN), 0, 1)))


def node_size(k):
    return 15 + 5 * k


def font_size(k):
    return 8 if k < 4 else min(8 + 2 * k, 40)


windows = pd.read_csv(os.path.join(TREES, "windows.csv"))
nodes = pd.read_csv(os.path.join(TREES, "nodes.csv")).set_index("Ticker")
for sub in ("xgmml", "graphml"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

pos = None
for _, w in windows.iterrows():
    e = pd.read_csv(os.path.join(TREES, "edge_lists", f"tree_{w.end_date}.csv"))
    G = nx.from_pandas_edgelist(e, "source", "target", ["rho", "distance"])
    deg = dict(G.degree())
    btw = nx.betweenness_centrality(G)
    hubs = set(sorted(G.nodes, key=lambda n: (-deg[n], n))[:N_HUBS])
    pos = nx.kamada_kawai_layout(G, pos=pos if pos is not None else nx.spring_layout(G, seed=1))
    xy = {n: (float(p[0]) * SCALE, -float(p[1]) * SCALE) for n, p in pos.items()}   # Cytoscape y points down
    title = f"Asset tree {w.start_date} to {w.end_date}"

    # ---- GraphML (plain attributes) ----
    H = nx.Graph(name=title)
    for n in G.nodes:
        r = nodes.loc[n]
        H.add_node(n, name=n, company=r["Company"], sector=r["GICS Sector"], sub_industry=r["GICS Sub-Industry"],
                   degree=int(deg[n]), betweenness=float(btw[n]), is_hub=n in hubs, x=xy[n][0], y=xy[n][1])
    for u, v, d in G.edges(data=True):
        H.add_edge(u, v, rho=float(d["rho"]), distance=float(d["distance"]),
                   same_sector=bool(nodes.loc[u, "GICS Sector"] == nodes.loc[v, "GICS Sector"]))
    nx.write_graphml(H, os.path.join(OUT, "graphml", f"tree_{w.end_date}.graphml"))

    # ---- XGMML (styled and laid out) ----
    L = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
         f'<graph id="1" label={quoteattr(title)} directed="0" cy:documentVersion="3.0" '
         'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xlink="http://www.w3.org/1999/xlink" '
         'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:cy="http://www.cytoscape.org" '
         'xmlns="http://www.cs.rpi.edu/XGMML">',
         f'  <att name="name" value={quoteattr(title)} type="string"/>',
         f'  <att name="mean_corr" value="{w.mean_corr:.6f}" type="real"/>',
         f'  <att name="normalized_tree_length" value="{w.normalized_tree_length:.6f}" type="real"/>',
         '  <graphics><att name="NETWORK_BACKGROUND_PAINT" value="#FFFFFF" type="string"/></graphics>']
    ids = {n: i + 1 for i, n in enumerate(sorted(G.nodes))}
    for n in sorted(G.nodes):
        r = nodes.loc[n]
        k = deg[n]
        L += [f'  <node id="{ids[n]}" label={quoteattr(n)}>',
              f'    <att name="name" value={quoteattr(n)} type="string"/>',
              f'    <att name="shared name" value={quoteattr(n)} type="string"/>',
              f'    <att name="company" value={quoteattr(str(r["Company"]))} type="string"/>',
              f'    <att name="sector" value={quoteattr(str(r["GICS Sector"]))} type="string"/>',
              f'    <att name="sub_industry" value={quoteattr(str(r["GICS Sub-Industry"]))} type="string"/>',
              f'    <att name="degree" value="{k}" type="integer"/>',
              f'    <att name="betweenness" value="{btw[n]:.6f}" type="real"/>',
              f'    <att name="is_hub" value="{int(n in hubs)}" type="boolean"/>',
              f'    <graphics type="ELLIPSE" x="{xy[n][0]:.2f}" y="{xy[n][1]:.2f}" z="0" '
              f'w="{node_size(k)}" h="{node_size(k)}" fill="{SECTOR_COLOURS[r["GICS Sector"]]}" '
              f'width="1.0" outline="#FFFFFF">',
              f'      <att name="NODE_LABEL" value={quoteattr(n)} type="string"/>',
              f'      <att name="NODE_LABEL_FONT_SIZE" value="{font_size(k)}" type="string"/>',
              f'      <att name="NODE_LABEL_COLOR" value="#000000" type="string"/>',
              '    </graphics>',
              '  </node>']
    for i, (u, v, d) in enumerate(G.edges(data=True)):
        same = nodes.loc[u, "GICS Sector"] == nodes.loc[v, "GICS Sector"]
        L += [f'  <edge id="{len(ids) + i + 1}" label={quoteattr(f"{u} (-) {v}")} source="{ids[u]}" target="{ids[v]}" cy:directed="0">',
              f'    <att name="name" value={quoteattr(f"{u} (-) {v}")} type="string"/>',
              '    <att name="interaction" value="-" type="string"/>',
              f'    <att name="rho" value="{d["rho"]:.6f}" type="real"/>',
              f'    <att name="distance" value="{d["distance"]:.6f}" type="real"/>',
              f'    <att name="same_sector" value="{int(same)}" type="boolean"/>',
              f'    <graphics width="3.0" fill="{edge_colour(d["distance"])}">',
              f'      <att name="EDGE_STROKE_UNSELECTED_PAINT" value="{edge_colour(d["distance"])}" type="string"/>',
              '    </graphics>',
              '  </edge>']
    L.append('</graph>')
    open(os.path.join(OUT, "xgmml", f"tree_{w.end_date}.xgmml"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(w.end_date, end=" ", flush=True)

# ---- style file for the GraphML route ----
S = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
     '<vizmap id="VizMap-asset-tree" documentVersion="3.1">',
     '  <visualStyle name="Asset tree (sector colours)">',
     '    <network>',
     '      <visualProperty name="NETWORK_BACKGROUND_PAINT" default="#FFFFFF"/>',
     '    </network>',
     '    <node>',
     '      <dependency name="nodeSizeLocked" value="true"/>',
     '      <visualProperty name="NODE_SHAPE" default="ELLIPSE"/>',
     '      <visualProperty name="NODE_BORDER_PAINT" default="#FFFFFF"/>',
     '      <visualProperty name="NODE_BORDER_WIDTH" default="1.0"/>',
     '      <visualProperty name="NODE_LABEL_COLOR" default="#000000"/>',
     '      <visualProperty name="NODE_FILL_COLOR" default="#C0C0C0">',
     '        <discreteMapping attributeType="string" attributeName="sector">']
S += [f'          <discreteMappingEntry value="{c}" attributeValue={quoteattr(s)}/>' for s, c in SECTOR_COLOURS.items()]
S += ['        </discreteMapping>',
      '      </visualProperty>',
      '      <visualProperty name="NODE_SIZE" default="20">',
      '        <continuousMapping attributeType="integer" attributeName="degree">',
      f'          <continuousMappingPoint attrValue="1" equalValue="{node_size(1)}" lesserValue="{node_size(1)}" greaterValue="{node_size(1)}"/>',
      f'          <continuousMappingPoint attrValue="20" equalValue="{node_size(20)}" lesserValue="{node_size(20)}" greaterValue="{node_size(20)}"/>',
      '        </continuousMapping>',
      '      </visualProperty>',
      '      <visualProperty name="NODE_LABEL" default="">',
      '        <passthroughMapping attributeType="string" attributeName="name"/>',
      '      </visualProperty>',
      '      <visualProperty name="NODE_LABEL_FONT_SIZE" default="8">',
      '        <continuousMapping attributeType="integer" attributeName="degree">',
      '          <continuousMappingPoint attrValue="3" equalValue="8" lesserValue="8" greaterValue="8"/>',
      '          <continuousMappingPoint attrValue="16" equalValue="40" lesserValue="40" greaterValue="40"/>',
      '        </continuousMapping>',
      '      </visualProperty>',
      '    </node>',
      '    <edge>',
      '      <visualProperty name="EDGE_WIDTH" default="3.0"/>',
      '      <visualProperty name="EDGE_STROKE_UNSELECTED_PAINT" default="#999999">',
      '        <continuousMapping attributeType="float" attributeName="distance">']
pts = np.linspace(D_MIN, D_MAX, 6)
for i, p in enumerate(pts):
    c = edge_colour(p)
    lo = c if i else c
    S.append(f'          <continuousMappingPoint attrValue="{p:.2f}" equalValue="{c}" lesserValue="{lo}" greaterValue="{c}"/>')
S += ['        </continuousMapping>',
      '      </visualProperty>',
      '    </edge>',
      '  </visualStyle>',
      '</vizmap>']
open(os.path.join(STYLE_DIR, "asset_tree_style.xml"), "w", encoding="utf-8").write("\n".join(S) + "\n")
shutil.copy(os.path.join(TREES, "windows.csv"), os.path.join(OUT, "windows.csv"))
print("\ndone:", len(windows), "windows")
