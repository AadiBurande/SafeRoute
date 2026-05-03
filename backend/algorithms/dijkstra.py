"""
algorithms/dijkstra.py

Dijkstra's Algorithm — guaranteed shortest weighted path.

Pseudocode:
    dist[start] = 0 ; dist[v] = ∞ for all others
    PQ = MinHeap { (0, start) }
    while PQ not empty:
        (cost, u) = PQ.pop()
        if u already visited: skip
        mark u visited
        add u to exploration_order
        if u == end: break
        for each neighbour v of u:
            new_cost = dist[u] + edge_cost(u→v, alpha)
            if new_cost < dist[v]:
                dist[v] = new_cost
                prev[v] = (u, edge)
                PQ.push(new_cost, v)
    return reconstruct_path(prev, start, end)

Time Complexity  : O((V + E) log V)
Space Complexity : O(V)
"""

from __future__ import annotations
import math
import time

from safety_engine import compute_edge_cost
from algorithms.base import MinHeap, RouteResult, build_adjacency, reconstruct_path


def run(
    nodes:         list[dict],
    edges:         list[dict],
    start:         int,
    end:           int,
    alpha:         float,
    blocked_nodes: set[int],
    max_distance:  float = 500.0,
) -> RouteResult:

    t0  = time.perf_counter()
    adj = build_adjacency(edges, blocked_nodes)

    dist: dict[int, float] = {n["id"]: math.inf for n in nodes}
    prev: dict[int, tuple[int, dict] | None] = {n["id"]: None for n in nodes}
    dist[start] = 0.0

    pq = MinHeap()
    pq.push(0.0, start)

    visited:           set[int]  = set()
    exploration_order: list[int] = []

    while not pq.is_empty():
        cost, u = pq.pop()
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
            new_cost = dist[u] + w
            if new_cost < dist[v]:
                dist[v] = new_cost
                prev[v] = (u, edge)
                pq.push(new_cost, v)

    elapsed_ms  = (time.perf_counter() - t0) * 1000
    path_nodes, path_edges = reconstruct_path(prev, start, end)

    total_dist = sum(e["distance"] for e in path_edges)
    avg_safety = (
        sum(e["safety"] for e in path_edges) / len(path_edges)
        if path_edges else 0.0
    )

    return RouteResult(
        algorithm="dijkstra",
        path=path_nodes,
        path_edges=path_edges,
        total_distance=total_dist,
        total_cost=dist[end] if dist[end] != math.inf else -1,
        avg_safety=avg_safety,
        nodes_explored=len(exploration_order),
        execution_time_ms=elapsed_ms,
        exploration_order=exploration_order,
    )