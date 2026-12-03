"""Part A: canonical graph model G = (V, E, w) built from data/vertices.csv and data/edges.csv.

Conventions (state these in the report):
- Vertex: one row of vertices.csv (unique vertex_id).
- Arc: one row of edges.csv = one directed (from_id, to_id, mode, service) with
  weight w in minutes, w >= 0. Zero weights are allowed; negative weights are rejected.
- Physical connection: an unordered endpoint pair {u, v} with at least one arc between
  them. It is counted once however many arcs, services or modes use it.
- Parallel services: several arcs with the same ordered endpoints. The adjacency LIST
  keeps all of them. The adjacency MATRIX keeps the minimum weight, and a separate
  count matrix keeps the multiplicity.
- Missing-edge convention: matrix entry INF (no arc); diagonal 0.
- Transfers: explicit arcs with mode 'walk' (weights are estimates). Waiting time is
  NOT included in any weight; it is handled later (penalty or expanded state).
- Undirected projection: collapses direction and duplicate endpoint pairs. Lost details:
  direction, mode, service identity and per-arc weights (the minimum is kept per pair).
- Strong connectivity is not reported here; only weak connectivity.

Usage (from the project root):  python src/graph/model.py
"""
import csv
import json
import os
import sys
from collections import defaultdict

INF = float("inf")


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class Graph:
    def __init__(self, vertex_rows, edge_rows):
        self.ids = sorted(r["vertex_id"] for r in vertex_rows)
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("duplicate vertex_id")
        self.index = {v: i for i, v in enumerate(self.ids)}
        self.vertex = {r["vertex_id"]: r for r in vertex_rows}
        self.arcs = []
        for r in edge_rows:
            u, v = r["from_id"], r["to_id"]
            if u not in self.index or v not in self.index:
                raise ValueError("unknown endpoint in " + r["edge_id"])
            if u == v:
                raise ValueError("self-loop in " + r["edge_id"])
            w = float(r["weight_min"])
            if w < 0:
                raise ValueError("negative weight in " + r["edge_id"])
            self.arcs.append({"edge_id": r["edge_id"], "u": u, "v": v,
                              "mode": r["mode"], "service": r["service"], "w": w})
        # Deterministic order: everything downstream inherits it.
        self.arcs.sort(key=lambda a: (a["u"], a["v"], a["mode"], a["service"], a["edge_id"]))

    # ---- representations -------------------------------------------------
    def adjacency_list(self):
        adj = {v: [] for v in self.ids}
        for a in self.arcs:
            adj[a["u"]].append(a)
        return adj

    def pair_min_weights(self):
        best, count = {}, defaultdict(int)
        for a in self.arcs:
            k = (a["u"], a["v"])
            count[k] += 1
            if k not in best or a["w"] < best[k]:
                best[k] = a["w"]
        return best, count

    def adjacency_matrix(self):
        n = len(self.ids)
        best, count = self.pair_min_weights()
        W = [[INF] * n for _ in range(n)]
        C = [[0] * n for _ in range(n)]
        for i in range(n):
            W[i][i] = 0.0
        for (u, v), w in best.items():
            W[self.index[u]][self.index[v]] = w
            C[self.index[u]][self.index[v]] = count[(u, v)]
        return W, C

    def undirected_projection(self):
        nbr = {v: set() for v in self.ids}
        info = {}
        for a in self.arcs:
            nbr[a["u"]].add(a["v"])
            nbr[a["v"]].add(a["u"])
            key = tuple(sorted((a["u"], a["v"])))
            d = info.setdefault(key, {"w": INF, "arcs": 0, "modes": set(), "services": set()})
            d["w"] = min(d["w"], a["w"])
            d["arcs"] += 1
            d["modes"].add(a["mode"])
            d["services"].add(a["service"])
        return {v: sorted(n) for v, n in nbr.items()}, info

    def weak_components(self):
        parent = {v: v for v in self.ids}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for a in self.arcs:
            ru, rv = find(a["u"]), find(a["v"])
            if ru != rv:
                parent[max(ru, rv)] = min(ru, rv)
        groups = defaultdict(list)
        for v in self.ids:
            groups[find(v)].append(v)
        return sorted(groups.values(), key=lambda g: (-len(g), g[0]))

    # ---- statistics ------------------------------------------------------
    def stats(self):
        n = len(self.ids)
        best, _ = self.pair_min_weights()
        proj, info = self.undirected_projection()
        transport = {k for k, d in info.items() if d["modes"] - {"walk"}}
        modes = sorted({a["mode"] for a in self.arcs})
        arcs_by_mode = {m: sum(1 for a in self.arcs if a["mode"] == m) for m in modes}
        phys_by_mode = {m: len({tuple(sorted((a["u"], a["v"])))
                                for a in self.arcs if a["mode"] == m}) for m in modes}
        keys = {(a["u"], a["v"], a["mode"]) for a in self.arcs}
        one_way = {m: 0 for m in modes}
        for a in self.arcs:
            if (a["v"], a["u"], a["mode"]) not in keys:
                one_way[a["mode"]] += 1
        reciprocal = sum(1 for (u, v) in best if u < v and (v, u) in best)
        comps = self.weak_components()
        deg = [len(proj[v]) for v in self.ids]
        n_arcs, n_pairs, n_phys = len(self.arcs), len(best), len(info)
        return {
            "vertices": n,
            "arc_rows": n_arcs,
            "arc_rows_by_mode": arcs_by_mode,
            "distinct_ordered_pairs": n_pairs,
            "physical_connections_total": n_phys,
            "physical_connections_transport": len(transport),
            "physical_connections_walk_only": n_phys - len(transport),
            "physical_connections_by_mode": phys_by_mode,
            "reciprocal_pairs": reciprocal,
            "one_way_arc_rows_by_mode": one_way,
            "zero_weight_arcs": sum(1 for a in self.arcs if a["w"] == 0),
            "density_directed": round(n_pairs / (n * (n - 1)), 6) if n > 1 else 0.0,
            "density_undirected": round(n_phys / (n * (n - 1) / 2), 6) if n > 1 else 0.0,
            "weak_components": len(comps),
            "weak_component_sizes": [len(c) for c in comps],
            "independent_cycles_E_minus_V_plus_C": n_phys - n + len(comps),
            "degree_min": min(deg) if deg else 0,
            "degree_max": max(deg) if deg else 0,
            "degree_mean": round(sum(deg) / n, 3) if n else 0.0,
            "degree_1_vertices": sum(1 for d in deg if d == 1),
            "isolated_vertices": sum(1 for d in deg if d == 0),
            "storage_matrix_cells_weights": n * n,
            "storage_matrix_cells_weights_and_counts": 2 * n * n,
            "storage_list_entries_all_arcs": n_arcs,
            "storage_list_entries_distinct_pairs": n_pairs,
            "storage_projection_list_entries": 2 * n_phys,
            "storage_matrix_to_list_ratio": round(n * n / n_arcs, 1) if n_arcs else None,
        }


