"""Part A: compare candidate bus corridors and rail transfer distances."""
import csv
import math
import os
from collections import defaultdict

RAW = os.path.join("data", "raw", "local-bus")
DER = os.path.join("data", "derived")
LAT = (39.270, 39.315)
LON = (-76.640, -76.585)
CANDIDATES = ["54 ", "154 ", "94 ", "51 ", "120 ", "91 ", "CityLink ORANGE"]
SHARE_M = 50
NEAR_M = 150
TRANSFER_M = 600


def rows(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def hav(a, b, c, d):
    r = 6371000
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def main():
    stops = {r["stop_id"]: r for r in rows(os.path.join(RAW, "stops.txt"))}

    def xy(sid):
        s = stops.get(sid)
        try:
            return float(s["stop_lat"]), float(s["stop_lon"])
        except (TypeError, KeyError, ValueError):
            return None

    def inbox(sid):
        p = xy(sid)
        return p is not None and LAT[0] <= p[0] <= LAT[1] and LON[0] <= p[1] <= LON[1]

    label = {}
    for r in rows(os.path.join(RAW, "routes.txt")):
        full = (r.get("route_short_name", "") + " " + r.get("route_long_name", "")).strip()
        for c in CANDIDATES:
            if full.startswith(c):
                label[r["route_id"]] = full

    trip_info = {}
    for r in rows(os.path.join(RAW, "trips.txt")):
        if r["route_id"] in label:
            trip_info[r["trip_id"]] = (r["route_id"], r.get("direction_id", ""))

    seqs = defaultdict(list)
    for r in rows(os.path.join(RAW, "stop_times.txt")):
        if r["trip_id"] in trip_info:
            seqs[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"]))

    best = {}
    for t, lst in seqs.items():
        lst.sort()
        ib = [s for _, s in lst if inbox(s)]
        key = trip_info[t]
        if key not in best or len(ib) > len(best[key][1]):
            best[key] = (t, ib, len(lst))

    print("=== representative trips (route | direction | total stops | in-box stops | first -> last in box) ===")
    route_stops = defaultdict(set)
    for (rid, d), (t, ib, tot) in sorted(best.items(), key=lambda x: label[x[0][0]]):
        route_stops[rid].update(ib)
        if ib:
            print(f"{label[rid]} | dir {d} | {tot} | {len(ib)} | "
                  f"{stops[ib[0]]['stop_name']} -> {stops[ib[-1]]['stop_name']}")

    print(f"\n=== shared stops between routes (stops of A within {SHARE_M} m of a stop of B) ===")
    rids = sorted(route_stops, key=lambda x: label[x])
    for i, a in enumerate(rids):
        for b in rids[i + 1:]:
            n = sum(1 for s in route_stops[a]
                    if any(hav(*xy(s), *xy(u)) <= SHARE_M for u in route_stops[b]))
            if n:
                print(f"{n:3d} | {label[a]} <-> {label[b]}")

    rail = []
    for m in ("metro", "light_rail"):
        for r in rows(os.path.join(DER, f"stations_{m}.csv")):
            if r["in_box"] == "True" and r["lat"] and "Division" not in r["name"]:
                rail.append((m, r["name"], float(r["lat"]), float(r["lon"])))

    print(f"\n=== rail stations within {NEAR_M} m of each candidate route ===")
    for rid in rids:
        near = sorted({n for _, n, la, lo in rail
                       if any(hav(la, lo, *xy(s)) <= NEAR_M for s in route_stops[rid])})
        print(f"{label[rid]}: {'; '.join(near)}")

    print(f"\n=== Metro <-> Light Rail pairs within {TRANSFER_M} m (walking transfer candidates) ===")
    out = []
    for m1, n1, a1, b1 in rail:
        for m2, n2, a2, b2 in rail:
            if m1 == "metro" and m2 == "light_rail":
                d = hav(a1, b1, a2, b2)
                if d <= TRANSFER_M:
                    out.append((d, n1, n2))
    for d, n1, n2 in sorted(out):
        print(f"{d:5.0f} m | {n1} <-> {n2}")


if __name__ == "__main__":
    main()