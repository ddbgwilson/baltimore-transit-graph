# 8. Uncertainty experiments (Part B draft, 2026-12-03)

All numbers come from `python src/analysis/uncertainty.py` (saved in `data/derived/uncertainty_output.txt` and `uncertainty_results.csv`). The code is tested on a hand-checked toy graph (`tests/test_uncertainty.py`, 3 tests).

## 8.1 Design

Two uncertain inputs were varied one at a time. The reference is P = 3 min with no disruption.

- **Sweep A, time and wait scenario:** boarding penalty P = 0 (schedule only), 3 (typical wait) and 8 min (long wait). These are assumed values, not measured headways.
- **Sweep B, disruption magnitude:** the minutes on the most used connection, B016-B078 (used by 3 of the 4 baseline question routes), multiplied by 1.5 (minor), 2 (moderate) and 3 (severe), at P = 3.

## 8.2 Results (minutes; boardings in brackets)

| Setting | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| A: P = 0 | 15.66 (3) | 28.30 (5) | 28.45 (5) | 22.87 (4) |
| **Reference: P = 3** | 22.73 (2) | 35.99 (2) | 36.14 (2) | 28.87 (2) |
| A: P = 8 | 32.73 (2) | 45.99 (2) | 46.14 (2) | 38.87 (2) |
| B: x1.5 | 22.73 (2) | 36.34 (2) | 36.49 (2) | 29.22 (2) |
| B: x2 | 22.73 (2) | 36.69 (2) | 36.84 (2) | 29.57 (2) |
| B: x3 | 22.73 (2) | 37.39 (2) | 37.54 (2) | 30.27 (2) |

Cost range across each sweep (largest minus smallest of the three settings): sweep A is 17.07, 17.69, 17.69 and 16.00 min for Q1 to Q4. Sweep B is 0.00, 1.05, 1.05 and 1.05 min.

## 8.3 Findings

1. **The wait assumption dominates.** Moving P from 0 to 8 changes every cost by 16 to 18 min, which is about 15 to 17 times the 1.05 min spread the three disruption magnitudes cause for Q2 to Q4 (and Q1 does not move at all). The headline answers depend more on how long a traveller waits than on how bad the disruption is.
2. **The route is stable once P is positive.** At P = 3 and P = 8 the same route is chosen for all four questions, so only P = 0 (which accepts extra boardings to save under 2 min, see section 6) differs. For Q1, Q2 and Q3 the P = 0 route also has a different vertex list. For Q4 the vertex list is the same at every P, and only the services change (4 boardings at P = 0, 2 at P = 3), which is why the table's "route changed" column for Q4 reads False at P = 0.
3. **Cost rises linearly with the slowdown.** Q2, Q3 and Q4 each gain 0.35, 0.70 and 1.40 min at x1.5, x2 and x3, so the connection costs about 0.70 min (0.35 / 0.5). Q1 does not use it and is unchanged. The 3 magnitudes never changed a route.
4. **No reroute is possible for Q2 and Q3.** Closing the same connection made them unreachable (section 7, intervention 4), so a slowdown of any size leaves them on the same route. The step from slowdown to closure is a cliff, from +1.40 min to no route.
5. **Q4 has an alternative.** Closing the connection raised Q4 by 4.98 min (section 7). If that alternative route is unaffected, Q4 would only switch to it once the added minutes pass 4.98, which is a multiplier of about 8.1 (1 + 4.98 / 0.70). This is a derived bound, not a run.

## 8.4 Caveats

- Only one connection was disrupted. It is short (about 0.70 min), so the three magnitudes are small in absolute minutes. The closure result in section 7 is the stronger disruption test. The 0.70 min figure is inferred from the output and is **TO VERIFY** in `data/edges.csv`.
- The grid of both factors together was not run. The factors were changed one at a time, as specified, so any interaction is untested.
- P = 0, 3 and 8 min are assumptions. A measured headway would replace them.
- Costs are single numbers per setting with no spread, since the model is deterministic.
