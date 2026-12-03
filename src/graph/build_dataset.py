"""Part A: build the canonical dataset: data/vertices.csv, edges.csv, excluded_links.csv.

Arcs = consecutive stops in scheduled trips (one row per from, to, route).
Weight = median scheduled run time in minutes over ALL trips in the feed
(all days/times mixed: a documented limitation).
"""
import csv
import math
import os
import statistics
from collections import defaultdict

RAW = os.path.join("data", "raw")
OUT = "data"
RETRIEVED = "2026-12-03"
LAT = (39.270, 39.315)
LON = (-76.640, -76.585)
BUS_ROUTES = ["54 ", "154 ", "51 "]   # add "CityLink ORANGE", "91 " to grow the graph
WALK_M, WALK_K = 150, 2
WALK_SPEED, CIRCUITY = 80.0, 1.3        # m/min, route/straight-line (assumed)
TRANSFERS = [("LEXINGTON MARKET METRO", "Lexington Market"),
             ("STATE CENTER METRO", "Cultural Center / State Center")]
EXCLUDE = [
    ("North Avenue", "Penn Station",
     "10.0 min single-arc link vs 3.0 min via Mt. Royal / MICA; schedule artefact"),
    ("OWINGS MILLS METRO", "REISTERSTOWN PLAZA METRO",
     "20.0 min vs 8.6 min via intermediate stations; skips stations"),
    ("REISTERSTOWN PLAZA METRO", "JOHNS HOPKINS METRO",
     "28.0 min vs 16.0 min via intermediate stations; skips stations"),
    ("OWINGS MILLS METRO", "JOHNS HOPKINS METRO",
     "54.0 min vs 24.6 min via intermediate stations; skips stations"),
]
SUFFIX = {"fs", "ns", "mb", "nb", "sb", "eb", "wb"}
FEEDS = {
    "metro": ("metro", None, "MDOT MTA Metro SubwayLink static GTFS",
              "data/raw/mdotmta_gtfs_metro.zip"),
    "light_rail": ("light-rail", None, "MDOT MTA Light RailLink static GTFS",
                   "data/raw/mdotmta_gtfs_lightrail.zip"),
    "bus": ("local-bus", BUS_ROUTES, "MDOT MTA Local Bus static GTFS",
            "data/raw/mdotmta_gtfs_localbus.zip"),
}


def rows(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def to_min(t):
    t = (t or "").strip()
    if not t:
        return None
    h, m, s = t.split(":")
    return int(h) * 60 + int(m) + int(s) / 60


def hav(a, b, c, d):
    r = 6371000
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def area_name(n):
    toks = (n or "").split()
    while toks and toks[-1].lower() in SUFFIX:
        toks.pop()
    parts = sorted(p.strip().upper() for p in " ".join(toks).split("&"))
    return " & ".join(parts)


def rail_key(stops, sid):
    s = stops[sid]
    p = (s.get("parent_station") or "").strip()
    return "P:" + p if p else "N:" + " ".join((s.get("stop_name") or "").lower().split())


def rail_name(stops, sid):
    s = stops[sid]
    p = stops.get((s.get("parent_station") or "").strip())
    return (p or s).get("stop_name", sid)


def collect(mode, folder, filt):
    base = os.path.join(RAW, folder)
    stops = {r["stop_id"]: r for r in rows(os.path.join(base, "stops.txt"))}
    routes = {}
    for r in rows(os.path.join(base, "routes.txt")):
        full = (r.get("route_short_name", "") + " " + r.get("route_long_name", "")).strip()
        if filt is None or any(full.startswith(c) for c in filt):
            routes[r["route_id"]] = full
    trips = {r["trip_id"]: r["route_id"] for r in rows(os.path.join(base, "trips.txt"))
             if r["route_id"] in routes}
    seqs = defaultdict(list)
    for r in rows(os.path.join(base, "stop_times.txt")):
        if r["trip_id"] in trips:
            seqs[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"],
                                       to_min(r["arrival_time"]), to_min(r["departure_time"])))
    if mode == "bus":
        key_of = {s: "A:" + area_name(stops[s].get("stop_name")) for s in stops}
        name_of = {key_of[s]: area_name(stops[s].get("stop_name")) for s in stops}
    else:
        key_of = {s: rail_key(stops, s) for s in stops}
        name_of = {}
        for s in stops:
            name_of.setdefault(key_of[s], rail_name(stops, s))
    dur, used, skipped = defaultdict(list), defaultdict(set), 0
    for t, lst in seqs.items():
        lst.sort()
        for a, b in zip(lst, lst[1:]):
            ku, kv = key_of.get(a[1]), key_of.get(b[1])
            if ku is None or kv is None or ku == kv:
                continue
            dep = a[3] if a[3] is not None else a[2]
            arr = b[2] if b[2] is not None else b[3]
            if dep is None or arr is None or arr < dep:
                skipped += 1
                continue
            dur[(ku, kv, trips[t])].append(arr - dep)
            used[ku].add(a[1])
            used[kv].add(b[1])
    info = {}
    for k, sids in used.items():
        pts = []
        for s in sids:
            try:
                pts.append((float(stops[s]["stop_lat"]), float(stops[s]["stop_lon"])))
            except (KeyError, ValueError):
                pass
        if pts:
            info[k] = {"name": name_of[k], "n": len(sids),
                       "lat": sum(p[0] for p in pts) / len(pts),
                       "lon": sum(p[1] for p in pts) / len(pts)}
    print(f"[{mode}] skipped pairs (missing/negative times): {skipped}")
    return dur, info, routes


