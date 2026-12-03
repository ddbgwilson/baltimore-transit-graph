"""Part B: uncertainty experiments (item 8).

Run from the project root:  python src/analysis/uncertainty.py
Writes data/derived/uncertainty_results.csv and uncertainty_output.txt.

Factor 1, time/wait scenario (boarding penalty P): P = 0 (schedule only), 3 (typical wait),
8 (long wait). These are assumed values, not measured headways.
Factor 2, disruption magnitude: the minutes of the most used connection (same rule as
resilience.py, chosen at P = 3) are multiplied by 1.5 (minor), 2 (moderate), 3 (severe).
One factor changes at a time: sweep A varies P with no disruption; sweep B varies the
magnitude with P = 3. Reference for both: P = 3, no disruption.
For each question: cost, boardings, and whether the route (vertex list) differs from the
reference route. Also the cost range across each sweep as a sensitivity measure.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "algorithms"))

import resilience as R  # noqa: E402
import routing  # noqa: E402

PENALTIES = [0.0, 3.0, 8.0]
MAGNITUDES = [1.5, 2.0, 3.0]
REF_P = 3.0


def scale(arcs, conn, factor):
    return [dict(a, w=a["w"] * factor) if R.pair(a) == conn else a for a in arcs]


def evaluate(verts, arcs, questions, penalty):
    solver = routing.Solver(verts, arcs)
    out = {}
    for q in questions:
        out[q["question_id"]] = solver.run(q["origin_id"], None, penalty).route(q["destination_id"])
    return out


def main(data_dir="data"):
    import adapters
    g = adapters.load(data_dir)
    verts, arcs = list(g.ids), [dict(a) for a in g.arcs]
    with open(os.path.join(data_dir, "questions.csv"), newline="", encoding="utf-8-sig") as f:
        questions = list(csv.DictReader(f))
    R.P = REF_P
    conn, _ = R.route_use(verts, arcs, questions)
    top = sorted(conn, key=lambda c: (-conn[c], sorted(c)))[0]
    ref = evaluate(verts, arcs, questions, REF_P)
    runs = [("A", f"P={p:g}", arcs, p) for p in PENALTIES] + \
           [("B", f"x{m:g}", scale(arcs, top, m), REF_P) for m in MAGNITUDES]
    lines = [f"Disrupted connection: {sorted(top)} (used by {conn[top]} baseline question routes)",
             f"Reference: P={REF_P:g}, no disruption. Sweep A varies P; sweep B varies the minutes multiplier at P={REF_P:g}.", ""]
    rows, span = [], {}
    for sweep, label, a, p in runs:
        res = evaluate(verts, a, questions, p)
        for qid, r in res.items():
            rr = ref[qid]
            cost = None if r is None else r["cost"]
            changed = (r is None) != (rr is None) or (r is not None and r["vertices"] != rr["vertices"])
            rows.append({"sweep": sweep, "setting": label, "question": qid,
                         "cost_min": "" if cost is None else round(cost, 3),
                         "boardings": "" if r is None else r["boardings"],
                         "route_changed_vs_reference": changed,
                         "change_vs_reference": "" if cost is None or rr is None else round(cost - rr["cost"], 3)})
            span.setdefault((sweep, qid), []).append(cost)
            lines.append(f"{sweep} {label:6s} {qid}: " + ("no route" if r is None else
                         f"{cost:6.2f} min, {r['boardings']} boardings, route changed: {changed}"))
        lines.append("")
    lines.append("Cost range across each sweep (max - min), a sensitivity measure:")
    for (sweep, qid), cs in sorted(span.items()):
        cs = [c for c in cs if c is not None]
        lines.append(f"  sweep {sweep} {qid}: {max(cs) - min(cs):.2f} min" if cs else f"  sweep {sweep} {qid}: no route")
    os.makedirs(os.path.join(data_dir, "derived"), exist_ok=True)
    with open(os.path.join(data_dir, "derived", "uncertainty_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    text = "\n".join(lines)
    with open(os.path.join(data_dir, "derived", "uncertainty_output.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
