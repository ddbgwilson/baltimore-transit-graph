"""Rerun every result in the project and write a machine-readable results manifest.

Run from the project root (needs Python 3.9 or newer, no extra packages):

    python reproduce.py            run everything, write results/results_manifest.json
    python reproduce.py --check    run everything and compare the outputs with the saved manifest
                                   (does not overwrite it). Exit code 1 if anything differs.

Steps: build the graph tables and statistics, run the algorithms on the real data, answer the
routing questions, run the resilience and uncertainty experiments, and run all test files.
Each step's printed output is saved in results/logs/.
Outputs are compared by SHA-256 after converting line endings to \\n, so Windows and Linux agree.
"""
import csv
import datetime
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO_URL = "https://github.com/ddbgwilson/baltimore-transit-graph"
MANIFEST = os.path.join("results", "results_manifest.json")

STEPS = [
    ("graph_model", "python src/graph/model.py"),
    ("algorithms_on_real_data", "python src/algorithms/run_on_real_data.py"),
    ("routing_questions", "python src/analysis/run_routing_questions.py"),
    ("resilience", "python src/analysis/resilience.py"),
    ("uncertainty", "python src/analysis/uncertainty.py"),
    ("test_edge_cases", "python tests/test_edge_cases.py"),
    ("test_random_oracle", "python tests/test_random_oracle.py"),
    ("test_constrained_routing", "python tests/test_constrained_routing.py"),
    ("test_resilience", "python tests/test_resilience.py"),
    ("test_uncertainty", "python tests/test_uncertainty.py"),
]
INPUTS = ["data/vertices.csv", "data/edges.csv", "data/excluded_links.csv", "data/questions.csv",
          "data/source_log.csv"]
OUTPUTS = ["data/derived/adjacency_list.csv", "data/derived/adjacency_matrix_min_weight.csv",
           "data/derived/adjacency_matrix_arc_count.csv", "data/derived/model_stats.json",
           "data/derived/bridges_articulation.csv", "data/derived/routing_results.csv",
           "data/derived/resilience_results.csv", "data/derived/resilience_output.txt",
           "data/derived/uncertainty_results.csv", "data/derived/uncertainty_output.txt"]


def sha256(path, normalize=False):
    with open(path, "rb") as f:
        data = f.read()
    if normalize:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def rel(p):
    return p.replace("\\", "/")


def read_csv(path):
    with open(os.path.join(ROOT, path), newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def git_commit():
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    except OSError:
        return None


def run_step(step_id, command):
    parts = command.split()
    parts[0] = sys.executable
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONHASHSEED="0")
    t0 = time.time()
    r = subprocess.run(parts, cwd=ROOT, capture_output=True, env=env)
    secs = round(time.time() - t0, 2)
    text = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    os.makedirs(os.path.join(ROOT, "results", "logs"), exist_ok=True)
    log = os.path.join("results", "logs", step_id + ".txt")
    with open(os.path.join(ROOT, log), "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace("\r\n", "\n"))
    step = {"id": step_id, "command": command, "exit_code": r.returncode, "seconds": secs,
            "log": rel(log)}
    m = re.findall(r"(\d+)/(\d+) tests passed", text)
    if m:
        step["tests_passed"], step["tests_total"] = int(m[-1][0]), int(m[-1][1])
    return step


def collect(path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return None
    return {"path": path, "bytes": os.path.getsize(full), "sha256_lf": sha256(full, True)}


def main():
    check = "--check" in sys.argv
    old = None
    mpath = os.path.join(ROOT, MANIFEST)
    if os.path.exists(mpath):
        with open(mpath, encoding="utf-8") as f:
            old = json.load(f)
    steps = []
    for sid, cmd in STEPS:
        step = run_step(sid, cmd)
        flag = "ok" if step["exit_code"] == 0 else "FAILED"
        extra = f"  {step['tests_passed']}/{step['tests_total']} tests" if "tests_total" in step else ""
        print(f"[{flag:6s}] {cmd}  ({step['seconds']} s){extra}")
        steps.append(step)
    inputs = [c for c in (collect(p) for p in INPUTS) if c]
    raw_dir = os.path.join(ROOT, "data", "raw")
    if os.path.isdir(raw_dir):
        for name in sorted(os.listdir(raw_dir)):
            if name.endswith(".zip"):
                inputs.append(collect("data/raw/" + name))
    outputs, missing = [], []
    for p in OUTPUTS:
        c = collect(p)
        (outputs if c else missing).append(c or p)
    results = {}
    try:
        with open(os.path.join(ROOT, "data", "derived", "model_stats.json"), encoding="utf-8") as f:
            results["graph_model_stats"] = json.load(f)
        for key, path in (("routing", "data/derived/routing_results.csv"),
                          ("resilience", "data/derived/resilience_results.csv"),
                          ("uncertainty", "data/derived/uncertainty_results.csv"),
                          ("bridges_articulation", "data/derived/bridges_articulation.csv")):
            if os.path.exists(os.path.join(ROOT, path)):
                results[key] = read_csv(path)
    except (OSError, ValueError) as exc:
        print("could not read results:", exc)
    all_ok = all(s["exit_code"] == 0 for s in steps) and not missing
    manifest = {
        "schema_version": 1, "project": "baltimore-transit-graph", "repository": REPO_URL,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python": platform.python_version(), "platform": platform.platform(),
        "git_commit": git_commit(), "all_steps_ok": all_ok, "missing_outputs": missing,
        "tests_total": sum(s.get("tests_total", 0) for s in steps),
        "tests_passed": sum(s.get("tests_passed", 0) for s in steps),
        "inputs": inputs, "steps": steps, "outputs": outputs, "results": results}
    if check:
        if not old:
            print("No saved manifest to compare with (results/results_manifest.json).")
            return 1
        ref = {o["path"]: o["sha256_lf"] for o in old["outputs"]}
        bad = [o["path"] for o in outputs if ref.get(o["path"]) != o["sha256_lf"]]
        bad += [p for p in ref if p not in {o["path"] for o in outputs}]
        print("\nOutputs identical to the saved manifest:", "YES" if not bad else "NO " + ", ".join(bad))
        print("All steps passed:", all_ok, f"({manifest['tests_passed']}/{manifest['tests_total']} tests)")
        return 0 if (not bad and all_ok) else 1
    os.makedirs(os.path.dirname(mpath), exist_ok=True)
    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, sort_keys=False)
        f.write("\n")
    print(f"\nWrote {MANIFEST}. All steps passed: {all_ok}. Tests {manifest['tests_passed']}/{manifest['tests_total']}.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
