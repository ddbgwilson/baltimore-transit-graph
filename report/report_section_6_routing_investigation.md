# 6. Self-designed routing investigation (Part B draft, 2026-12-03)

All numbers come from `python src/analysis/run_routing_questions.py` on `data/questions.csv` and are saved in `data/derived/routing_results.csv` (24 rows). Every route total was recomputed from a fresh read of `data/edges.csv`, and all 24 recomputed totals match. On all four questions the unconstrained P=0 route also agrees with plain Dijkstra on the vertex graph.

## 6.1 What counts as a transfer, and how waiting is modelled

- **Label.** An arc's label is its mode plus its service (for example `bus|54 State Center - Carney/Hillendale`). Walking arcs are not transit.
- **Boarding.** A transit arc whose label differs from the arc before it. The start counts as no label, so the first transit arc is a boarding. A walking arc resets the label, so riding, walking and riding the same service again is two boardings. Changing from bus 54 to bus 154 is a boarding even though the physical link is the same.
- **Transfers** = boardings - 1 (never below 0).
- **Cost** = ride and walk minutes + P x boardings. P is a boarding (waiting) penalty, charged at every boarding including the first. Walking never pays it.
- **Limit.** K = maximum transfers, so boardings <= K + 1.
- **Scenarios.** P = 0 (pure schedule), P = 3 and P = 8 minutes. These are **assumed values**, not measured headways.

## 6.2 Method

Dijkstra runs on an expanded state graph. With a limit K the state is (vertex, service of the last arc, boardings so far), and boardings never exceed K + 1. Without a limit the boardings count is not tracked. The existing priority-queue Dijkstra is reused unchanged: every expanded arc costs w or w + P, which is non-negative, so the non-negative-weight argument still holds. Size is about V x L x (K + 2) states for L services, which is a few thousand states here.

**Why plain Dijkstra on the vertex graph is not enough.** The cost of reaching a vertex does not say what can be done next. Two routes to the same vertex can be riding different services (continuing is free of penalty) and can have used different numbers of boardings (which limits what is allowed later). So the cheapest route to a vertex need not be a prefix of the best route that meets the limit.

*Counterexample (tested in `tests/test_constrained_routing.py`).* Arcs A to B (1 min, service s1), B to C (1, s2), C to D (1, s3), A to C (4, s5), A to D (10, s4). Plain Dijkstra gives A, B, C, D at 3 min, which needs 2 transfers. With at most 1 transfer the answer is A, C, D at 5 min, and with at most 0 transfers it is A, D at 10 min. Neither shares its second vertex with the plain answer, and with P = 3 the best route is A, C, D at 11 min.

**Determinism.** Arcs are visited in sorted order, heap ties break by state, and among equal-cost end states the route with the fewest boardings is returned.

## 6.3 Question selection

Candidates were all ordered pairs among 16 rail stations and the 12 busiest bus stop areas. A pair was eligible when its unconstrained route cost at least 5 minutes and needed at least 1 transfer. Each question comes from a different category, ranked by how strongly the transfer limit and the penalty change the answer (`data/derived/question_candidates.txt` lists the runners-up).

| Question | Origin to destination | Category and reason |
|---|---|---|
| Q1 | Hamburg Street (light rail) to Johns Hopkins Metro | Rail to rail across modes. The only way to change modes on foot is the two walking transfers, so the route depends on the transfer model. |
| Q2 | North Avenue (light rail) to Charles St & Lombard St | Rail to bus. A long cross-network trip with a large gap between the unconstrained and constrained answers. |
| Q3 | Charles St & Penn Station to Charles St & Lombard St | Bus to bus. Tests whether bus-only travellers face the same pattern. |
| Q4 | 20th St & Curtain Ave to Hamburg Street | Directional asymmetry. The reverse trip is unreachable, so it tests the effect of one-way bus arcs. |

## 6.4 Results (minutes; transfers in brackets)

| Scenario | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| Unconstrained, P = 0 | 15.66 (2) | 28.30 (4) | 28.45 (4) | 22.87 (3) |
| At most 0 transfers | no route | no route | no route | no route |
| At most 1 transfer | 16.73 (1) | 29.99 (1) | 30.14 (1) | 22.87 (1) |
| At most 2 transfers | 15.66 (2) | 29.99 (1) | 30.14 (1) | 22.87 (1) |
| Unconstrained, P = 3 | 22.73 (1) | 35.99 (1) | 36.14 (1) | 28.87 (1) |
| Unconstrained, P = 8 | 32.73 (1) | 45.99 (1) | 46.14 (1) | 38.87 (1) |

