"""
algorithms/bellman_ford.py

Bellman-Ford Algorithm — supports negative edge weights.
This allows modelling SAFETY BONUSES on well-lit, safe roads
(negative cost reduction), which Dijkstra and A* cannot handle.

Pseudocode:
    dist[start] = 0 ; dist[v] = ∞ for all others
    repeat (V - 1) times:
        for each directed edge (u → v):
            if dist[u] + cost(u→v) < dist[v]:
                dist[v] = dist[u] + cost(u→v)
                prev[v] = (u, edge)
        if no update in this pass: break early
    return reconstruct_path(prev, start, end)

Time Complexity  : O(V × E)
Space Complexity : O(V)
"""

from __future__ import annotations
import math
import time

from safety_engine import compute_edge_cost
from algorithms.base import RouteResult, reconstruct_path


def _bellman_cost(edge: dict, alpha: float, max_distance: float) -> float:
    """
    Extends standard cost with a safety BONUS for very safe roads.

    Roads with safety >= 0.85 receive a negative cost reduction,
    rewarding the algorithm for choosing well-lit, safe routes.
    This is the key feature that justifies Bellman-Ford in this project.

    Bonus formula: (safety - 0.85) × alpha × 300
    Max bonus at safety=1.0: 0.15 × 1.0 × 300 = 45 units
    """
    base = compute_edge_cost(
        distance_m=edge["distance"],
        safety=edge["safety"],
        alpha=alpha,
        max_distance=max_distance,
    )
    if edge["safety"] >= 0.85:
        bonus = (edge["safety"] - 0.85) * alpha * 300
        return base - bonus
    return base


def run(
    nodes:         list[dict],
    edges:         list[dict],
    start:         int,
    end:           int,
    alpha:         float,
    blocked_nodes: set[int],
    max_distance:  float = 500.0,
) -> RouteResult:

    t0 = time.perf_counter()

    # Filter out edges touching blocked nodes
    active = [
        e for e in edges
        if e["from"] not in blocked_nodes and e["to"] not in blocked_nodes
    ]

    # Make undirected by duplicating edges in both directions
    directed: list[dict] = []
    for e in active:
        directed.append(e)
        directed.append({**e, "from": e["to"], "to": e["from"]})

    node_ids = [n["id"] for n in nodes]
    dist: dict[int, float] = {nid: math.inf for nid in node_ids}
    dist[start] = 0.0
    prev: dict[int, tuple[int, dict] | None] = {nid: None for nid in node_ids}

    exploration_order: list[int] = []
    V = len(nodes)

    for _ in range(V - 1):
        updated = False
        for edge in directed:
            u, v = edge["from"], edge["to"]
            if dist[u] == math.inf:
                continue
            w = _bellman_cost(edge, alpha, max_distance)
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = (u, edge)
                updated = True
                if v not in exploration_order:
                    exploration_order.append(v)
        if not updated:
            break   # converged early

    elapsed_ms = (time.perf_counter() - t0) * 1000
    path_nodes, path_edges = reconstruct_path(prev, start, end)

    total_dist = sum(e["distance"] for e in path_edges)
    avg_safety = (
        sum(e["safety"] for e in path_edges) / len(path_edges)
        if path_edges else 0.0
    )

    return RouteResult(
        algorithm="bellman_ford",
        path=path_nodes,
        path_edges=path_edges,
        total_distance=total_dist,
        total_cost=dist[end] if dist[end] != math.inf else -1,
        avg_safety=avg_safety,
        nodes_explored=len(set(exploration_order)),
        execution_time_ms=elapsed_ms,
        exploration_order=exploration_order,
    )