def inbox(i):
    return LAT[0] <= i["lat"] <= LAT[1] and LON[0] <= i["lon"] <= LON[1]


def main():
    excl = {frozenset((a, b)): why for a, b, why in EXCLUDE}
    seen_excl = set()
    arcs, infos = [], {}
    for mode, (folder, filt, _, _) in FEEDS.items():
        dur, info, routes = collect(mode, folder, filt)
        infos[mode] = info
        for (ku, kv, rid), d in dur.items():
            if ku not in info or kv not in info:
                continue
            if not (inbox(info[ku]) and inbox(info[kv])):
                continue
            if mode != "bus":
                pair = frozenset((info[ku]["name"], info[kv]["name"]))
                if pair in excl:
                    seen_excl.add(pair)
                    continue
            arcs.append({"mode": mode, "ku": ku, "kv": kv, "service": routes[rid],
                         "w": round(statistics.median(d), 2), "n": len(d),
                         "lo": round(min(d), 2), "hi": round(max(d), 2)})

    used = {m: set() for m in FEEDS}
    for a in arcs:
        used[a["mode"]] |= {a["ku"], a["kv"]}
    pre, vid, verts = {"metro": "M", "light_rail": "L", "bus": "B"}, {}, []
    for mode in FEEDS:
        width = 3 if mode == "bus" else 2
        for i, k in enumerate(sorted(used[mode], key=lambda k: (infos[mode][k]["name"], k)), 1):
            v = f"{pre[mode]}{i:0{width}d}"
            vid[(mode, k)] = v
            inf = infos[mode][k]
            verts.append({"vertex_id": v, "name": inf["name"], "type":
                          "bus stop area" if mode == "bus" else "rail station",
                          "modes": mode, "lat": round(inf["lat"], 6), "lon": round(inf["lon"], 6),
                          "n_merged_stops": inf["n"], "source_name": FEEDS[mode][2],
                          "source_file": FEEDS[mode][3], "retrieval_date": RETRIEVED,
                          "basis": "published (GTFS stop_name/lat/lon; mean of merged stops)"})
    vby = {v["vertex_id"]: v for v in verts}

    edges = []
    for a in arcs:
        edges.append({"from_id": vid[(a["mode"], a["ku"])], "to_id": vid[(a["mode"], a["kv"])],
                      "mode": a["mode"], "service": a["service"], "weight_min": a["w"],
                      "weight_basis": "published-derived (median scheduled run time)",
                      "n_trips": a["n"], "min_min": a["lo"], "max_min": a["hi"],
                      "source_name": FEEDS[a["mode"]][2], "source_file": FEEDS[a["mode"]][3],
                      "derivation": "arrival(v) - departure(u) for consecutive stops in trips"})

    def walk(u, v, why):
        d = hav(vby[u]["lat"], vby[u]["lon"], vby[v]["lat"], vby[v]["lon"])
        t = round(d * CIRCUITY / WALK_SPEED, 2)
        for x, y in ((u, v), (v, u)):
            edges.append({"from_id": x, "to_id": y, "mode": "walk", "service": why,
                          "weight_min": t, "weight_basis":
                          f"estimated (straight-line {d:.0f} m x {CIRCUITY} / {WALK_SPEED:.0f} m/min)",
                          "n_trips": "", "min_min": "", "max_min": "",
                          "source_name": "computed from GTFS stop coordinates",
                          "source_file": "data/vertices.csv", "derivation": "walking-distance estimate"})

    by_name = {(v["modes"], v["name"]): v["vertex_id"] for v in verts}
    done = set()
    for mn, ln in TRANSFERS:
        u, v = by_name.get(("metro", mn)), by_name.get(("light_rail", ln))
        if u and v:
            walk(u, v, "walking transfer rail-rail")
            done.add(frozenset((u, v)))
        else:
            print("WARNING: transfer not found:", mn, ln)
    bus_v = [v for v in verts if v["modes"] == "bus"]
    for r in (v for v in verts if v["modes"] != "bus"):
        near = sorted((hav(r["lat"], r["lon"], b["lat"], b["lon"]), b["vertex_id"])
                      for b in bus_v)
        for d, b in [x for x in near if x[0] <= WALK_M][:WALK_K]:
            walk(r["vertex_id"], b, "walking access rail-bus")

    edges.sort(key=lambda e: (e["from_id"], e["to_id"], e["mode"], e["service"]))
    for i, e in enumerate(edges, 1):
        e["edge_id"] = f"E{i:04d}"
        e["physical_id"] = "~".join(sorted((e["from_id"], e["to_id"])))
        e["retrieval_date"] = RETRIEVED
    ecols = ["edge_id", "from_id", "to_id", "mode", "service", "weight_min", "weight_basis",
             "n_trips", "min_min", "max_min", "physical_id", "source_name", "source_file",
             "retrieval_date", "derivation"]
    with open(os.path.join(OUT, "edges.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ecols)
        w.writeheader()
        w.writerows(edges)
    with open(os.path.join(OUT, "vertices.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(verts[0]))
        w.writeheader()
        w.writerows(verts)
    with open(os.path.join(OUT, "excluded_links.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name_a", "name_b", "reason", "encountered_in_box"])
        for a, b, why in EXCLUDE:
            w.writerow([a, b, why, frozenset((a, b)) in seen_excl])

    phys = defaultdict(set)
    for e in edges:
        phys[e["physical_id"]].add(e["mode"])
    transport = {p for p, m in phys.items() if m - {"walk"}}
    parent = {v["vertex_id"]: v["vertex_id"] for v in verts}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for p in phys:
        a, b = p.split("~")
        parent[find(a)] = find(b)
    comps = len({find(x) for x in parent})
    print(f"\nVERTICES: {len(verts)}  " + "  ".join(
        f"{m}={sum(v['modes'] == m for v in verts)}" for m in FEEDS))
    print(f"DIRECTED ARC ROWS: {len(edges)}")
    print(f"PHYSICAL CONNECTIONS: transport-only={len(transport)}  walk-only={len(phys) - len(transport)}  total={len(phys)}")
    print(f"WEAK COMPONENTS: {comps} | independent cycles (E-V+C): {len(phys) - len(verts) + comps}")
    zero = sum(1 for e in edges if float(e["weight_min"]) == 0)
    print(f"ZERO-WEIGHT ARCS: {zero}")
    modes_used = set()
    for p in transport:
        modes_used |= phys[p] - {"walk"}
    print(f"MINIMA: vertices>=30: {len(verts) >= 30}")
    print(f"MINIMA: connections>=50 (total): {len(phys) >= 50}")
    print(f"MINIMA: connections>=50 (transport only): {len(transport) >= 50}")
    print(f"MINIMA: transport modes>=2: {len(modes_used) >= 2}")
    print(f"Exclusions encountered in box: {len(seen_excl)} of {len(EXCLUDE)}")


if __name__ == "__main__":
    main()