Routes (service runs with hop counts):

- **Q1, P = 0:** light rail x3, walk, bus 154 x1, walk, Metro x3. At most 1 transfer: light rail x4, walk, Metro x3.
- **Q2, P = 0:** light rail x2, walk, bus 54 x1, walk, Metro x1, walk, bus 54 x14, bus 154 x5. At most 1 transfer: light rail x2, walk, bus 54 x26.
- **Q3, P = 0:** walk, light rail x2, walk, bus 54 x1, walk, Metro x1, walk, bus 54 x14, bus 154 x5. At most 1 transfer: walk, light rail x2, walk, bus 54 x26.
- **Q4, P = 0:** bus 54 x11, bus 154 x6, bus 54 x1, walk, light rail x3. At most 1 transfer: bus 54 x18, walk, light rail x3.

## 6.5 Findings

1. **No question has a route with 0 transfers.** Each needs at least a walk or a change of service, which is a boarding, so a limit of 0 is infeasible for all four.
2. **Extra transfers buy almost nothing when waiting is free.** The P = 0 route beats the 1-transfer route by 1.07 min (6.4%) in Q1, 1.69 min (5.6%) in Q2 and Q3, and by less than 0.01 min in Q4, where the displayed costs are identical. In Q2 and Q3 the extra transfers are a zig-zag between walking, a bus hop, a Metro hop and a bus again. In Q4 the extra transfers are switches between bus 54 and bus 154 along the same links.
3. **A small penalty removes them.** Using the 1-transfer route as the alternative, the P = 0 route stops being the best once P exceeds about 1.07 min (Q1), 0.56 min (Q2, Q3) and 0.01 min (Q4). These are upper bounds on the switching point, because an intermediate route might win earlier. At P = 3 and P = 8 every question uses the same route as its 1-transfer solution, so the conclusion that the 1-transfer route is best does not depend on which penalty is chosen above about 1.1 min. This is the evidence that unconstrained Dijkstra alone is insufficient: it reports routes with up to 4 transfers that no traveller would choose.
4. **A limit of 2 transfers changes the answer only in Q1.** In Q2 to Q4 the best route under K = 2 already has 1 transfer.
5. **Direction matters (Q4).** The trip from 20th St & Curtain Ave to Hamburg Street takes 22.87 min, while the reverse is unreachable on this graph.

## 6.6 Validation

- A hand-worked 4-vertex table (costs for K = 0, 1, 2 and none, at P = 0, 2, 3).
- Rule tests: continuing a service costs one boarding, walking resets the service, changing service on the next link is a transfer, walking-only routes pay no penalty, invalid input is rejected, and the independent recomputation detects a broken chain of legs.
- 25 seeded random graphs (seeds 0 to 24) checked against a separately coded oracle that enumerates every simple path, for K in none, 0, 1, 2 and P in 0, 3, 8, over all vertex pairs. All agree.
- Conditional metamorphic checks on seeded graphs (seeds 100 to 124): raising K never increases cost, raising P never decreases cost, and P = 0 with no limit equals plain Dijkstra.
- Mutation check: four deliberate bugs (every transit arc a boarding, transfer cap off by one, walking counted as transit, penalty never charged) were each caught by 2 to 5 failing tests.

## 6.7 Limitations

- Waiting is an assumed penalty (0, 3 and 8 min), not a measured headway. P = 0 ignores waiting entirely.
- The model treats consecutive arcs of the same service as one continuous ride. The edge table does not record trip or direction, so this is an assumption that has not been checked.
- Only three bus routes (51, 54, 154) are in the graph, and there are no walking links between bus stops, only rail-to-rail and rail-to-bus links. Long ride times (for example the 26 consecutive hops of bus 54 in Q2 and Q3) therefore describe this graph, not the whole transit system.
- Q2 and Q3 share a destination and the same final bus segment, so they read as two views of one corridor, not independent evidence.
- The unreachable reverse trip in Q4 probably comes partly from the study boundary, because the origin appears to be a stop where bus 54 enters the box. Confirm this by checking whether any arc in `edges.csv` ends at B002 (**TO VERIFY**).
- Results are deterministic and use no random numbers.
