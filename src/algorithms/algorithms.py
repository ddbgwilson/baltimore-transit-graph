"""Part B: graph algorithms implemented from scratch (no graph libraries).

Input conventions
-----------------
Weighted directed graph ("wadj"):  dict  u -> list of (v, w)
    Parallel arcs are allowed (several (v, w) entries for the same v).
    Every vertex must be a key, including vertices with no outgoing arcs.
    w is a number of minutes, w >= 0.

Simple undirected graph ("uadj"):  dict  u -> list of neighbours
    Symmetric, no self-loops, no duplicate neighbours. Build it with
    simple_undirected_from_arcs(), which collapses direction and duplicate
    endpoint pairs (the "simple undirected projection").
    Details lost by the projection: direction, mode, service identity,
    number of parallel services, and individual arc weights.

Determinism
-----------
- Neighbours are always visited in sorted vertex-id order.
- Dijkstra's heap is ordered by (distance, vertex id), so ties on distance are
  settled in vertex-id order. A tentative predecessor is replaced only on a
  STRICT improvement, so among equal-cost shortest paths the predecessor that
  settled first is kept. The same input always gives the same path.

Complexity (V vertices, E arcs or edges)
----------------------------------------
- BFS, DFS, connected_components, bridges_and_articulation: O(V + E)
  (plus O(V log V + E log V) if every neighbour list has to be re-sorted).
- Dijkstra with a binary heap and lazy deletion: O((V + E) log V).
- verify_cuts_by_deletion: O((V + E) * (V + E)) (brute force by design).
"""
import heapq
from collections import deque

INF = float("inf")


# ---------------------------------------------------------------- validation
def check_nonnegative(wadj):
    """Reject unknown endpoints, negative weights and NaN anywhere in the graph."""
    for u in wadj:
        for v, w in wadj[u]:
            if v not in wadj:
                raise ValueError(f"arc {u}->{v}: unknown vertex {v}")
            if not w >= 0:  # also catches NaN
                raise ValueError(f"arc {u}->{v}: invalid weight {w} (must be >= 0)")


def check_simple_undirected(uadj):
    """Reject self-loops, duplicate neighbours (parallel edges) and asymmetry."""
    for u, nbrs in uadj.items():
        if len(set(nbrs)) != len(nbrs):
            raise ValueError(f"duplicate neighbours at {u}: collapse parallel edges first")
        for v in nbrs:
            if v == u:
                raise ValueError(f"self-loop at {u}")
            if v not in uadj or u not in uadj[v]:
                raise ValueError(f"edge {u}-{v} is unknown or not symmetric")


# ------------------------------------------------------------------- builders
def simple_undirected_from_arcs(vertices, arcs):
    """Collapse direction and duplicate endpoint pairs into a simple undirected graph."""
    nbrs = {v: set() for v in vertices}
    for u, v in arcs:
        if u not in nbrs or v not in nbrs:
            raise ValueError(f"arc {u}->{v}: unknown vertex")
        if u != v:
            nbrs[u].add(v)
            nbrs[v].add(u)
    return {v: sorted(n) for v, n in nbrs.items()}


def unweighted(wadj):
    """Distinct out-neighbours of a weighted directed graph (for directed BFS/DFS)."""
    return {u: sorted({v for v, _ in arcs}) for u, arcs in wadj.items()}


# ------------------------------------------------------------------------ BFS
def bfs(adj, source):
    """Breadth-first search. Returns (visit order, hop count, parent)."""
    if source not in adj:
        raise ValueError(f"unknown source {source}")
    hops, parent, order = {source: 0}, {source: None}, [source]
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v in sorted(adj[u]):
            if v not in hops:
                hops[v] = hops[u] + 1
                parent[v] = u
                order.append(v)
                queue.append(v)
    return order, hops, parent


# ------------------------------------------------------------------------ DFS
def dfs(adj, source):
    """Iterative depth-first search. Returns (preorder, parent, tin, tout)."""
    if source not in adj:
        raise ValueError(f"unknown source {source}")
    clock = 0
    tin, tout, parent, order = {source: clock}, {}, {source: None}, [source]
    clock += 1
    stack = [(source, iter(sorted(adj[source])))]
    while stack:
        u, it = stack[-1]
        for v in it:
            if v not in tin:
                parent[v] = u
                tin[v] = clock
                clock += 1
                order.append(v)
                stack.append((v, iter(sorted(adj[v]))))
                break
        else:
            tout[u] = clock
            clock += 1
            stack.pop()
    return order, parent, tin, tout


