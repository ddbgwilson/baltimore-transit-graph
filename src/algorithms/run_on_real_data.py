"""Part B: run the algorithms on the real network (data/vertices.csv, data/edges.csv).

Run from the project root:  python src/algorithms/run_on_real_data.py
Prints a summary and writes data/derived/bridges_articulation.csv.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import adapters  # noqa: E402
import algorithms as alg  # noqa: E402

DEMO_PAIRS = [("Hamburg Street", "UPTON METRO"),
              ("Penn Station", "SHOT TOWER METRO"),
              ("Camden Station", "STATE CENTER METRO")]


def main(data_dir="data"):
    g = adapters.load(data_dir)
    wadj = adapters.directed_weighted(g)
    uadj = adapters.simple_undirected(g)
    label = lambda v: f"{v} {g.vertex[v]['name']}"
    by_name = {}
    for v in g.ids:
        by_name.setdefault(g.vertex[v]["name"], v)

    comps = alg.connected_components(uadj)
    print(f"VERTICES: {len(uadj)}  PROJECTION EDGES: {sum(len(n) for n in uadj.values()) // 2}")
    print(f"COMPONENTS (undirected projection): {len(comps)}  sizes={[len(c) for c in comps]}")

    src = g.ids[0]
    b_order, hops, _ = alg.bfs(uadj, src)
    d_order = alg.dfs(uadj, src)[0]
    print(f"BFS from {label(src)}: reached {len(b_order)}, max hops {max(hops.values())}")
    print(f"DFS from {label(src)}: reached {len(d_order)}  (same set as BFS: "
          f"{sorted(b_order) == sorted(d_order)})")

    bridges, arts = alg.bridges_and_articulation(uadj)
    ok, found_b, found_a = alg.verify_cuts_by_deletion(uadj, bridges, arts)
    print(f"BRIDGES: {len(bridges)}  ARTICULATION POINTS: {len(arts)}")
    print(f"VERIFIED BY DELETION AND COMPONENT RECOUNT: {ok}")
    deg = {v: len(uadj[v]) for v in uadj}
    dead_end_bridges = [b for b in bridges if deg[b[0]] == 1 or deg[b[1]] == 1]
    print(f"BRIDGES TOUCHING A DEGREE-1 VERTEX (possible boundary artefacts): "
          f"{len(dead_end_bridges)} of {len(bridges)}")
    print("BRIDGES (first 12):")
    for a, b in bridges[:12]:
        print("  ", label(a), "--", label(b), "[dead end]" if deg[a] == 1 or deg[b] == 1 else "")

    os.makedirs(os.path.join(data_dir, "derived"), exist_ok=True)
    with open(os.path.join(data_dir, "derived", "bridges_articulation.csv"), "w",
              newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "id_a", "name_a", "id_b", "name_b", "touches_degree_1"])
        for a, b in bridges:
            w.writerow(["bridge", a, g.vertex[a]["name"], b, g.vertex[b]["name"],
                        deg[a] == 1 or deg[b] == 1])
        for a in arts:
            w.writerow(["articulation", a, g.vertex[a]["name"], "", "", deg[a] == 1])

    print("\nDIJKSTRA DEMOS (cost, then an independent re-sum of the cheapest arc on each hop):")
    for na, nb in DEMO_PAIRS:
        if na not in by_name or nb not in by_name:
            print(f"  skipped {na} -> {nb}: name not found in vertices.csv")
            continue
        s, t = by_name[na], by_name[nb]
        cost, path = alg.shortest_path(wadj, s, t)
        if path is None:
            print(f"  {label(s)} -> {label(t)}: unreachable")
            continue
        total, hops_txt = 0.0, []
        for u, v in zip(path, path[1:]):
            best = min((a for a in g.arcs if a["u"] == u and a["v"] == v),
                       key=lambda a: (a["w"], a["mode"], a["service"], a["edge_id"]))
            total += best["w"]
            hops_txt.append(f"{label(u)} -[{best['mode']} {best['w']:g}]-> ")
        print(f"  {label(s)} -> {label(t)}: cost {cost:g} min, recomputed {total:g} min, "
              f"match={abs(cost - total) < 1e-9}, stops={len(path)}")
        print("    " + "".join(hops_txt) + label(path[-1]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
