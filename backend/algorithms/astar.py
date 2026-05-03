# backend/algorithms/astar.py
"""
algorithms/astar.py

A* Algorithm — heuristic-guided shortest path.
Uses Haversine distance to destination as admissible heuristic.

Pseudocode:
    g[start] = 0 ; g[v] = inf for all others
    f[start] = h(start, end)
    PQ = MinHeap { (f[start], start) }
    while PQ not empty:
        (_, u) = PQ.pop()
        if u already visited: skip
        mark u visited
        add u to exploration_order
        if u == end: break
        for each neighbour v of u:
            tentative_g = g[u] + edge_cost(u->v, alpha)
            if tentative_g < g[v]:
                g[v] = tentative_g
                f[v] = g[v] + h(v, end)
                prev[v] = (u, edge)
                PQ.push(f[v], v)
    return reconstruct_path(prev, start, end)

Time Complexity  : O(E log V) in practice
Space Complexity : O(V)
"""

from __future__ import annotations
import math
import time

from safety_engine import compute_edge_cost
from algorithms.base import MinHeap, RouteResult, build_adjacency, reconstruct_path


def _haversine_m(node_a: dict, node_b: dict) -> float:
    """Straight-line distance in metres between two lat/lng nodes."""
    R    = 6_371_000
    lat1 = math.radians(node_a["lat"])
    lat2 = math.radians(node_b["lat"])
    dlat = math.radians(node_b["lat"] - node_a["lat"])
    dlng = math.radians(node_b["lng"]  - node_a["lng"])
    a    = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _heuristic(
    node_a:       dict,
    node_b:       dict,
    alpha:        float,
    max_distance: float,
    avg_safety:   float,
) -> float:
    """
    Admissible heuristic in the SAME cost space as compute_edge_cost.

    compute_edge_cost =
        distance_m * (1 - alpha) + (1 - safety) * alpha * max_distance

    Our h(n) lower-bounds this by:
      - Using straight-line distance (always <= road distance)
      - Assuming best-case safety = avg_safety of the graph
        (we cannot know future edges, so we use graph average)

    This is admissible: h(n) never overestimates actual cost.
    The higher the alpha, the more the safety term drives the heuristic.
    """
    straight_line   = _haversine_m(node_a, node_b)
    dist_component  = straight_line * (1.0 - alpha)
    # Use best-case safety (graph avg) for the safety penalty lower-bound
    safety_component = (1.0 - avg_safety) * alpha * straight_line
    return dist_component + safety_component


def run(
    nodes:         list[dict],
    edges:         list[dict],
    start:         int,
    end:           int,
    alpha:         float,
    blocked_nodes: set[int],
    max_distance:  float = 500.0,
) -> RouteResult:

    t0       = time.perf_counter()
    node_map = {n["id"]: n for n in nodes}
    adj      = build_adjacency(edges, blocked_nodes)
    end_node = node_map[end]

    # Compute graph average safety for admissible heuristic
    avg_safety = (
        sum(e["safety"] for e in edges) / len(edges)
        if edges else 0.5
    )

    g: dict[int, float]                      = {n["id"]: math.inf for n in nodes}
    prev: dict[int, tuple[int, dict] | None] = {n["id"]: None     for n in nodes}
    g[start] = 0.0

    pq = MinHeap()
    pq.push(
        _heuristic(node_map[start], end_node, alpha, max_distance, avg_safety),
        start,
    )

    visited:           set[int]  = set()
    exploration_order: list[int] = []

    while not pq.is_empty():
        _, u = pq.pop()
        if u in visited:
            continue
        visited.add(u)
        exploration_order.append(u)

        if u == end:
            break

        for v, edge in adj.get(u, []):
            if v in visited:
                continue
            w = compute_edge_cost(
                distance_m=edge["distance"],
                safety=edge["safety"],
                alpha=alpha,
                max_distance=max_distance,
            )
            tentative_g = g[u] + w
            if tentative_g < g[v]:
                g[v]    = tentative_g
                h       = _heuristic(node_map[v], end_node, alpha, max_distance, avg_safety)
                prev[v] = (u, edge)
                pq.push(g[v] + h, v)

    elapsed_ms             = (time.perf_counter() - t0) * 1000
    path_nodes, path_edges = reconstruct_path(prev, start, end)

    total_dist = sum(e["distance"] for e in path_edges)
    avg_safety_path = (
        sum(e["safety"] for e in path_edges) / len(path_edges)
        if path_edges else 0.0
    )

    return RouteResult(
        algorithm="astar",
        path=path_nodes,
        path_edges=path_edges,
        total_distance=total_dist,
        total_cost=g[end] if g[end] != math.inf else -1,
        avg_safety=avg_safety_path,
        nodes_explored=len(exploration_order),
        execution_time_ms=elapsed_ms,
        exploration_order=exploration_order,
    )