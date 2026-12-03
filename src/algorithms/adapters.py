"""Part B: glue between Part A's model (src/graph/model.py) and the algorithms.

Builds the plain dict structures that algorithms.py expects, from one canonical Graph.
Optional removal arguments support the app's vertex/edge removal and the resilience tests.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "..", "graph"))

import algorithms  # noqa: E402
import model  # noqa: E402


def load(data_dir="data"):
    return model.load_graph(data_dir)


def directed_weighted(g, removed_vertices=(), removed_arc_ids=()):
    """Weighted directed adjacency with ALL parallel arcs kept (sorted, deterministic)."""
    rv, ra = set(removed_vertices), set(removed_arc_ids)
    wadj = {v: [] for v in g.ids if v not in rv}
    for a in g.arcs:
        if a["edge_id"] in ra or a["u"] in rv or a["v"] in rv:
            continue
        wadj[a["u"]].append((a["v"], a["w"]))
    return wadj


def simple_undirected(g, removed_vertices=(), removed_arc_ids=()):
    """Simple undirected projection (direction and duplicate endpoint pairs collapsed)."""
    rv, ra = set(removed_vertices), set(removed_arc_ids)
    verts = [v for v in g.ids if v not in rv]
    arcs = [(a["u"], a["v"]) for a in g.arcs
            if a["edge_id"] not in ra and a["u"] not in rv and a["v"] not in rv]
    return algorithms.simple_undirected_from_arcs(verts, arcs)
