"""Part B: independent validation (item 5) and metamorphic / adversarial tests (item 9).

Run from the project root:  python tests/test_random_oracle.py

Everything in the ORACLE section is written separately from src/algorithms/algorithms.py
and shares no code with it:
  - shortest paths: exhaustive enumeration of every simple path (valid for w >= 0,
    because a cheapest walk never needs to repeat a vertex);
  - cuts: delete each edge / vertex and recount components with its own union-find.

Seeds: the 25 random graphs use seeds 0..24; metamorphic graphs use seeds 100..139.
Same seed, same graph, every run.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "algorithms"))

import algorithms as alg  # noqa: E402

INF = float("inf")


# =============================================================== ORACLE (independent)
def oracle_shortest(vertices, arcs, s, t):
    """Cheapest cost from s to t by trying every simple path. INF if none."""
    out = {v: [] for v in vertices}
    for u, v, w in arcs:
        out[u].append((v, w))
    best = [INF]

    def walk(u, cost, seen):
        if u == t:
            best[0] = min(best[0], cost)
            return
        for v, w in out[u]:
            if v not in seen:
                seen.add(v)
                walk(v, cost + w, seen)
                seen.discard(v)

    walk(s, 0.0, {s})
    return best[0]


def oracle_components(vertices, pairs, skip_vertex=None, skip_pair=None):
    """Component count with optional deletion of one vertex or one unordered pair."""
    parent = {v: v for v in vertices if v != skip_vertex}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v in pairs:
        if skip_vertex is not None and skip_vertex in (u, v):
            continue
        if skip_pair is not None and set(skip_pair) == {u, v}:
            continue
        parent[find(u)] = find(v)
    return len({find(v) for v in parent})


def oracle_cuts(vertices, pairs):
    base = oracle_components(vertices, pairs)
    bridges = sorted(p for p in pairs if oracle_components(vertices, pairs, skip_pair=p) > base)
    arts = sorted(v for v in vertices if oracle_components(vertices, pairs, skip_vertex=v) > base)
    return bridges, arts


# ================================================================ graph helpers
def random_graph(seed):
    r = random.Random(seed)
    n = r.randint(4, 8)
    vertices = [f"V{i}" for i in range(n)]
    arcs = []
    for _ in range(r.randint(n - 1, 3 * n)):
        u, v = r.sample(vertices, 2)
        arcs.append((u, v, float(r.choice([0, 1, 1, 2, 3, 4, 7]))))  # zeros and parallel arcs occur
    return vertices, arcs


def wadj_of(vertices, arcs):
    return {v: sorted((b, w) for a, b, w in arcs if a == v) for v in vertices}


def pairs_of(arcs):
    return sorted({tuple(sorted((u, v))) for u, v, _ in arcs if u != v})


def all_costs(vertices, arcs):
    wadj = wadj_of(vertices, arcs)
    return {s: alg.dijkstra(wadj, s)[0] for s in vertices}


# ============================================ item 5: 25 seeded graphs vs the oracle
def test_25_seeded_graphs_shortest_paths_match_oracle():
    for seed in range(25):
        vertices, arcs = random_graph(seed)
        wadj = wadj_of(vertices, arcs)
        for s in vertices:
            dist, _ = alg.dijkstra(wadj, s)
            for t in vertices:
                assert dist[t] == oracle_shortest(vertices, arcs, s, t), (seed, s, t)
                cost, path = alg.shortest_path(wadj, s, t)
                if path is not None:  # independently re-add the cheapest arc on each hop
                    total = sum(min(w for a, b, w in arcs if a == x and b == y)
                                for x, y in zip(path, path[1:]))
                    assert path[0] == s and path[-1] == t and total == cost, (seed, s, t)


def test_25_seeded_graphs_cuts_match_deletion_oracle():
    for seed in range(25):
        vertices, arcs = random_graph(seed)
        uadj = alg.simple_undirected_from_arcs(vertices, [(u, v) for u, v, _ in arcs])
        assert alg.bridges_and_articulation(uadj) == oracle_cuts(vertices, pairs_of(arcs)), seed


# ============================== item 9: conditional metamorphic properties on seeded graphs
def test_mp1_adding_an_arc_cannot_worsen_any_cost():
    for seed in range(100, 140):
        vertices, arcs = random_graph(seed)
        r = random.Random(seed)
        u, v = r.sample(vertices, 2)
        before, after = all_costs(vertices, arcs), all_costs(vertices, arcs + [(u, v, float(r.randint(0, 5)))])
        for s in vertices:
            for t in vertices:
                assert after[s][t] <= before[s][t], (seed, s, t)


def test_mp2_raising_one_weight_cannot_lower_any_cost():
    for seed in range(100, 140):
        vertices, arcs = random_graph(seed)
        r = random.Random(seed)
        i = r.randrange(len(arcs))
        u, v, w = arcs[i]
        bumped = arcs[:i] + [(u, v, w + r.randint(0, 6))] + arcs[i + 1:]
        before, after = all_costs(vertices, arcs), all_costs(vertices, bumped)
        for s in vertices:
            for t in vertices:
                assert after[s][t] >= before[s][t], (seed, s, t)


def test_mp3_scaling_all_weights_by_k_scales_all_costs():
    for seed in range(100, 140):
        vertices, arcs = random_graph(seed)
        k = random.Random(seed).choice([2, 3, 5])  # condition: k > 0
        before = all_costs(vertices, arcs)
        after = all_costs(vertices, [(u, v, w * k) for u, v, w in arcs])
        for s in vertices:
            for t in vertices:
                assert after[s][t] == (INF if before[s][t] == INF else before[s][t] * k), (seed, s, t)


def test_mp4_removing_a_non_bridge_keeps_components_removing_a_bridge_adds_one():
    for seed in range(100, 140):
        vertices, arcs = random_graph(seed)
        pairs = pairs_of(arcs)
        uadj = alg.simple_undirected_from_arcs(vertices, [(u, v) for u, v, _ in arcs])
        bridges, _ = alg.bridges_and_articulation(uadj)
        base = oracle_components(vertices, pairs)
        for p in pairs:  # the condition (bridge or not) comes from the code under test
            after = oracle_components(vertices, pairs, skip_pair=p)
            assert after == base + (1 if p in bridges else 0), (seed, p)


def test_mp5_triangle_inequality():
    for seed in range(100, 140):
        vertices, arcs = random_graph(seed)
        d = all_costs(vertices, arcs)
        for s in vertices:
            for m in vertices:
                for t in vertices:
                    assert d[s][t] <= d[s][m] + d[m][t], (seed, s, m, t)


def test_mp6_symmetric_weights_give_symmetric_costs():
    for seed in range(100, 140):  # condition: every arc has a reverse arc of equal weight
        vertices, arcs = random_graph(seed)
        sym = arcs + [(v, u, w) for u, v, w in arcs]
        d = all_costs(vertices, sym)
        for s in vertices:
            for t in vertices:
                assert d[s][t] == d[t][s], (seed, s, t)


def test_mp7_a_dominated_parallel_arc_changes_nothing():
    for seed in range(100, 140):  # condition: the new arc is slower than an existing parallel arc
        vertices, arcs = random_graph(seed)
        u, v, w = arcs[random.Random(seed).randrange(len(arcs))]
        assert all_costs(vertices, arcs) == all_costs(vertices, arcs + [(u, v, w + 4.0)]), seed


# ========================================================== adversarial graphs
def test_adv_long_path_has_no_recursion_problem():
    n = 3000
    vertices = [f"P{i:05d}" for i in range(n)]
    pairs = [(vertices[i], vertices[i + 1]) for i in range(n - 1)]
    uadj = alg.simple_undirected_from_arcs(vertices, pairs)
    bridges, arts = alg.bridges_and_articulation(uadj)
    assert len(bridges) == n - 1 and len(arts) == n - 2
    wadj = {v: [] for v in vertices}
    for u, v in pairs:
        wadj[u].append((v, 1.0))
        wadj[v].append((u, 1.0))
    assert alg.shortest_path(wadj, vertices[0], vertices[-1])[0] == n - 1
    assert len(alg.dfs(uadj, vertices[0])[0]) == n


def test_adv_complete_graph_has_no_cuts():
    vertices = [f"K{i}" for i in range(6)]
    pairs = [(a, b) for i, a in enumerate(vertices) for b in vertices[i + 1:]]
    uadj = alg.simple_undirected_from_arcs(vertices, pairs)
    assert alg.bridges_and_articulation(uadj) == ([], [])


def test_adv_zero_weight_cycle_terminates():
    wadj = {"A": [("B", 0)], "B": [("C", 0)], "C": [("A", 0), ("D", 5)], "D": []}
    assert alg.shortest_path(wadj, "A", "D") == (5.0, ["A", "B", "C", "D"])
    assert alg.shortest_path(wadj, "D", "A") == (INF, None)


def test_adv_grid_with_many_ties_is_deterministic():
    side = 6
    name = lambda r, c: f"G{r}{c}"
    vertices = [name(r, c) for r in range(side) for c in range(side)]
    wadj = {v: [] for v in vertices}
    for r in range(side):
        for c in range(side):
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < side and 0 <= cc < side:
                    wadj[name(r, c)].append((name(rr, cc), 1.0))
    first = alg.shortest_path(wadj, name(0, 0), name(5, 5))
    assert first[0] == 10.0 and len(first[1]) == 11
    for _ in range(5):
        assert alg.shortest_path(wadj, name(0, 0), name(5, 5)) == first


def test_adv_self_loop_arc_is_harmless():
    wadj = {"A": [("A", 3), ("B", 1)], "B": []}
    assert alg.shortest_path(wadj, "A", "B") == (1.0, ["A", "B"])
    uadj = alg.simple_undirected_from_arcs(["A", "B"], [("A", "A"), ("A", "B")])
    assert alg.bridges_and_articulation(uadj) == ([("A", "B")], [])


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
