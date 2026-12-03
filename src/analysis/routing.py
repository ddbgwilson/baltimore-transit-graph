"""Part B: transfer-constrained shortest paths (item 6), by Dijkstra on an expanded state graph.

Definitions (state these in the report)
---------------------------------------
- label of an arc = mode + "|" + service. Walking arcs (mode "walk") are not transit.
- boarding: an arc that is transit AND whose label differs from the label of the arc
  before it. The start counts as label "", so the first transit arc is a boarding. A walking
  arc sets the current label to its own walk label, so a transit arc after a walk is always a
  boarding, even on the same service as before the walk. Changing service at a stop (for
  example bus 54 to bus 154) is a boarding even though the physical link is the same.
- transfers = max(boardings - 1, 0).
- cost of a route = sum of arc minutes + P * boardings. P is the boarding (waiting) penalty in
  minutes, charged at every boarding including the first. P = 0 is the pure-schedule baseline.
  Walking never incurs the penalty.
- constraint: transfers <= K, that is boardings <= K + 1. K = None means no limit.

Expanded state
--------------
With a limit K the state is (vertex, label of the last arc, boardings so far), and boardings
never exceeds K + 1. Without a limit the boardings count is not tracked, so the state is
(vertex, label). Ordinary Dijkstra (algorithms.dijkstra) then runs on this state graph, so the
non-negative-weight argument carries over unchanged: every expanded arc costs w or w + P >= 0.

Why plain Dijkstra on the vertex graph is not enough
----------------------------------------------------
The cost of reaching a vertex does not say what can be done next: two routes to the same vertex
can differ in the service they are riding (continuing is free of penalty) and in how many
boardings they have used (which limits what is allowed later). The cheapest route to a vertex
need not be a prefix of the best route that meets the limit. tests/test_constrained_routing.py
has a 4-vertex counterexample: the 3 minute route needs 2 transfers, and with at most 0
transfers the answer is 10 minutes along a route that shares no prefix with it.

Complexity: S = V * L * (K + 2) states and about A * L * (K + 2) expanded arcs, L = number of
distinct labels, so O((S + A L (K + 2)) log S).

Determinism: arcs are visited in sorted (from, to, label) order; the heap orders ties by state
tuple; among equal-cost end states the route with fewest boardings, then fewest legs, then the
smaller vertex list is returned.

Optimal routes are vertex-simple: cutting a closed loop out of a route never increases its cost
or its boardings (a removed loop that contained a boarding pays for the one extra boarding the
cut can cause). The test oracle relies on this.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "algorithms"))

import algorithms as alg  # noqa: E402

INF = alg.INF
EPS = 1e-9


def label_of(arc):
    return arc["mode"] + "|" + arc["service"]


def is_transit(arc):
    return arc["mode"] != "walk"


def short_label(mode, service):
    if mode != "bus":
        return mode
    parts = service.split()
    if not parts:
        return "bus"
    if parts[0].lower() == "citylink" and len(parts) > 1:
        return "bus " + " ".join(parts[:2])
    return "bus " + parts[0]


def summarize(route):
    """One-line description of a route: runs of the same service with their hop counts."""
    if not route["legs"]:
        return "(no travel)"
    groups = []
    for leg in route["legs"]:
        if groups and groups[-1][2] == leg["label"]:
            groups[-1][1] += 1
        else:
            groups.append([short_label(leg["mode"], leg["service"]), 1, leg["label"]])
    return " > ".join(f"{g[0]} x{g[1]}" for g in groups)


def recompute_cost(route, arcs_by_id, penalty):
    """Independent re-add of a route from raw arc rows (edge_id -> dict with u, v, w, mode, service).

    Returns (total, boardings, chain_ok). chain_ok is False if the legs do not form one
    connected walk from route['source'] to route['target'].
    """
    total, boardings, last, here, chain_ok = 0.0, 0, "", route["source"], True
    for leg in route["legs"]:
        a = arcs_by_id[leg["edge_id"]]
        if a["u"] != here:
            chain_ok = False
        here = a["v"]
        label = a["mode"] + "|" + a["service"]
        total += a["w"]
        if a["mode"] != "walk" and label != last:
            boardings += 1
            total += penalty
        last = label
    if here != route["target"]:
        chain_ok = False
    return total, boardings, chain_ok


class Solver:
    """Holds the arcs once; run() solves from one source for one (K, P) setting."""

    def __init__(self, vertices, arcs):
        self.vertices = sorted(vertices)
        vset = set(self.vertices)
        self.arc_for = {}
        for a in arcs:
            if a["u"] not in vset or a["v"] not in vset:
                raise ValueError(f"arc {a['edge_id']}: unknown vertex")
            if not a["w"] >= 0:
                raise ValueError(f"arc {a['edge_id']}: invalid weight {a['w']} (must be >= 0)")
            if a["u"] == a["v"]:
                continue
            key = (a["u"], a["v"], label_of(a))
            cur = self.arc_for.get(key)
            if cur is None or (a["w"], a["edge_id"]) < (cur["w"], cur["edge_id"]):
                self.arc_for[key] = a  # identical label on the same pair: keep the cheapest
        self.out = {v: [] for v in self.vertices}
        for key in sorted(self.arc_for):
            self.out[key[0]].append(self.arc_for[key])

    def run(self, source, max_transfers=None, penalty=0.0):
        if source not in self.out:
            raise ValueError(f"unknown source {source}")
        if penalty < 0:
            raise ValueError("boarding penalty must be >= 0")
        if max_transfers is not None and max_transfers < 0:
            raise ValueError("max_transfers must be >= 0 or None")
        cap = None if max_transfers is None else max_transfers + 1
        start = (source, "", 0)
        wadj = {start: []}
        stack = [start]
        while stack:
            state = stack.pop()
            v, lab, b = state
            for a in self.out[v]:
                lbl = label_of(a)
                boards = is_transit(a) and lbl != lab
                nb, cost = b, a["w"]
                if boards:
                    cost += penalty
                    if cap is not None:
                        nb = b + 1
                        if nb > cap:
                            continue
                nxt = (a["v"], lbl, nb)
                wadj[state].append((nxt, cost))
                if nxt not in wadj:
                    wadj[nxt] = []
                    stack.append(nxt)
        dist, prev = alg.dijkstra(wadj, start)
        return Result(self, source, penalty, start, dist, prev)


class Result:
    def __init__(self, solver, source, penalty, start, dist, prev):
        self.solver, self.source, self.penalty = solver, source, penalty
        self.start, self.dist, self.prev = start, dist, prev

    def route(self, target):
        """Best route to `target`, or None if none exists under the limit."""
        if target not in self.solver.out:
            raise ValueError(f"unknown target {target}")
        cands = sorted((d, st) for st, d in self.dist.items() if st[0] == target and d < INF)
        if not cands:
            return None
        dmin = cands[0][0]
        best = None
        for d, st in cands:
            if d > dmin + EPS:
                break
            r = self._build(st, d)
            key = (r["boardings"], len(r["legs"]), r["vertices"])
            if best is None or key < best[0]:
                best = (key, r)
        return best[1]

    def _build(self, state, cost):
        states = [state]
        while states[-1] != self.start:
            states.append(self.prev[states[-1]])
        states.reverse()
        legs, boardings = [], 0
        for s1, s2 in zip(states, states[1:]):
            arc = self.solver.arc_for[(s1[0], s2[0], s2[1])]
            boards = is_transit(arc) and s2[1] != s1[1]
            boardings += 1 if boards else 0
            legs.append({"edge_id": arc["edge_id"], "from": s1[0], "to": s2[0],
                         "mode": arc["mode"], "service": arc["service"], "label": s2[1],
                         "minutes": arc["w"], "boarding": boards})
        return {"source": self.source, "target": state[0], "cost": cost,
                "vertices": [states[0][0]] + [leg["to"] for leg in legs],
                "legs": legs, "boardings": boardings, "transfers": max(boardings - 1, 0),
                "ride_minutes": sum(leg["minutes"] for leg in legs),
                "penalty_minutes": self.penalty * boardings}
