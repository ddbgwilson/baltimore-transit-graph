"""Part A: data quality checks on data/vertices.csv and data/edges.csv."""
import csv
import os
from collections import Counter, defaultdict


def rows(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


V = {r["vertex_id"]: r for r in rows(os.path.join("data", "vertices.csv"))}
E = rows(os.path.join("data", "edges.csv"))


def nm(v):
    return f'{v} {V[v]["name"]}'


print("== zero-weight arcs ==")
for e in E:
    if float(e["weight_min"]) == 0:
        print(e["edge_id"], e["mode"], e["service"], "|", nm(e["from_id"]),
              "->", nm(e["to_id"]), "| trips", e["n_trips"])

print("\n== 10 largest weights ==")
for e in sorted(E, key=lambda e: -float(e["weight_min"]))[:10]:
    print(e["weight_min"], e["mode"], e["service"], "|", nm(e["from_id"]),
          "->", nm(e["to_id"]), "| range", e["min_min"], e["max_min"])

print("\n== wide ranges (max - min > 10 min) ==")
wide = [e for e in E if e["max_min"] != "" and float(e["max_min"]) - float(e["min_min"]) > 10]
print("count:", len(wide))
for e in wide[:8]:
    print(e["edge_id"], e["service"], nm(e["from_id"]), "->", nm(e["to_id"]),
          "| median", e["weight_min"], "range", e["min_min"], e["max_min"])

print("\n== arc rows by mode ==")
print(dict(Counter(e["mode"] for e in E)))

print("\n== one-way arcs (no reverse arc in same mode) ==")
arcset = {(e["from_id"], e["to_id"], e["mode"]) for e in E}
oneway = [e for e in E if (e["to_id"], e["from_id"], e["mode"]) not in arcset]
print("count:", len(oneway), dict(Counter(e["mode"] for e in oneway)))
for e in oneway[:8]:
    print(e["edge_id"], e["mode"], e["service"], "|", nm(e["from_id"]), "->", nm(e["to_id"]))

print("\n== parallel services (same physical link and mode, 2+ services) ==")
svc = defaultdict(set)
for e in E:
    svc[(e["physical_id"], e["mode"])].add(e["service"])
multi = {k: s for k, s in svc.items() if len(s) > 1}
print("count:", len(multi))
for (pid, mode), s in list(multi.items())[:5]:
    print(mode, pid, "|", "; ".join(sorted(s)))

print("\n== degree (distinct neighbours) ==")
nb = defaultdict(set)
for e in E:
    nb[e["from_id"]].add(e["to_id"])
    nb[e["to_id"]].add(e["from_id"])
deg = {v: len(nb[v]) for v in V}
print("min", min(deg.values()), "max", max(deg.values()),
      "| degree-1 vertices:", sum(1 for d in deg.values() if d == 1),
      "| isolated:", sum(1 for d in deg.values() if d == 0))

print("\n== walking links (one line per physical link) ==")
seen = set()
for e in E:
    if e["mode"] == "walk" and e["physical_id"] not in seen:
        seen.add(e["physical_id"])
        print(e["weight_min"], "min |", e["service"], "|", nm(e["from_id"]), "<->", nm(e["to_id"]))