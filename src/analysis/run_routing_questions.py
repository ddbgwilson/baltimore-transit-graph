"""Part B: answer the team's routing questions (item 6).

Run from the project root:  python src/analysis/run_routing_questions.py
Reads data/questions.csv (columns: question_id, origin_id, destination_id, category, justification).
Writes data/derived/routing_results.csv.

For each question it solves six scenarios (K = maximum transfers, P = boarding penalty in minutes):
unconstrained P=0, K=0, K=1, K=2 (all P=0), and unconstrained with P=3 and P=8.
Every route total is recomputed from a fresh read of data/edges.csv (no model or solver code).
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "algorithms"))

import adapters  # noqa: E402
import algorithms as alg  # noqa: E402
import routing  # noqa: E402

SCENARIOS = [("unconstrained, P=0", None, 0.0), ("max 0 transfers", 0, 0.0),
             ("max 1 transfer", 1, 0.0), ("max 2 transfers", 2, 0.0),
             ("unconstrained, P=3", None, 3.0), ("unconstrained, P=8", None, 8.0)]
COLS = ["question_id", "scenario", "max_transfers", "boarding_penalty", "cost_min", "boardings",
        "transfers", "ride_minutes", "penalty_minutes", "recomputed_total",
        "recomputed_boardings", "match", "path_ids", "summary"]


def raw_edges(data_dir):
    with open(os.path.join(data_dir, "edges.csv"), newline="", encoding="utf-8-sig") as f:
        return {r["edge_id"]: {"edge_id": r["edge_id"], "u": r["from_id"], "v": r["to_id"],
                               "w": float(r["weight_min"]), "mode": r["mode"],
                               "service": r["service"]} for r in csv.DictReader(f)}


def main(data_dir="data"):
    qpath = os.path.join(data_dir, "questions.csv")
    if not os.path.exists(qpath):
        print(f"{qpath} not found. Run candidate_questions.py, review data/questions_draft.csv, "
              f"then copy it to data/questions.csv.")
        return 1
    g = adapters.load(data_dir)
    solver = routing.Solver(g.ids, g.arcs)
    raw = raw_edges(data_dir)
    wadj = adapters.directed_weighted(g)
    name = lambda v: f"{v} {g.vertex[v]['name']}"
    with open(qpath, newline="", encoding="utf-8-sig") as f:
        questions = list(csv.DictReader(f))
    rows, all_match, plain_ok = [], True, True
    for q in questions:
        s, t = q["origin_id"], q["destination_id"]
        if s not in g.vertex or t not in g.vertex:
            print(f"{q['question_id']}: unknown vertex id {s} or {t}; skipped")
            continue
        print(f"\n{q['question_id']} [{q['category']}] {name(s)} -> {name(t)}")
        print(f"  why: {q['justification']}")
        for scen, K, P in SCENARIOS:
            r = solver.run(s, K, P).route(t)
            base = {"question_id": q["question_id"], "scenario": scen,
                    "max_transfers": "" if K is None else K, "boarding_penalty": P}
            if r is None:
                print(f"  {scen:20s} no route")
                rows.append({**base, "summary": "no route"})
                continue
            total, nb, chain_ok = routing.recompute_cost(r, raw, P)
            match = chain_ok and abs(total - r["cost"]) < 1e-6 and nb == r["boardings"]
            all_match = all_match and match
            print(f"  {scen:20s} {r['cost']:6.2f} min, {r['transfers']} transfers "
                  f"(ride {r['ride_minutes']:.2f} + penalty {r['penalty_minutes']:.2f}), "
                  f"recomputed {total:.2f}, match={match}")
            print(f"  {'':20s} {routing.summarize(r)}")
            rows.append({**base, "cost_min": round(r["cost"], 4), "boardings": r["boardings"],
                         "transfers": r["transfers"], "ride_minutes": round(r["ride_minutes"], 4),
                         "penalty_minutes": r["penalty_minutes"], "recomputed_total": round(total, 4),
                         "recomputed_boardings": nb, "match": match,
                         "path_ids": " ".join(r["vertices"]), "summary": routing.summarize(r)})
        plain, _ = alg.shortest_path(wadj, s, t)
        r0 = solver.run(s, None, 0.0).route(t)
        agree = (r0 is None and plain == alg.INF) or (r0 is not None and abs(r0["cost"] - plain) < 1e-9)
        plain_ok = plain_ok and agree
        print(f"  plain Dijkstra on the vertex graph: {plain:.2f} min, agrees with the "
              f"unconstrained P=0 route: {agree}")
    os.makedirs(os.path.join(data_dir, "derived"), exist_ok=True)
    with open(os.path.join(data_dir, "derived", "routing_results.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"\nQUESTIONS: {len(questions)}  RESULT ROWS: {len(rows)}")
    print(f"ALL RECOMPUTED TOTALS MATCH: {all_match}")
    print(f"PLAIN DIJKSTRA AGREES WITH UNCONSTRAINED P=0 ON EVERY QUESTION: {plain_ok}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "data"))
