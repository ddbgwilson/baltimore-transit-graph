"""Part B: interactive app server (item 11). Uses the project's own tested Python code.

Run from the project root:  python app/server.py        then open  http://localhost:8000
Press Ctrl+C in the window to stop. Optional port:  python app/server.py 8080

The browser page (app/index.html) only draws and collects clicks. Every number it shows is
computed here by src/algorithms/algorithms.py and src/analysis/routing.py, on the current
state sent by the page: removed vertices, removed arcs and edited weights (minutes).
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src", "algorithms"))
sys.path.insert(0, os.path.join(ROOT, "src", "analysis"))

import adapters  # noqa: E402
import algorithms as alg  # noqa: E402
import routing  # noqa: E402

INF = alg.INF


def graph_payload(g):
    verts = [{"id": v, "name": g.vertex[v]["name"], "modes": g.vertex[v]["modes"],
              "lat": float(g.vertex[v]["lat"]), "lon": float(g.vertex[v]["lon"])} for v in g.ids]
    arcs = [{"id": a["edge_id"], "u": a["u"], "v": a["v"], "w": a["w"], "mode": a["mode"],
             "service": a["service"]} for a in g.arcs]
    return {"vertices": verts, "arcs": arcs}


def compute(g, req):
    """Everything the page shows, for one state. Raises ValueError on bad input."""
    rv = set(req.get("removed_vertices", []))
    ra = set(req.get("removed_arcs", []))
    weights = {}
    for k, val in (req.get("weights") or {}).items():
        w = float(val)
        if not w >= 0:
            raise ValueError(f"weight for {k} must be 0 or more")
        weights[k] = w
    known = set(g.ids)
    if not rv <= known:
        raise ValueError("unknown vertex removed")
    arcs = [dict(a, w=weights.get(a["edge_id"], a["w"])) for a in g.arcs
            if a["edge_id"] not in ra and a["u"] not in rv and a["v"] not in rv]
    verts = [v for v in g.ids if v not in rv]
    wadj = {v: [] for v in verts}
    for a in arcs:
        wadj[a["u"]].append((a["v"], a["w"]))
    uadj = alg.simple_undirected_from_arcs(verts, [(a["u"], a["v"]) for a in arcs])
    bridges, arts = alg.bridges_and_articulation(uadj)
    comps = sorted((len(c) for c in alg.connected_components(uadj)), reverse=True)
    out = {"n_vertices": len(verts), "n_arcs": len(arcs), "components": comps,
           "bridges": [list(b) for b in bridges], "articulation": arts}
    s, t = req.get("source") or None, req.get("target") or None
    for x in (s, t):
        if x is not None and x not in set(verts):
            raise ValueError(f"{x} is not an open vertex")
    if s:
        adj = alg.unweighted(wadj)
        order, hops, _ = alg.bfs(adj, s)
        out["bfs"] = {"order": order, "hops": {v: hops[v] for v in order}}
        out["dfs"] = {"order": alg.dfs(adj, s)[0]}
        dist, _ = alg.dijkstra(wadj, s)
        reach = sorted((d, v) for v, d in dist.items() if d < INF)
        out["dijkstra"] = {"order": [v for _, v in reach], "dist": {v: d for d, v in reach}}
        if t:
            cost, path = alg.shortest_path(wadj, s, t)
            out["dijkstra"]["cost"] = None if path is None else cost
            out["dijkstra"]["path"] = path
            K = req.get("max_transfers")
            K = None if K in (None, "") else int(K)
            P = float(req.get("penalty") or 0)
            r = routing.Solver(verts, arcs).run(s, K, P).route(t)
            out["constrained"] = None if r is None else {
                "cost": r["cost"], "vertices": r["vertices"], "boardings": r["boardings"],
                "transfers": r["transfers"], "ride_minutes": r["ride_minutes"],
                "penalty_minutes": r["penalty_minutes"], "summary": routing.summarize(r)}
    return out


class Handler(BaseHTTPRequestHandler):
    graph = None

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/graph":
            self._send(200, graph_payload(self.graph))
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/compute":
            return self._send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            self._send(200, compute(self.graph, json.loads(self.rfile.read(n) or b"{}")))
        except (ValueError, KeyError, TypeError) as exc:
            self._send(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    Handler.graph = adapters.load(os.path.join(ROOT, "data"))
    print(f"Loaded {len(Handler.graph.ids)} vertices and {len(Handler.graph.arcs)} arcs.")
    print(f"Open http://localhost:{port} in your browser. Press Ctrl+C to stop.")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
