# 2. Mathematical graph formulation (Part A draft, 2026-12-03)

All numbers come from `python src/graph/model.py` on `data/vertices.csv` and `data/edges.csv` (also saved in `data/derived/model_stats.json`). Replace nothing by hand: if the data change, rerun the script and update this section.

## 2.1 Formal definition

The network is a directed weighted graph G = (V, E, w).

- **Vertices.** V is the set of 100 vertices: 6 Metro stations, 10 Light Rail stations and 84 bus stop areas. Each has a unique ID, a name, a type, its mode and a documented location (`vertices.csv`).
- **Arc records.** An arc record is one row of `edges.csv`: a directed travel connection from u to v on one mode and one service. There are 196 arc records.
- **Weight.** w(a) is travel time in **minutes**, with w(a) >= 0. Zero weights are allowed (there is one). Negative weights are invalid, and the loader rejects them.
- **Directed arcs of G.** E is the set of distinct ordered pairs (u, v) that have at least one arc record. |E| = 158.
- **Physical connection.** A physical connection is an unordered pair {u, v} with at least one arc record in either direction. A two-way link counts once. There are 124 physical connections: 107 transport and 17 walking. The transport count is the one used for the 50-connection minimum.
- **Parallel services.** Several arc records can share the same ordered endpoints, such as bus routes 54 and 154 on one segment. They stay as separate records in the adjacency list, and the pair counts once in E and once as a physical connection. 134 bus arc records collapse to 96 ordered bus pairs, so 38 records are parallel extras.
- **Missing-edge convention.** If no arc record exists from u to v, then w(u, v) = infinity in the matrix. The diagonal is 0.
- **Transfers.** A transfer is an explicit arc with mode `walk`. There are 2 rail-to-rail transfers (Lexington Market, State Center) and 15 rail-to-bus access links, so 17 walking connections and 34 arc records. Walking times are estimates. **Waiting time is not included in any weight**; it is handled in the routing analysis (section 6) by a penalty or an expanded state.

## 2.2 Counts reported separately

| Quantity | Value |
|---|---|
| Vertices | 100 |
| Arc records (directed, with parallel services) | 196: bus 134, walk 34, light rail 18, Metro 10 |
| Distinct ordered pairs (directed arcs of G) | 158 |
| Physical connections, total | 124 |
| Physical connections, transport only | 107 |
| Physical connections by mode | bus 93, walk 17, light rail 9, Metro 5 |
| Reciprocal ordered pairs | 34 |
| Parallel-service links (2 or more services) | 38 |
| Zero-weight arcs | 1 |

## 2.3 Density and connectivity

For n = 100 vertices:

- **Directed density**, on the distinct ordered pairs: |E| / (n(n-1)) = 158 / 9,900 = **0.0160**.
- **Undirected density**, on the simple undirected projection: |P| / (n(n-1)/2) = 124 / 4,950 = **0.0251**.
- **Weak connectivity.** The directed graph is **weakly connected**: 1 component of size 100. This is the only connectivity claim made here. Strong connectivity is not reported.
- **Independent cycles** (E - V + C on the projection): 124 - 100 + 1 = 25. Cycles are what make non-bridge links and rerouting possible.

## 2.4 Representations and how parallel services appear

Both representations are generated from the same two tables by the same loader, so they cannot disagree.

- **Adjacency list** (`data/derived/adjacency_list.csv`). One entry per arc record, sorted by (from, to, mode, service, edge ID) so every run gives the same order. It keeps mode and service, which the transfer-constrained routing needs.
- **Adjacency matrix** (`adjacency_matrix_min_weight.csv`). Entry W[u][v] is the **minimum weight over all parallel arc records from u to v**, so parallel services are collapsed to their fastest one. A second matrix (`adjacency_matrix_arc_count.csv`) stores how many records were collapsed into each entry. The matrix therefore loses mode and service identity, and it is only suitable for questions that ignore which service is used.
- **Undirected projection.** The projection collapses direction and duplicate endpoint pairs: 196 arc records become 124 undirected pairs. **Lost details:** direction, mode, service identity, number of parallel services, and per-arc weights (the minimum is kept per pair). Bridge and articulation analysis (sections 3 and 7) uses this projection only.

## 2.5 Storage cost

| Representation | Entries | Growth |
|---|---|---|
| Adjacency matrix (weights) | 10,000 cells (20,000 with the count matrix) | O(V^2) |
| Adjacency list (all arc records) | 196 entries plus 100 list heads | O(V + A) |
| Adjacency list (distinct ordered pairs) | 158 entries | O(V + E) |
| Projection list | 248 entries (2 per physical connection) | O(V + P) |

The matrix needs about **51 times** as many cells as the list has entries (10,000 / 196). Entries are counted rather than bytes, because the byte cost depends on the language and number type.

## 2.6 Justification of direction and sparsity

**Direction is kept because the data are not symmetric.**

- All Metro (10 records), Light Rail (18) and walking (34) arc records have a reverse arc on the same mode.
- Of the 134 bus arc records, **127 have no reverse arc**. Only 3 bus pairs are reciprocal (96 ordered bus pairs minus 93 physical bus connections).
- Treating the bus network as undirected would invent return links that no scheduled trip provides. The data notes list likely causes (opposite directions stopping at different intersections, one-way streets), which are **not yet confirmed**.

**Sparsity justifies the adjacency list as the primary structure.**

- Directed density is 1.6% and undirected density is 2.5%.
- The mean degree is 2.48 and the maximum is 6, with 8 degree-1 vertices.
- A graph with this few links per vertex stores almost nothing in most matrix cells. The matrix is kept for O(1) arc lookup, for checking against the list, and because the assignment requires both.

## 2.7 Caveats to state in the report

- Weights are scheduled run times pooled over all trips, not measured times.
- Bus stops on both sides of an intersection are merged into one vertex, which is a modelling assumption.
- Skip-stop patterns can create arcs that jump over intermediate stops. In the undirected projection these show up as extra links, so cycle counts and bridge results must be read with that in mind.
- Degree-1 vertices may be routes cut off by the study boundary, so bridges next to them are boundary artefacts.

See `data/DATA_NOTES.md` for provenance, exclusions and the open verification items.
