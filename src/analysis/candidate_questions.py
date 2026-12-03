"""Part B: propose routing questions from the real graph using stated criteria (item 6).

Run from the project root:  python src/analysis/candidate_questions.py
Writes data/questions_draft.csv and data/derived/question_candidates.txt.

Candidates are all ordered pairs among "anchor" vertices: every rail station plus the 12 bus stop
areas with the most neighbours. A pair is eligible when the unconstrained route (no limit,
penalty 0) costs at least 5 min and needs at least 1 transfer, so it is not a one-hop trip.
Categories:
  A  rail to rail across modes (Metro <-> Light Rail)
  B  bus to rail (either direction)
  C  bus to bus
  D  directional asymmetry (one-way bus arcs make A->B differ from B->A)
Score for A, B and C = 10 * (number of limits K in {0, 1, 2} that make the route slower or
infeasible) + 10 * (1 if an 8 min boarding penalty cuts the number of boardings) + transfers.
Score for D = the cost gap between the two directions (60 if one direction is unreachable).
Review the draft, edit if you disagree, then copy it to data/questions.csv.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "algorithms"))

import adapters  # noqa: E402
import routing  # noqa: E402

INF = routing.INF
EPS = 1e-9
TOP_BUS = 12
SCEN = {"base": (None, 0.0), "k0": (0, 0.0), "k1": (1, 0.0), "k2": (2, 0.0), "p8": (None, 8.0)}
CAT_A, CAT_B, CAT_C, CAT_D = ("A rail to rail across modes", "B bus to rail",
                              "C bus to bus", "D directional asymmetry")


def fmt(x):
    return "infeasible" if x is None else f"{x:.1f}"


def main(data_dir="data"):
    g = adapters.load(data_dir)
    uadj = adapters.simple_undirected(g)
    solver = routing.Solver(g.ids, g.arcs)
    modes = {v: g.vertex[v]["modes"] for v in g.ids}
    name = lambda v: f"{v} {g.vertex[v]['name']}"
    rail = [v for v in g.ids if modes[v] in ("metro", "light_rail")]
    bus = [v for v in g.ids if modes[v] == "bus"]
    top_bus = sorted(bus, key=lambda v: (-len(uadj[v]), v))[:TOP_BUS]
    anchors = rail + top_bus
    res = {s: {k: solver.run(s, K, P) for k, (K, P) in SCEN.items()} for s in anchors}

    cands = {CAT_A: [], CAT_B: [], CAT_C: [], CAT_D: []}
    cost = {}
    for s in anchors:
        for t in anchors:
            if s == t:
                continue
            base = res[s]["base"].route(t)
            cost[(s, t)] = base["cost"] if base else INF
            if base is None or base["cost"] < 5 or base["transfers"] < 1:
                continue
            ms, mt = modes[s], modes[t]
            if {ms, mt} == {"metro", "light_rail"}:
                cat = CAT_A
            elif ms == "bus" and mt == "bus":
                cat = CAT_C
            elif "bus" in (ms, mt):
                cat = CAT_B
            else:
                continue
            kc = {}
            for k, key in ((0, "k0"), (1, "k1"), (2, "k2")):
                r = res[s][key].route(t)
                kc[k] = None if r is None else r["cost"]
            bite_k = sum(1 for k in kc if kc[k] is None or kc[k] > base["cost"] + EPS)
            p8 = res[s]["p8"].route(t)
            bite_p = 1 if p8["boardings"] < base["boardings"] else 0
            if bite_k + bite_p == 0:
                continue
            cands[cat].append({"s": s, "t": t, "c0": base["cost"], "t0": base["transfers"],
                               "b0": base["boardings"], "kc": kc, "b8": p8["boardings"],
                               "score": 10 * bite_k + 10 * bite_p + base["transfers"]})
    for s, t in sorted(p for p in cost if p[0] < p[1]):
        a, b = cost[(s, t)], cost[(t, s)]
        if a == INF and b == INF:
            continue
        gap = 60.0 if (a == INF or b == INF) else abs(a - b)
        if gap < 3:
            continue
        if a == INF or b == INF:
            o, d = (s, t) if b == INF else (t, s)
        else:
            o, d = (s, t) if a >= b else (t, s)
        cands[CAT_D].append({"s": o, "t": d, "c0": cost[(o, d)], "rev": cost[(d, o)],
                             "score": gap})

    lines = [f"Anchors: {len(rail)} rail stations + {len(top_bus)} busiest bus stop areas",
             "Criteria: unconstrained route >= 5 min and >= 1 transfer; see the script docstring.", ""]
    draft = []
    used = set()
    for cat in (CAT_A, CAT_B, CAT_C, CAT_D):
        ranked = sorted(cands[cat], key=lambda c: (-c["score"], -c["c0"], c["s"], c["t"]))
        lines.append(f"== {cat}: {len(ranked)} eligible pairs, top 5 ==")
        if not ranked:
            lines.append("   (none eligible)")
        for c in ranked[:5]:
            if cat == CAT_D:
                rev = "unreachable" if c["rev"] == INF else f"{c['rev']:.1f} min"
                lines.append(f"   {name(c['s'])} -> {name(c['t'])} | {c['c0']:.1f} min vs {rev} back")
            else:
                lines.append(f"   {name(c['s'])} -> {name(c['t'])} | {c['c0']:.1f} min, "
                             f"{c['t0']} transfers | K0/K1/K2: {fmt(c['kc'][0])}/{fmt(c['kc'][1])}/"
                             f"{fmt(c['kc'][2])} | boardings {c['b0']} -> {c['b8']} at P=8")
        pick = next((c for c in ranked if frozenset((c["s"], c["t"])) not in used), None)
        if pick:
            used.add(frozenset((pick["s"], pick["t"])))
            if cat == CAT_D:
                rev = "unreachable" if pick["rev"] == INF else f"{pick['rev']:.1f} min"
                why = (f"{cat}. Costs {pick['c0']:.1f} min in this direction and {rev} in the "
                       f"reverse direction, so it tests the effect of one-way bus arcs.")
            else:
                kc = pick["kc"]
                why = (f"{cat}. The unconstrained route takes {pick['c0']:.1f} min with "
                       f"{pick['t0']} transfers. Capping transfers at 0/1/2 gives {fmt(kc[0])}/"
                       f"{fmt(kc[1])}/{fmt(kc[2])} min, and an 8 min boarding penalty changes "
                       f"boardings from {pick['b0']} to {pick['b8']}.")
            draft.append({"question_id": f"Q{len(draft) + 1}", "origin_id": pick["s"],
                          "destination_id": pick["t"], "category": cat, "justification": why})
        lines.append("")
    with open(os.path.join(data_dir, "questions_draft.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["question_id", "origin_id", "destination_id",
                                          "category", "justification"])
        w.writeheader()
        w.writerows(draft)
    lines.append(f"Draft questions written: {len(draft)} (the assignment needs at least 4).")
    for q in draft:
        lines.append(f"   {q['question_id']}: {name(q['origin_id'])} -> {name(q['destination_id'])}"
                     f"  [{q['category']}]")
    os.makedirs(os.path.join(data_dir, "derived"), exist_ok=True)
    with open(os.path.join(data_dir, "derived", "question_candidates.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
