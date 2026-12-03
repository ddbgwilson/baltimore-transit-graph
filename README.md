# Baltimore transit graph (COSC 320 final project)

A weighted directed graph G = (V, E, w) of downtown Baltimore transit (Metro, Light Rail, three bus routes and walking links), built from MDOT MTA GTFS feeds. It has hand-written BFS, DFS, Dijkstra and bridge and articulation-point detection, transfer-constrained routing, resilience and uncertainty experiments, and an interactive app.

- **Team repository:** https://github.com/ddbgwilson/baltimore-transit-graph
- **Part A (data and graph model):** Abimbola Olorogun
- **Part B (algorithms, routing, analysis and app):** Drake Wilson
- **Video:** see `video/VIDEO_LINK.txt`

## Requirements and installation

Python 3.9 or newer. There are no packages to install: the project uses only the Python standard library.

1. Unzip the package, or clone the repository, and open a terminal in the project folder.
2. Check Python: `python --version` (on macOS or Linux use `python3`).

## Launch the app

    python app/server.py

Open http://localhost:8000 in a browser. Press Ctrl+C in the terminal to stop. The address only works on the computer where the command is running. To use another port: `python app/server.py 8080`.

## Reproduce all results

    python reproduce.py

This reruns the graph model, the algorithms on the real data, the four routing questions, the resilience and uncertainty experiments, and all 50 tests. It saves the printed output of each step in `results/logs/` and writes the machine-readable manifest `results/results_manifest.json`.

To check that your run gives the same results as the submitted ones:

    python reproduce.py --check

It prints `Outputs identical to the saved manifest: YES` when every output file has the same SHA-256 hash (line endings ignored). The exit code is 0 on success and 1 otherwise.

## Results manifest

`results/results_manifest.json` (schema_version 1) holds: the repository URL, the Python version and platform, the git commit, `all_steps_ok`, test totals, the inputs and outputs with sizes and SHA-256 hashes, each step's command, exit code and log file, and the results themselves (`graph_model_stats`, `routing`, `resilience`, `uncertainty`, `bridges_articulation`). `package_files.json` lists every file in the ZIP with its hash.

## Contents, by deliverable

| Folder or file | Deliverable |
|---|---|
| `report/` | The report (PDF) |
| `video/` | Link to the video |
| `app/` | The interactive app (`server.py`, `index.html`) |
| `data/` | Sources (`source_log.csv`, raw archives in `data/raw/`), tables (`vertices.csv`, `edges.csv`, `excluded_links.csv`), `DATA_NOTES.md`, routing questions (`questions.csv`), generated tables in `data/derived/` |
| `src/graph/` | Data building scripts and the graph model |
| `src/algorithms/` | BFS, DFS, Dijkstra, bridges and articulation points, and the adapter |
| `src/analysis/` | Transfer-constrained routing, routing questions, resilience, uncertainty |
| `tests/` | 50 tests in five files |
| `results/` | Results manifest and the logs of each step |
| `CONTRIBUTIONS.md` | Who did what |
| `reproduce.py`, `make_submission.py` | Reproduce the results; build the ZIP |

## Run one part on its own

    python src/graph/model.py
    python src/analysis/run_routing_questions.py
    python src/analysis/resilience.py
    python src/analysis/uncertainty.py
    python tests/test_edge_cases.py
    python tests/test_random_oracle.py
    python tests/test_constrained_routing.py
    python tests/test_resilience.py
    python tests/test_uncertainty.py

## Notes

- The tables in `data/` were built from the raw archives in `data/raw/` by the scripts in `src/graph/`. `reproduce.py` starts from the built tables, so it does not repeat that step. The sources and retrieval date are in `data/source_log.csv` and the rules in `data/DATA_NOTES.md`.
- Assumed values (waiting penalties of 0, 3 and 8 minutes, the walking-speed estimate) and the items still to verify are listed in the report.
