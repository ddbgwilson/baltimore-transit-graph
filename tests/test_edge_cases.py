"""Part B: eight hand-checked edge-case graphs plus a few extra unit tests.

Run from the project root:  python tests/test_edge_cases.py
Every expected value below was worked out by hand (see the comment above each case).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "algorithms"))

import algorithms as alg  # noqa: E402

INF = alg.INF


def und(vertices, pairs):
    return alg.simple_undirected_from_arcs(vertices, pairs)


# Case 1: a single vertex. Distance to itself is 0, nothing to cut.
def test_case1_single_vertex():
    wadj = {"A": []}
    assert alg.shortest_path(wadj, "A", "A") == (0.0, ["A"])
    uadj = und(["A"], [])
    assert alg.bfs(uadj, "A")[0] == ["A"]
    assert alg.dfs(uadj, "A")[0] == ["A"]
    assert alg.bridges_and_articulation(uadj) == ([], [])


# Case 2: two separate components A-B and C-D.
# A to C is unreachable. Both edges are bridges. No articulation points.
def test_case2_disconnected():
    wadj = {"A": [("B", 1)], "B": [("A", 1)], "C": [("D", 1)], "D": [("C", 1)]}
    assert alg.shortest_path(wadj, "A", "C") == (INF, None)
    uadj = und("ABCD", [("A", "B"), ("C", "D")])
    assert alg.connected_components(uadj) == [["A", "B"], ["C", "D"]]
    assert alg.bridges_and_articulation(uadj) == ([("A", "B"), ("C", "D")], [])
    assert alg.bfs(uadj, "A")[0] == ["A", "B"]


# Case 3: tie. A-B-D and A-C-D both cost 2. Dijkstra settles B before C (id order)
# and C does not strictly improve D, so the path is A, B, D every time.
def test_case3_tie_is_deterministic():
    wadj = {"A": [("B", 1), ("C", 1)], "B": [("D", 1)], "C": [("D", 1)], "D": []}
    for _ in range(3):
        assert alg.shortest_path(wadj, "A", "D") == (2.0, ["A", "B", "D"])


# Case 4: zero weights. A to B costs 0, B to C costs 0, direct A to C costs 1.
# The shortest A to C is 0 through B.
def test_case4_zero_weights():
    wadj = {"A": [("B", 0), ("C", 1)], "B": [("C", 0)], "C": []}
    assert alg.shortest_path(wadj, "A", "C") == (0.0, ["A", "B", "C"])


# Case 5: a negative weight is invalid and must be rejected, even on an unused arc.
def test_case5_negative_weight_rejected():
    wadj = {"A": [("B", 1)], "B": [("C", -2)], "C": []}
    try:
        alg.dijkstra(wadj, "A")
    except ValueError:
        return
    raise AssertionError("negative weight was accepted")


# Case 6: parallel services. Two A to B arcs (5 and 2) and one B to C arc.
# Cheapest A to B is 2. In the projection the parallel arcs are ONE edge, so
# A-B and B-C are still both bridges and B is still an articulation point.
# A multigraph passed straight to the bridge code is rejected, not mis-analysed.
def test_case6_parallel_services():
    wadj = {"A": [("B", 5), ("B", 2)], "B": [("C", 1)], "C": []}
    assert alg.shortest_path(wadj, "A", "C") == (3.0, ["A", "B", "C"])
    uadj = und("ABC", [("A", "B"), ("A", "B"), ("B", "A"), ("B", "C")])
    assert uadj == {"A": ["B"], "B": ["A", "C"], "C": ["B"]}
    assert alg.bridges_and_articulation(uadj) == ([("A", "B"), ("B", "C")], ["B"])
    try:
        alg.bridges_and_articulation({"A": ["B", "B"], "B": ["A", "A"]})
    except ValueError:
        return
    raise AssertionError("multigraph input was accepted")


# Case 7: triangle A-B-C with a tail C-D. Edges inside the cycle are not bridges.
# C-D is the only bridge. C is a non-root articulation point (child D has low = tin[D] >= tin[C]).
def test_case7_cycle_with_tail():
    uadj = und("ABCD", [("A", "B"), ("B", "C"), ("A", "C"), ("C", "D")])
    assert alg.bridges_and_articulation(uadj) == ([("C", "D")], ["C"])


# Case 8: root rule. Star with centre A (A is the DFS root and has 3 children) so A is
# an articulation point. Path A-B-C starts at a leaf root with 1 child, so the root A
# is NOT an articulation point but B is.
def test_case8_root_and_nonroot_articulation():
    star = und("ABCD", [("A", "B"), ("A", "C"), ("A", "D")])
    assert alg.bridges_and_articulation(star) == ([("A", "B"), ("A", "C"), ("A", "D")], ["A"])
    path = und("ABC", [("A", "B"), ("B", "C")])
    assert alg.bridges_and_articulation(path) == ([("A", "B"), ("B", "C")], ["B"])


# Case 9 (extra): two triangles A-B-C and C-D-E sharing vertex C. There are no bridges.
# C is the only articulation point. Starting at A, C is a non-root vertex whose child D
# has a back edge to C itself, so low[D] == tin[C]. The test must be >=, not >.
def test_case9_two_triangles_sharing_a_vertex():
    uadj = und("ABCDE", [("A", "B"), ("B", "C"), ("A", "C"), ("C", "D"), ("D", "E"), ("C", "E")])
    assert alg.bridges_and_articulation(uadj) == ([], ["C"])


# ---- extra unit tests -------------------------------------------------------------
def test_direction_matters():
    wadj = {"A": [("B", 1)], "B": []}
    assert alg.shortest_path(wadj, "A", "B") == (1.0, ["A", "B"])
    assert alg.shortest_path(wadj, "B", "A") == (INF, None)


def test_bfs_and_dfs_order():
    uadj = und("ABCDE", [("A", "B"), ("A", "C"), ("B", "D"), ("C", "E")])
    order, hops, _ = alg.bfs(uadj, "A")
    assert order == ["A", "B", "C", "D", "E"]
    assert hops == {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2}
    assert alg.dfs(uadj, "A")[0] == ["A", "B", "D", "C", "E"]


def test_deletion_check_agrees():
    uadj = und("ABCD", [("A", "B"), ("B", "C"), ("A", "C"), ("C", "D")])
    bridges, arts = alg.bridges_and_articulation(uadj)
    ok, fb, fa = alg.verify_cuts_by_deletion(uadj, bridges, arts)
    assert ok and fb == [("C", "D")] and fa == ["C"]


def test_unknown_source_rejected():
    try:
        alg.dijkstra({"A": []}, "Z")
    except ValueError:
        return
    raise AssertionError("unknown source was accepted")


def main():
    tests = sorted((n, f) for n, f in globals().items() if n.startswith("test_"))
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS", name)
        except Exception as exc:  # report every failure, then exit non-zero
            failed += 1
            print("FAIL", name, "->", repr(exc))
    print(f"{len(tests) - failed}/{len(tests)} tests passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
