"""Part B: tests for resilience.py on a hand-checked toy graph. Run: python tests/test_resilience.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "analysis"))
sys.path.insert(0, os.path.join(HERE, "..", "src", "algorithms"))
import resilience as R  # noqa: E402


def arc(i, u, v, w, mode="bus", svc="s"):
    return {"edge_id": i, "u": u, "v": v, "w": float(w), "mode": mode, "service": svc}

# A-B-C path plus B-D spur: B is an articulation point, A-B, B-C, B-D are bridges. Two-way.
V = list("ABCD")
ARCS = [arc("1", "A", "B", 1), arc("2", "B", "A", 1), arc("3", "B", "C", 2), arc("4", "C", "B", 2),
        arc("5", "B", "D", 3, "metro", "m"), arc("6", "D", "B", 3, "metro", "m")]
Q = [{"question_id": "Q1", "origin_id": "A", "destination_id": "C"}]


def test_baseline():
    m = R.metrics(V, ARCS, Q)
    assert m["components"] == 1 and m["reachable"] == 12
    assert m["qcost"]["Q1"] == 1 + 2 + 3  # ride 3 + one boarding at P=3


def test_critical_vertex_splits():
    nv, na = R.apply(V, ARCS, "vertex", "B")
    m = R.metrics(nv, na, Q)
    assert m["components"] == 3 and m["reachable"] == 0 and m["qcost"]["Q1"] is None


def test_bridge_closure():
    nv, na = R.apply(V, ARCS, "connection", frozenset("BD"))
    m = R.metrics(nv, na, Q)
    assert m["components"] == 2 and m["largest"] == 3 and m["reachable"] == 6


def test_direction_closure_keeps_reverse():
    nv, na = R.apply(V, ARCS, "direction", ("A", "B"))
    m = R.metrics(nv, na, Q)
    assert m["components"] == 1 and m["qcost"]["Q1"] is None
    assert R.metrics(nv, na, [{"question_id": "Q9", "origin_id": "C", "destination_id": "A"}])["qcost"]["Q9"] == 6.0


def test_slowdown_and_mode_closure():
    nv, na = R.apply(V, ARCS, "slow", frozenset("BC"))
    assert R.metrics(nv, na, Q)["qcost"]["Q1"] == 1 + 6 + 3
    nv, na = R.apply(V, ARCS, "mode", "metro")
    assert R.metrics(nv, na, Q)["components"] == 2


def test_choice_rules_pick_expected_targets():
    plan, bridges, arts = R.choose(V, ARCS, Q)
    byid = {p[0]: p for p in plan}
    assert arts == ["B"] and byid[2][3] == "B" and byid[7][3] == "metro"
    assert byid[1][3] in "ACD" and 5 in byid and 6 in byid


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
