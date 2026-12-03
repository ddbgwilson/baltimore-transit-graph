"""Part A: inspect rail connections and rank bus routes in the downtown box."""
import csv
import math
import os
from collections import defaultdict

RAW = os.path.join("data", "raw")
DER = os.path.join("data", "derived")
LAT = (39.270, 39.315)
LON = (-76.640, -76.585)
NEAR_M = 300


def rows(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def norm(n):
    return " ".join((n or "").lower().split())


def hav(a, b, c, d):
    r = 6371000
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def rail(folder, mode):
    stops = {r["stop_id"]: r for r in rows(os.path.join(RAW, folder, "stops.txt"))}

    def key(sid):
        s = stops.get(sid, {})
        p = (s.get("parent_station") or "").strip()
        return "P:" + p if p else "N:" + norm(s.get("stop_name"))

    def name(sid):
        s = stops.get(sid, {})
        p = stops.get((s.get("parent_station") or "").strip())
        return (p or s).get("stop_name", sid)

    inbox = {r["station_key"] for r in rows(os.path.join(DER, f"stations_{mode}.csv"))
             if r["in_box"] == "True"}
    pairs = defaultdict(lambda: {"routes": set(), "med": [], "names": {}})
    for r in rows(os.path.join(DER, f"candidate_arcs_{mode}.csv")):
        ku, kv = key(r["from_id"]), key(r["to_id"])
        if ku == kv:
            continue
        d = pairs[frozenset((ku, kv))]
        d["routes"] |= set(r["routes"].split("|"))
        d["med"].append(float(r["median_min"]))
        d["names"][ku] = name(r["from_id"])
        d["names"][kv] = name(r["to_id"])
    print(f"\n=== {mode}: physical connections "
          f"({'all' if mode == 'metro' else 'in box only'}) ===")
    for p, d in sorted(pairs.items(), key=lambda x: sorted(x[0])):
        if mode != "metro" and not all(k in inbox for k in p):
            continue
        a, b = sorted(p)
        print(f"{d['names'][a]} <-> {d['names'][b]} | routes "
              f"{','.join(sorted(d['routes']))} | min median "
              f"{min(d['med']):.1f} min | arcs {len(d['med'])}")


def bus():
    base = os.path.join(RAW, "local-bus")
    stops = {r["stop_id"]: r for r in rows(os.path.join(base, "stops.txt"))}
    routes = {r["route_id"]: (r.get("route_short_name", ""), r.get("route_long_name", ""))
              for r in rows(os.path.join(base, "routes.txt"))}
    trip_route = {r["trip_id"]: r["route_id"] for r in rows(os.path.join(base, "trips.txt"))}
    rs = defaultdict(set)
    for r in rows(os.path.join(base, "stop_times.txt")):
        rs[trip_route.get(r["trip_id"], "?")].add(r["stop_id"])

    rail_pts = []
    for m in ("metro", "light_rail"):
        for r in rows(os.path.join(DER, f"stations_{m}.csv")):
            if r["in_box"] == "True" and r["lat"]:
                rail_pts.append((r["name"], float(r["lat"]), float(r["lon"])))

    out = []
    for rid, sids in rs.items():
        pts = []
        for s in sids:
            try:
                la, lo = float(stops[s]["stop_lat"]), float(stops[s]["stop_lon"])
            except (KeyError, ValueError):
                continue
            if LAT[0] <= la <= LAT[1] and LON[0] <= lo <= LON[1]:
                pts.append((la, lo))
        if not pts:
            continue
        near = {n for n, a, b in rail_pts
                if any(hav(a, b, la, lo) <= NEAR_M for la, lo in pts)}
        out.append((len(near), len(pts), rid, near))
    out.sort(reverse=True)
    print("\n=== bus routes in box: rail stations within "
          f"{NEAR_M} m | in-box stops | route ===")
    for n, k, rid, near in out[:20]:
        sn, ln = routes.get(rid, ("", ""))
        print(f"{n:2d} | {k:3d} | {sn} {ln} | {'; '.join(sorted(near))}")


if __name__ == "__main__":
    rail("metro", "metro")
    rail("light-rail", "light_rail")
    bus()