# ------------------------------------------------------------------- Dijkstra
def dijkstra(wadj, source, target=None):
    """Priority-queue Dijkstra from `source`.

    Returns (dist, prev). dist[v] is INF when v is unreachable. If `target` is
    given the search stops when the target is settled, so only dist[target]
    (and the vertices settled before it) are final.
    Raises ValueError on a negative or NaN weight anywhere in the graph.
    Zero weights are fine: the algorithm only needs w >= 0.
    """
    check_nonnegative(wadj)
    if source not in wadj:
        raise ValueError(f"unknown source {source}")
    if target is not None and target not in wadj:
        raise ValueError(f"unknown target {target}")
    dist = {v: INF for v in wadj}
    prev = {}
    dist[source] = 0.0
    heap = [(0.0, source)]
    settled = set()
    while heap:
        d, u = heapq.heappop(heap)
        if u in settled:
            continue  # stale entry (lazy deletion)
        settled.add(u)
        if u == target:
            break
        for v, w in wadj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def shortest_path(wadj, source, target):
    """Return (cost, path). (INF, None) when the target is unreachable."""
    dist, prev = dijkstra(wadj, source, target)
    if dist[target] == INF:
        return INF, None
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return dist[target], path


# ------------------------------------------------------------------ components
def connected_components(uadj, removed_vertices=(), removed_edges=()):
    """Components of a simple undirected graph, optionally with vertices or edges removed."""
    rv = set(removed_vertices)
    re_ = {frozenset(e) for e in removed_edges}
    seen, comps = set(), []
    for s in sorted(uadj):
        if s in seen or s in rv:
            continue
        seen.add(s)
        comp, queue = [], deque([s])
        while queue:
            u = queue.popleft()
            comp.append(u)
            for v in sorted(uadj[u]):
                if v in rv or v in seen or frozenset((u, v)) in re_:
                    continue
                seen.add(v)
                queue.append(v)
        comps.append(sorted(comp))
    return comps


# ------------------------------------------------- bridges and articulation points
def bridges_and_articulation(uadj):
    """Tarjan low-link on a SIMPLE undirected graph (iterative, handles disconnected graphs).

    tin[v]  = DFS discovery time.
    low[v]  = smallest tin reachable from the subtree of v using tree edges
              downward and at most one back edge.
    Bridge (p, v), v a DFS child of p:        low[v] > tin[p].
    Articulation point p, p not a DFS root:   some child v has low[v] >= tin[p].
    Articulation point p, p a DFS root:       p has at least 2 DFS children.
    Skipping the parent by vertex id is only correct when there are no parallel
    edges, so a multigraph is rejected: collapse it first.
    Returns (sorted list of bridges as (a, b) with a < b, sorted list of articulation points).
    """
    check_simple_undirected(uadj)
    tin, low = {}, {}
    bridges, arts = set(), set()
    clock = 0
    for root in sorted(uadj):
        if root in tin:
            continue
        tin[root] = low[root] = clock
        clock += 1
        root_children = 0
        stack = [(root, None, iter(sorted(uadj[root])))]
        while stack:
            v, parent, it = stack[-1]
            descended = False
            for to in it:
                if to == parent:
                    continue
                if to in tin:
                    low[v] = min(low[v], tin[to])  # back edge
                else:
                    tin[to] = low[to] = clock
                    clock += 1
                    if v == root:
                        root_children += 1
                    stack.append((to, v, iter(sorted(uadj[to]))))
                    descended = True
                    break
            if descended:
                continue
            stack.pop()
            if stack:
                p = stack[-1][0]
                low[p] = min(low[p], low[v])
                if low[v] > tin[p]:
                    bridges.add(tuple(sorted((p, v))))
                if p != root and low[v] >= tin[p]:
                    arts.add(p)
        if root_children >= 2:
            arts.add(root)
    return sorted(bridges), sorted(arts)


def verify_cuts_by_deletion(uadj, bridges, articulation):
    """Check the low-link result by brute force: delete each edge / vertex and recount components.

    An edge is a bridge iff deleting it raises the component count.
    A vertex is an articulation point iff deleting it (and counting the components
    of the remaining vertices) raises the component count.
    Returns (ok, bridges_found_by_deletion, articulation_found_by_deletion).
    """
    base = len(connected_components(uadj))
    edges = sorted({tuple(sorted((u, v))) for u in uadj for v in uadj[u]})
    found_b = {e for e in edges
               if len(connected_components(uadj, removed_edges=[e])) > base}
    found_a = {v for v in uadj
               if len(connected_components(uadj, removed_vertices=[v])) > base}
    ok = found_b == {tuple(sorted(b)) for b in bridges} and found_a == set(articulation)
    return ok, sorted(found_b), sorted(found_a)
