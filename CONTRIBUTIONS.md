# Contributions

This project was done by one student (GitHub account `ddbgwilson`) who split the work into two
roles, Part A and Part B, each on its own branch, so that the interfaces between the parts had
to be written down. There was no second person. The roles below describe what each part owns.
All commits are by the same account and were made on 3 December 2026.

## Part A: data and graph model (branch `part-a-data-app`, merged by pull request #1)

- Raw GTFS feeds (MDOT MTA Metro, Light Rail, Local Bus) and the source log
- Study region, station merging, bus corridor selection
- Canonical tables `vertices.csv`, `edges.csv`, `excluded_links.csv`, dataset quality check
- Graph model (`src/graph/model.py`), adjacency list and matrices, `DATA_NOTES.md`
- Report section 2 (graph formulation)

Commits: 630e53e, fe5d7af, 67d6b7c, 9d86618, 808d3e8, 3417e36, d5b5821, a707762

## Part B: algorithms, routing and analysis (branch `part-b-algorithms`)

- BFS, DFS, priority-queue Dijkstra, bridges and articulation points, written by hand
  (`src/algorithms/`) and the adapter to Part A's model
- Tests: 8 hand-checked edge-case graphs, 25 seeded random graphs against a separately coded
  oracle, metamorphic and adversarial tests (`tests/`)
- Transfer-constrained routing on an expanded state graph, the four routing questions (item 6)
- Resilience interventions (item 7) and uncertainty experiments (item 8)
- Interactive app (`app/`)
- Report sections 6, 7 and 8

Commits: ecc56b7, b9357c1, 7f630a3, c7807db, 5d35f9d, 8261ae9, 7750aee, ee7295e

## Interface between the parts

Part A hands over `data/vertices.csv` and `data/edges.csv` and the `Graph` class
(`load_graph`). Part B only reads these through `src/algorithms/adapters.py`. Weights are
minutes at 0 or more, walking arcs are transfers, waiting time is not in any weight.

## Tools and assistance

Claude (Anthropic) was used as an assistant to draft code and report text, and to suggest tests.
The author downloaded the data, ran every script and test on their own computer, and checked the
outputs. **Edit this paragraph to match your course's rules on AI assistance.**
