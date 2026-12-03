"""Part A: merge platform-level stops into stations and recount.

Station key = parent_station if present, else normalised stop name.
Reads data/derived/candidate_arcs_<mode>.csv from extract_candidates.py.
"""
import csv
import os
from collections import defaultdict

RAW = os.path.join("data", "raw")
DER = os.path.join("data", "derived")
MODES = {"metro": "metro", "light-rail": "light_rail", "local-bus": "bus"}
LAT = (39.270, 39.315)     # first-guess downtown box: adjust as needed
LON = (-76.640, -76.585)


def rows(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def norm(n):
    return " ".join((n or "").lower().split())


def run(folder, mode):
    stops = {r["stop_id"]: r for r in rows(os.path.join(RAW, folder, "stops.txt"))}

    def key(sid):
        s = stops.get(sid, {})
        p = (s.get("parent_station") or "").strip()
        if p:
            return "P:" + p
        return "N:" + norm(s.get("stop_name"))

    names, lats, lons, members = {}, defaultdict(list), defaultdict(list), defaultdict(set)
    arcs = set()
    for r in rows(os.path.join(DER, f"candidate_arcs_{mode}.csv")):
        ends = []
        for sid, nm in ((r["from_id"], r["from_name"]), (r["to_id"], r["to_name"])):
            k = key(sid)
            ps = stops.get((stops.get(sid, {}).get("parent_station") or "").strip())
            names.setdefault(k, (ps or {}).get("stop_name") or nm)
            s = stops.get(sid, {})
            try:
                lats[k].append(float(s["stop_lat"]))
                lons[k].append(float(s["stop_lon"]))
            except (KeyError, ValueError):
                pass
            members[k].add(sid)
            ends.append(k)
        if ends[0] != ends[1]:
            arcs.add((ends[0], ends[1]))

    def inbox(k):
        if not lats[k]:
            return False
        la, lo = sum(lats[k]) / len(lats[k]), sum(lons[k]) / len(lons[k])
        return LAT[0] <= la <= LAT[1] and LON[0] <= lo <= LON[1]

    stations = {s for a in arcs for s in a}
    phys = {frozenset(a) for a in arcs}
    box_st = {s for s in stations if inbox(s)}
    box_arcs = {a for a in arcs if a[0] in box_st and a[1] in box_st}
    box_phys = {frozenset(a) for a in box_arcs}

    with open(os.path.join(DER, f"stations_{mode}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["station_key", "name", "lat", "lon", "n_platform_stops", "in_box"])
        for k in sorted(stations, key=lambda x: names[x]):
            la = sum(lats[k]) / len(lats[k]) if lats[k] else ""
            lo = sum(lons[k]) / len(lons[k]) if lons[k] else ""
            w.writerow([k, names[k], la, lo, len(members[k]), inbox(k)])

    print(f"[{mode}] ALL: stations {len(stations)} | arcs {len(arcs)} | "
          f"physical connections {len(phys)}")
    print(f"[{mode}] IN BOX: stations {len(box_st)} | arcs {len(box_arcs)} | "
          f"physical connections {len(box_phys)}")
    if mode != "bus":
        print("   stations (* = inside box): " + "; ".join(
            ("*" if k in box_st else "") + names[k]
            for k in sorted(stations, key=lambda x: names[x])))


if __name__ == "__main__":
    for folder, mode in MODES.items():
        run(folder, mode)