def load_graph(data_dir="data"):
    return Graph(read_rows(os.path.join(data_dir, "vertices.csv")),
                 read_rows(os.path.join(data_dir, "edges.csv")))


def write_outputs(g, out_dir, stats):
    os.makedirs(out_dir, exist_ok=True)
    adj = g.adjacency_list()
    with open(os.path.join(out_dir, "adjacency_list.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["from_id", "to_id", "weight_min", "mode", "service", "edge_id"])
        for u in g.ids:
            for a in adj[u]:
                w.writerow([u, a["v"], a["w"], a["mode"], a["service"], a["edge_id"]])
    W, C = g.adjacency_matrix()
    for name, M, fmt in (("adjacency_matrix_min_weight.csv", W,
                          lambda x: "inf" if x == INF else repr(x)),
                         ("adjacency_matrix_arc_count.csv", C, str)):
        with open(os.path.join(out_dir, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([""] + g.ids)
            for i, v in enumerate(g.ids):
                w.writerow([v] + [fmt(x) for x in M[i]])
    with open(os.path.join(out_dir, "model_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, sort_keys=True)


def main(data_dir="data"):
    g = load_graph(data_dir)
    s = g.stats()
    write_outputs(g, os.path.join(data_dir, "derived"), s)
    print(f"VERTICES: {s['vertices']}")
    print(f"ARC ROWS: {s['arc_rows']}  by mode: {s['arc_rows_by_mode']}")
    print(f"DISTINCT ORDERED PAIRS (simple directed arcs): {s['distinct_ordered_pairs']}")
    print(f"PHYSICAL CONNECTIONS: total={s['physical_connections_total']}  "
          f"transport={s['physical_connections_transport']}  "
          f"walk-only={s['physical_connections_walk_only']}")
    print(f"PHYSICAL CONNECTIONS BY MODE: {s['physical_connections_by_mode']}")
    print(f"RECIPROCAL PAIRS: {s['reciprocal_pairs']}  ONE-WAY ARC ROWS: {s['one_way_arc_rows_by_mode']}")
    print(f"ZERO-WEIGHT ARCS: {s['zero_weight_arcs']}")
    print(f"DENSITY: directed={s['density_directed']}  undirected={s['density_undirected']}")
    print(f"WEAK COMPONENTS: {s['weak_components']}  sizes={s['weak_component_sizes']}  "
          f"independent cycles={s['independent_cycles_E_minus_V_plus_C']}")
    print(f"DEGREE (undirected, distinct neighbours): min={s['degree_min']} max={s['degree_max']} "
          f"mean={s['degree_mean']}  degree-1 vertices={s['degree_1_vertices']}  "
          f"isolated={s['isolated_vertices']}")
    print(f"STORAGE: matrix cells={s['storage_matrix_cells_weights']} (x2 with counts)  "
          f"list entries={s['storage_list_entries_all_arcs']}  "
          f"matrix/list ratio={s['storage_matrix_to_list_ratio']}")
    print(f"Wrote adjacency_list.csv, two matrix CSVs and model_stats.json to "
          f"{os.path.join(data_dir, 'derived')}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
