# 7. Resilience interventions (Part B draft, 2026-12-03)

All numbers come from `python src/analysis/resilience.py` (saved in `data/derived/resilience_output.txt` and `resilience_results.csv`). Costs use a boarding penalty of P = 3 min. The code is tested on a hand-checked toy graph (`tests/test_resilience.py`, 6 tests).

## 7.1 Design

Seven interventions were applied one at a time to the baseline graph (100 vertices, 196 arcs). A stated rule picked each target from the real data, so none was chosen by hand:

| # | Intervention | Rule for the target |
|---|---|---|
| 1 | Non-critical vertex closure | Non-articulation vertex with most neighbours |
| 2 | Critical vertex closure | Articulation point cutting off the most vertices |
| 3 | Critical connection closure | Bridge (all arcs between its two ends) cutting off the most vertices |
| 4 | Non-critical connection closure | Non-bridge connection used by the most baseline question routes |
| 5 | Direction-specific closure | One direction of the most used reciprocal connection; the reverse stays open |
| 6 | Weight increase | All arcs of the most used connection take 3x the minutes |
| 7 | Mode closure | All Metro arcs |

Metrics: weak components and the largest one (undirected projection), baseline route pairs lost (ordered pairs reachable before and not after, counting only vertices still open), mean cost over pairs reachable both before and after, and the cost of Q1 to Q4.

**Baseline:** 1 component; 7,018 of 9,900 ordered pairs are reachable (70.9%), because one-way bus arcs make many directed pairs unreachable. Q1 to Q4 cost 22.73, 35.99, 36.14 and 28.87 min.

## 7.2 Results

| # | Target | Components (largest) | Pairs lost (% of 7,018) | Mean cost change | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|
| base | none | 1 (100) | 0 | | 22.73 | 35.99 | 36.14 | 28.87 |
| 1 | B055 vertex | 1 (99) | 266 (3.8%) | +0.34 | 22.73 | 37.12 | 37.27 | 28.87 |
| 2 | B029 vertex (articulation) | 2 (82) | 2,597 (37.0%) | +0.34 | 22.73 | unreachable | unreachable | 33.85 |
| 3 | B029-B034 (bridge) | 2 (83) | 1,292 (18.4%) | 0.00 | 22.73 | 35.99 | 36.14 | 28.87 |
| 4 | B016-B078 connection | 1 (100) | 1,410 (20.1%) | +0.26 | 22.73 | unreachable | unreachable | 33.85 |
| 5 | B054 to B058 only | 1 (100) | 0 | +0.55 | 22.73 | 38.44 | 38.59 | 28.87 |
| 6 | B016-B078 x3 minutes | 1 (100) | 0 | +0.32 | 22.73 | 37.39 | 37.54 | 30.27 |
| 7 | all Metro arcs | 4 (97) | 489 (7.0%) | +1.49 | unreachable | 35.99 | 36.14 | 28.87 |

The mean cost columns are not comparable between rows, because each row averages over a different set of surviving pairs (for example 16.55 for row 2 against 19.52 for row 1). Compare a row only with its own "before" value.

## 7.3 Findings

1. **The bus corridor is the weak point.** Closing the articulation point B029 disconnects 17 vertices from the main network (components 1 to 2, largest 82 of 99 remaining) and loses 37.0% of reachable pairs, the largest effect of the seven. Closing the bridge B029-B034 cuts off 17 vertices as well (largest 83) and loses 18.4%.
2. **Undirected analysis understates fragility.** Interventions 1 and 4 leave the undirected projection connected (1 component), yet they remove 3.8% and 20.1% of reachable pairs, and intervention 4 makes Q2 and Q3 unreachable. Direction is lost in the simple undirected projection used for bridges and articulation points, so a connection that is not a bridge there can still be a single point of failure for one-way bus travel. This is a main reason for reporting directed route loss next to the cut-vertex analysis.
3. **A direction-specific closure is cheap to see and costly to ignore.** Closing only B054 to B058 loses no pair and no connectivity, but raises Q2 by 2.45 min (6.8%) and Q3 by the same, since the traffic reroutes.
4. **Slowing is milder than closing.** Making B016-B078 three times slower costs Q2 +1.40 min and Q4 +1.40 min, while closing it makes Q2 and Q3 unreachable and costs Q4 +4.98 min. Closure is the worse case, with a gap of 20% of all pairs against none.
5. **Mode closure.** Without Metro, 489 pairs (7.0%) are lost and 3 vertices are cut off, because they have no connection except by Metro (components 1 to 4). Q1 becomes unreachable because its destination is a Metro station, so that figure is not a rerouting result. Q2 to Q4 do not use Metro and are unchanged.
6. **Rail-only trips are robust to the bus interventions.** Q1 is unchanged in interventions 1 to 6.

## 7.4 Caveats

- **Intervention 2 closes the destination of Q2 and Q3** (B029 is Charles St & Lombard St), so their "unreachable" result is trivially true. The informative number for that intervention is the 37.0% pair loss and Q4 (+4.98 min).
- Interventions 2 and 3 cut off the same group of 17 vertices. Which vertices they are (probably an end of a bus route, so partly a study-box boundary effect) is **TO VERIFY**, using `data/derived/bridges_articulation.csv`.
- The script prints a "possible boundary artefact" flag on intervention 7 because three vertices are cut off. That flag does not apply here: the cause is dependence on the Metro mode, not the study box.
- Each intervention is a single failure. Combined failures are not tested. The targets are rule-chosen from this sample of three bus routes, so they are not a ranking of the real network.
- Costs include the assumed P = 3 min boarding penalty, which is not measured.
