"""Part B: resilience interventions (item 7).

Run from the project root:  python src/analysis/resilience.py
Reads data/ (vertices.csv, edges.csv, questions.csv). Writes data/derived/resilience_results.csv
and data/derived/resilience_output.txt.

Seven interventions, each chosen by a stated rule from the real baseline (no hand picking):
  1 non-critical vertex closure   : the non-articulation vertex with most neighbours
  2 critical vertex closure       : the articulation point whose removal cuts off most vertices
  3 critical connection closure   : the bridge (all arcs between its 2 ends) cutting off most vertices
  4 non-critical connection closure: the non-bridge connection used by most baseline question routes
  5 direction-specific closure    : one direction only of the most used reciprocal connection
  6 weight increase               : all arcs of the most used connection take 3x the minutes
  7 mode closure                  : all Metro arcs closed
Metrics (boarding penalty P = 3 min for costs): weak components, largest component, ordered pairs
reachable (directed, transfers allowed), mean cost over pairs reachable before AND after, and the
cost of each routing question. A cut-off group of 1 or 2 vertices is flagged as a possible
study-box boundary artefact (the link may continue outside the box).
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "algorithms"))

import algorithms as alg  # noqa: E402
import routing  # noqa: E402

INF = alg.INF
P = 3.0


def pair(a):
    return frozenset((a["u"], a["v"]))


def undirected(verts, arcs):
    return alg.simple_undirected_from_arcs(verts, [(a["u"], a["v"]) for a in arcs])


def components(verts, arcs):
    comps = alg.connected_components(undirected(verts, arcs))
    return sorted(comps, key=lambda c: (-len(c), c))


def metrics(verts, arcs, questions):
    comps = components(verts, arcs)
    solver = routing.Solver(verts, arcs)
    reach, costs = 0, {}
    for s in sorted(verts):
        res = solver.run(s, None, P)
        for t in verts:
            if t != s:
                r = res.route(t)
                if r is not None:
                    reach += 1
                    costs[(s, t)] = r["cost"]
    qcost = {}
    for q in questions:
        s, t = q["origin_id"], q["destination_id"]
        qcost[q["question_id"]] = costs.get((s, t)) if s in verts and t in verts else None
    return {"components": len(comps), "largest": len(comps[0]) if comps else 0,
            "reachable": reach, "costs": costs, "qcost": qcost}


def apply(verts, arcs, kind, target):
    """Return (verts, arcs) after one intervention. target: vertex id, frozenset pair, tuple, mode."""
    if kind == "vertex":
        return [v for v in verts if v != target], [a for a in arcs if target not in (a["u"], a["v"])]
    if kind == "connection":
        return list(verts), [a for a in arcs if pair(a) != target]
    if kind == "direction":
        u, v = target
        return list(verts), [a for a in arcs if not (a["u"] == u and a["v"] == v)]
    if kind == "slow":
        return list(verts), [dict(a, w=a["w"] * 3) if pair(a) == target else a for a in arcs]
    if kind == "mode":
        return list(verts), [a for a in arcs if a["mode"] != target]
    raise ValueError(kind)


def route_use(verts, arcs, questions):
    """How many baseline question routes (P=3) use each connection / directed pair."""
    solver = routing.Solver(verts, arcs)
    conn, direc = {}, {}
    for q in questions:
        r = solver.run(q["origin_id"], None, P).route(q["destination_id"])
        if r:
            for leg in r["legs"]:
                c = frozenset((leg["from"], leg["to"]))
                conn[c] = conn.get(c, 0) + 1
                direc[(leg["from"], leg["to"])] = direc.get((leg["from"], leg["to"]), 0) + 1
    return conn, direc


def choose(verts, arcs, questions):
    uadj = undirected(verts, arcs)
    bridges, arts = alg.bridges_and_articulation(uadj)
    base_main = len(components(verts, arcs)[0])

    def cut_off(comps_after, removed=0):
        return len(verts) - removed - (len(comps_after[0]) if comps_after else 0)

    out = []
    non_art = [v for v in verts if v not in set(arts)]
    v1 = sorted(non_art, key=lambda v: (-len(uadj[v]), v))[0]
    out.append((1, "non-critical vertex closure", "vertex", v1, f"{v1} (most neighbours, not an articulation point)"))
    if arts:
        def loss(v):
            nv, na = apply(verts, arcs, "vertex", v)
            return cut_off(components(nv, na), 0) - 0
        v2 = sorted(arts, key=lambda v: (-loss(v), v))[0]
        out.append((2, "critical vertex closure", "vertex", v2, f"{v2} (articulation point cutting off most vertices)"))
    if bridges:
        def lossb(b):
            nv, na = apply(verts, arcs, "connection", frozenset(b))
            return cut_off(components(nv, na))
        b3 = sorted(bridges, key=lambda b: (-lossb(b), b))[0]
        out.append((3, "critical connection closure", "connection", frozenset(b3), f"{b3[0]} - {b3[1]} (bridge cutting off most vertices)"))
    conn, direc = route_use(verts, arcs, questions)
    bset = {frozenset(b) for b in bridges}
    cand = sorted((c for c in conn if c not in bset), key=lambda c: (-conn[c], sorted(c)))
    if cand:
        out.append((4, "non-critical connection closure", "connection", cand[0], f"{sorted(cand[0])} (used by {conn[cand[0]]} question routes, not a bridge)"))
    pairs = {(a["u"], a["v"]) for a in arcs}
    rec = sorted((d for d in direc if (d[1], d[0]) in pairs), key=lambda d: (-direc[d], d))
    if rec:
        out.append((5, "direction-specific closure", "direction", rec[0], f"{rec[0][0]} -> {rec[0][1]} only (reverse stays open)"))
    top = sorted(conn, key=lambda c: (-conn[c], sorted(c)))
    if top:
        out.append((6, "weight increase x3", "slow", top[0], f"{sorted(top[0])} (most used connection)"))
    if any(a["mode"] == "metro" for a in arcs):
        out.append((7, "mode closure", "mode", "metro", "all Metro arcs"))
    return out, bridges, arts


def main(data_dir="data"):
    import adapters
    g = adapters.load(data_dir)
    verts, arcs = list(g.ids), [dict(a) for a in g.arcs]
    with open(os.path.join(data_dir, "questions.csv"), newline="", encoding="utf-8-sig") as f:
        questions = list(csv.DictReader(f))
    base = metrics(verts, arcs, questions)
    plan, bridges, arts = choose(verts, arcs, questions)
    lines = [f"Baseline: {len(verts)} vertices, {len(arcs)} arcs, components {base['components']}, "
             f"reachable ordered pairs {base['reachable']}, P={P} min",
             "Baseline question costs: " + ", ".join(f"{k}={v:.2f}" for k, v in base["qcost"].items()), ""]
    rows = []
    for num, label, kind, target, why in plan:
        nv, na = apply(verts, arcs, kind, target)
        m = metrics(nv, na, questions)
        both = [k for k in m["costs"] if k in base["costs"]]
        mean_b = sum(base["costs"][k] for k in both) / len(both) if both else 0
        mean_a = sum(m["costs"][k] for k in both) / len(both) if both else 0
        lost = sum(1 for k in base["costs"] if k not in m["costs"] and k[0] in nv and k[1] in nv)
        comps = components(nv, na)
        small = [c for c in comps[1:]]
        flag = "possible boundary artefact" if small and max(len(c) for c in small) <= 2 else ""
        q = {k: ("unreachable" if m["qcost"][k] is None else f"{m['qcost'][k]:.2f}") for k in m["qcost"]}
        row = {"id": num, "intervention": label, "target": why, "components": m["components"],
               "largest_component": m["largest"], "pairs_lost": lost,
               "mean_cost_before": round(mean_b, 3), "mean_cost_after": round(mean_a, 3),
               "mean_change_min": round(mean_a - mean_b, 3), **{f"{k}_cost": v for k, v in q.items()},
               "flag": flag}
        rows.append(row)
        lines.append(f"{num}. {label}: {why}")
        lines.append(f"   components {base['components']} -> {m['components']}, largest {m['largest']}, "
                     f"ordered pairs lost {lost}, mean cost {mean_b:.2f} -> {mean_a:.2f} "
                     f"({mean_a - mean_b:+.2f}), questions {q} {flag}")
    os.makedirs(os.path.join(data_dir, "derived"), exist_ok=True)
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k.startswith("Q"), k))
    cols = ["id", "intervention", "target", "components", "largest_component", "pairs_lost",
            "mean_cost_before", "mean_cost_after", "mean_change_min"] + \
           [c for c in cols if c.startswith("Q")] + ["flag"]
    with open(os.path.join(data_dir, "derived", "resilience_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    text = "\n".join(lines)
    with open(os.path.join(data_dir, "derived", "resilience_output.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
