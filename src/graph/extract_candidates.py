"""Part A: extract candidate arcs and counts from raw GTFS feeds.

Reads data/raw/<mode>/{stops,trips,stop_times}.txt.
An arc (u, v) exists when v directly follows u in some scheduled trip.
Travel time = arrival at v minus departure from u, in minutes (published
schedule values, so provenance type is 'published-derived').
"""
import csv
import os
import statistics
from collections import defaultdict

RAW = os.path.join("data", "raw")
OUT = os.path.join("data", "derived")
MODES = {"metro": "metro", "light-rail": "light_rail", "local-bus": "bus"}


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def to_min(t):
    t = (t or "").strip()
    if not t:
        return None
    h, m, s = t.split(":")          # GTFS hours can exceed 24
    return int(h) * 60 + int(m) + int(s) / 60


def process(folder, mode):
    base = os.path.join(RAW, folder)
    needed = ["stops.txt", "trips.txt", "stop_times.txt"]
    missing = [n for n in needed if not os.path.exists(os.path.join(base, n))]
    if missing:
        print(f"[{mode}] MISSING FILES: {missing}")
        return

    stops = {r["stop_id"]: r["stop_name"]
             for r in read_csv(os.path.join(base, "stops.txt"))}
    trip_route = {r["trip_id"]: r["route_id"]
                  for r in read_csv(os.path.join(base, "trips.txt"))}

    by_trip = defaultdict(list)
    for r in read_csv(os.path.join(base, "stop_times.txt")):
        by_trip[r["trip_id"]].append((
            int(r["stop_sequence"]), r["stop_id"],
            to_min(r["arrival_time"]), to_min(r["departure_time"])))

    durations = defaultdict(list)
    routes_on = defaultdict(set)
    skipped = 0
    for trip, rows in by_trip.items():
        rows.sort()
        for a, b in zip(rows, rows[1:]):
            u, v = a[1], b[1]
            if u == v:
                continue
            dep = a[3] if a[3] is not None else a[2]
            arr = b[2] if b[2] is not None else b[3]
            if dep is None or arr is None or arr - dep < 0:
                skipped += 1
                continue
            durations[(u, v)].append(arr - dep)
            routes_on[(u, v)].add(trip_route.get(trip, ""))

    os.makedirs(OUT, exist_ok=True)
    out_path = os.path.join(OUT, f"candidate_arcs_{mode}.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "from_id", "from_name", "to_id", "to_name",
                    "routes", "n_trips", "median_min", "min_min", "max_min"])
        for (u, v) in sorted(durations):
            d = durations[(u, v)]
            w.writerow([mode, u, stops.get(u, ""), v, stops.get(v, ""),
                        "|".join(sorted(routes_on[(u, v)])), len(d),
                        round(statistics.median(d), 2),
                        round(min(d), 2), round(max(d), 2)])

    arcs = set(durations)
    physical = {frozenset(p) for p in arcs}
    used = {s for p in arcs for s in p}
    print(f"[{mode}] stops in file: {len(stops)} | stops used in arcs: "
          f"{len(used)} | directed arcs: {len(arcs)} | "
          f"physical connections (undirected pairs): {len(physical)} | "
          f"skipped pairs (missing/negative times): {skipped}")
    print(f"        wrote {out_path}")


if __name__ == "__main__":
    for folder, mode in MODES.items():
        process(folder, mode)