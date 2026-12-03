"""Part B: tests for transfer-constrained routing (item 6).

Run from the project root:  python tests/test_constrained_routing.py

- Hand-checked 4-vertex table (also the counterexample showing plain Dijkstra is not enough).
- Rule tests: continuing a service, walking resets the service, changing service is a boarding.
- 25 seeded random graphs checked against a separately coded oracle (simple-path enumeration).
- Conditional metamorphic properties (monotone in K and in P, P=0 equals plain Dijkstra).
Seeds: 0..24 for the oracle comparison, 100..124 for the metamorphic checks.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "analysis"))
sys.path.insert(0, os.path.join(HERE, "..", "src", "algorithms"))

import algorithms as alg  # noqa: E402
import routing  # noqa: E402

INF = alg.INF


def arc(eid, u, v, w, mode="bus", service="s"):
    return {"edge_id": eid, "u": u, "v": v, "w": float(w), "mode": mode, "service": service}


def solve(verts, arcs, s, t, K=None, P=0.0):
    return routing.Solver(verts, arcs).run(s, K, P).route(t)


# A->B s1 (1), B->C s2 (1), C->D s3 (1), A->C s5 (4), A->D s4 (10).
# Hand-worked table, boardings -> cost = ride + P * boardings:
#   3 boardings A-B-C-D: ride 3   | 2 boardings A-C-D: ride 5   | 1 boarding A-D: ride 10
#   P=0: K=None 3, K=2 3, K=1 5, K=0 10
#   P=2: 3+6=9, 5+4=9, 10+2=12  -> best 9      P=3: 3+9=12, 5+6=11, 10+3=13 -> best 11
H_VERTS = list("ABCD")
H_ARCS = [arc("e1", "A", "B", 1, service="s1"), arc("e2", "B", "C", 1, service="s2"),
          arc("e3", "C", "D", 1, service="s3"), arc("e4", "A", "C", 4, service="s5"),
          arc("e5", "A", "D", 10, service="s4")]


def test_hand_checked_table():
    r = solve(H_VERTS, H_ARCS, "A", "D")
    assert (r["cost"], r["boardings"], r["transfers"], r["vertices"]) == (3.0, 3, 2, list("ABCD"))
    assert solve(H_VERTS, H_ARCS, "A", "D", K=2)["cost"] == 3.0
    r = solve(H_VERTS, H_ARCS, "A", "D", K=1)
    assert (r["cost"], r["boardings"], r["vertices"]) == (5.0, 2, list("ACD"))
    r = solve(H_VERTS, H_ARCS, "A", "D", K=0)
    assert (r["cost"], r["boardings"], r["vertices"]) == (10.0, 1, list("AD"))
    assert solve(H_VERTS, H_ARCS, "A", "D", P=2)["cost"] == 9.0
    r = solve(H_VERTS, H_ARCS, "A", "D", P=3)
    assert (r["cost"], r["boardings"], r["vertices"]) == (11.0, 2, list("ACD"))
    assert solve(H_VERTS, H_ARCS, "A", "D", K=0, P=3)["cost"] == 13.0


def test_plain_dijkstra_is_not_enough():
    wadj = {"A": [("B", 1), ("C", 4), ("D", 10)], "B": [("C", 1)], "C": [("D", 1)], "D": []}
    cost, path = alg.shortest_path(wadj, "A", "D")
    assert cost == 3.0 and path == list("ABCD")  # plain answer: 3 min ...
    assert solve(H_VERTS, H_ARCS, "A", "D")["transfers"] == 2  # ... but it needs 2 transfers
    k0, k1 = solve(H_VERTS, H_ARCS, "A", "D", K=0), solve(H_VERTS, H_ARCS, "A", "D", K=1)
    assert k0["cost"] == 10.0 != cost  # the true 0-transfer answer is far slower
    assert k1["vertices"] != path and k1["vertices"][1] != path[1]  # and shares no prefix with it


def test_continuing_the_same_service_is_one_boarding():
    arcs = [arc("e1", "A", "B", 1, service="s1"), arc("e2", "B", "C", 1, service="s1")]
    r = solve("ABC", arcs, "A", "C", P=5)
    assert (r["cost"], r["boardings"], r["transfers"]) == (7.0, 1, 0)


def test_walking_resets_the_service():
    arcs = [arc("e1", "A", "B", 1, service="s1"), arc("e2", "B", "C", 1, "walk", "w"),
            arc("e3", "C", "D", 1, service="s1")]
    r = solve("ABCD", arcs, "A", "D", P=5)
    assert (r["cost"], r["boardings"], r["transfers"]) == (13.0, 2, 1)
    assert solve("ABCD", arcs, "A", "D", K=0) is None


def test_changing_service_on_the_next_link_is_a_transfer():
    arcs = [arc("e1", "A", "B", 1, service="s1"), arc("e2", "B", "C", 1, service="s2")]
    assert solve("ABC", arcs, "A", "C")["transfers"] == 1
    assert solve("ABC", arcs, "A", "C", K=0) is None
    assert solve("ABC", arcs, "A", "C", K=1)["cost"] == 2.0


def test_walk_only_route_has_no_boarding_and_no_penalty():
    r = solve("AB", [arc("e1", "A", "B", 2, "walk", "w")], "A", "B", K=0, P=8)
    assert (r["cost"], r["boardings"], r["transfers"]) == (2.0, 0, 0)


def test_source_equals_target():
    r = solve("AB", [arc("e1", "A", "B", 1)], "A", "A", K=0, P=8)
    assert (r["cost"], r["legs"], r["vertices"]) == (0.0, [], ["A"])


def test_invalid_input_is_rejected():
    for bad in ([arc("e1", "A", "B", -1)], [arc("e1", "A", "Z", 1)]):
        try:
            routing.Solver("AB", bad)
        except ValueError:
            continue
        raise AssertionError("bad arc accepted")
    solver = routing.Solver("AB", [arc("e1", "A", "B", 1)])
    for args in (("Z", None, 0.0), ("A", -1, 0.0), ("A", None, -1.0)):
        try:
            solver.run(*args)
        except ValueError:
            continue
        raise AssertionError("bad query accepted")


def test_recompute_cost_checks_the_chain():
    raw = {a["edge_id"]: a for a in H_ARCS}
    r = solve(H_VERTS, H_ARCS, "A", "D", P=3)
    assert routing.recompute_cost(r, raw, 3.0) == (11.0, 2, True)
    broken = dict(r, legs=[dict(leg) for leg in r["legs"]])
    broken["legs"][0]["edge_id"] = "e2"
    assert routing.recompute_cost(broken, raw, 3.0)[2] is False


# ============================ oracle (separate code: enumerates simple vertex paths) =========
def oracle(verts, arcs, s, t, K, P):
    out = {v: [] for v in verts}
    for a in arcs:
        out[a["u"]].append(a)
    best = [INF]

    def go(u, seen, ride, boardings, last):
        if u == t:
            if K is None or max(boardings - 1, 0) <= K:
                best[0] = min(best[0], ride + P * boardings)
            return
        for a in out[u]:
            if a["v"] in seen:
                continue
            label = a["mode"] + "|" + a["service"]
            nb = boardings + (1 if a["mode"] != "walk" and label != last else 0)
            seen.add(a["v"])
            go(a["v"], seen, ride + a["w"], nb, label)
            seen.discard(a["v"])

    go(s, {s}, 0.0, 0, "")
    return best[0]


LABELS = [("bus", "1"), ("bus", "2"), ("metro", "M"), ("walk", "x")]


def random_graph(seed):
    r = random.Random(seed)
    n = r.randint(3, 6)
    verts = [f"V{i}" for i in range(n)]
    arcs = []
    for i in range(r.randint(n, 3 * n)):
        u, v = r.sample(verts, 2)
        mode, svc = r.choice(LABELS)
        arcs.append(arc(f"e{i}", u, v, r.choice([0, 1, 2, 3, 5]), mode, svc))
    return verts, arcs


def test_25_seeded_graphs_match_the_oracle():
    for seed in range(25):
        verts, arcs = random_graph(seed)
        solver = routing.Solver(verts, arcs)
        for K in (None, 0, 1, 2):
            for P in (0.0, 3.0, 8.0):
                for s in verts:
                    res = solver.run(s, K, P)
                    for t in verts:
                        r, want = res.route(t), oracle(verts, arcs, s, t, K, P)
                        got = INF if r is None else r["cost"]
                        assert abs(got - want) < 1e-9 or got == want == INF, (seed, K, P, s, t, got, want)
                        if r is not None:
                            raw = {a["edge_id"]: a for a in arcs}
                            total, nb, ok = routing.recompute_cost(r, raw, P)
                            assert ok and abs(total - r["cost"]) < 1e-9 and nb == r["boardings"]
                            assert K is None or r["transfers"] <= K


def _cost(solver, s, t, K, P):
    r = solver.run(s, K, P).route(t)
    return INF if r is None else r["cost"]


def test_relaxing_the_transfer_limit_never_increases_cost():
    for seed in range(100, 125):  # condition: same P, larger K
        verts, arcs = random_graph(seed)
        solver = routing.Solver(verts, arcs)
        for P in (0.0, 3.0):
            for s in verts:
                for t in verts:
                    c = [_cost(solver, s, t, K, P) for K in (0, 1, 2, None)]
                    assert c[0] >= c[1] >= c[2] >= c[3], (seed, P, s, t, c)


def test_raising_the_penalty_never_decreases_cost():
    for seed in range(100, 125):  # condition: same K, larger P
        verts, arcs = random_graph(seed)
        solver = routing.Solver(verts, arcs)
        for K in (None, 1):
            for s in verts:
                for t in verts:
                    c = [_cost(solver, s, t, K, P) for P in (0.0, 3.0, 8.0)]
                    assert c[0] <= c[1] <= c[2], (seed, K, s, t, c)


def test_zero_penalty_unconstrained_equals_plain_dijkstra():
    for seed in range(100, 125):
        verts, arcs = random_graph(seed)
        wadj = {v: sorted((a["v"], a["w"]) for a in arcs if a["u"] == v) for v in verts}
        solver = routing.Solver(verts, arcs)
        for s in verts:
            dist, _ = alg.dijkstra(wadj, s)
            for t in verts:
                assert _cost(solver, s, t, None, 0.0) == dist[t], (seed, s, t)


def test_results_are_deterministic():
    verts, arcs = random_graph(7)
    first = {(s, t): solve(verts, arcs, s, t, 1, 3.0) for s in verts for t in verts}
    for _ in range(3):
        again = {(s, t): solve(verts, arcs, s, t, 1, 3.0) for s in verts for t in verts}
        assert again == first


def main():
    tests = sorted((n, f) for n, f in globals().items() if n.startswith("test_"))
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS", name)
        except Exception as exc:
            failed += 1
            print("FAIL", name, "->", repr(exc))
    print(f"{len(tests) - failed}/{len(tests)} tests passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
