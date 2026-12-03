"""Part B: tests for uncertainty.py on a toy graph. Run: python tests/test_uncertainty.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "analysis"))
sys.path.insert(0, os.path.join(HERE, "..", "src", "algorithms"))
import uncertainty as U  # noqa: E402


def arc(i, u, v, w, svc):
    return {"edge_id": i, "u": u, "v": v, "w": float(w), "mode": "bus", "service": svc}

# A->B->C on s1 (2+2); A->C on s2 (7). P=0: via B costs 4. P=8: 1 boarding either way, via B 20 vs 15.
V = list("ABC")
ARCS = [arc("1", "A", "B", 2, "s1"), arc("2", "B", "C", 2, "s1"), arc("3", "A", "C", 7, "s2")]
Q = [{"question_id": "Q1", "origin_id": "A", "destination_id": "C"}]


def cost(arcs, p):
    return U.evaluate(V, arcs, Q, p)["Q1"]["cost"]


def test_penalty_sweep():
    assert [cost(ARCS, p) for p in (0.0, 3.0, 8.0)] == [4.0, 7.0, 12.0]


def test_scaling_changes_route_at_threshold():
    conn = frozenset("AB")
    assert cost(U.scale(ARCS, conn, 1.5), 3.0) == 3 + 2 + 3 and cost(U.scale(ARCS, conn, 3.0), 3.0) == 10.0
    r = U.evaluate(V, U.scale(ARCS, conn, 3.0), Q, 3.0)["Q1"]
    assert r["vertices"] == ["A", "C"]  # direct arc now cheaper: 7+3 = 10 vs 6+2+3 = 11


def test_scale_only_touches_target():
    out = U.scale(ARCS, frozenset("AB"), 2.0)
    assert [a["w"] for a in out] == [4.0, 2.0, 7.0]


def main():
    tests = sorted((n, f) for n, f in globals().items() if n.startswith("test_"))
    bad = 0
    for n, f in tests:
        try:
            f(); print("PASS", n)
        except Exception as e:
            bad += 1; print("FAIL", n, repr(e))
    print(f"{len(tests) - bad}/{len(tests)} tests passed")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
