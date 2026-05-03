"""
algorithms/base.py
Shared data structures used by all three routing algorithms:
  - RouteResult  : standard return shape for every algorithm
  - MinHeap      : priority queue used by Dijkstra and A*
  - build_adjacency   : builds neighbour list from edge dicts
  - reconstruct_path  : walks prev[] map to extract final path
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import heapq


@dataclass
class RouteResult:
    algorithm:          str
    path:               list[int]    # node ids in order
    path_edges:         list[dict]   # edge dicts in order
    total_distance:     float        # metres
    total_cost:         float        # weighted cost
    avg_safety:         float        # 0.0 – 1.0
    nodes_explored:     int
    execution_time_ms:  float
    exploration_order:  list[int]    # for frontend animation

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm":          self.algorithm,
            "path":               self.path,
            "path_edges":         self.path_edges,
            "total_distance_m":   round(self.total_distance, 2),
            "total_cost":         round(self.total_cost, 4),
            "avg_safety":         round(self.avg_safety, 4),
            "nodes_explored":     self.nodes_explored,
            "execution_time_ms":  round(self.execution_time_ms, 4),
            "exploration_order":  self.exploration_order,
            "path_length":        len(self.path),
        }


class MinHeap:
    """
    Min-heap priority queue wrapping Python's heapq.
    Uses lazy deletion to handle cost updates efficiently.
    """

    def __init__(self) -> None:
        self._heap: list[tuple[float, int]] = []
        self._best: dict[int, float] = {}   # node_id → best cost pushed

    def push(self, cost: float, node_id: int) -> None:
        heapq.heappush(self._heap, (cost, node_id))
        self._best[node_id] = cost

    def pop(self) -> tuple[float, int]:
        while self._heap:
            cost, node_id = heapq.heappop(self._heap)
            # Skip stale entries — a better cost was found later
            if self._best.get(node_id) == cost:
                return cost, node_id
        raise IndexError("pop from empty MinHeap")

    def is_empty(self) -> bool:
        return len(self._heap) == 0


def build_adjacency(
    edges: list[dict],
    blocked_nodes: set[int],
) -> dict[int, list[tuple[int, dict]]]:
    """
    Build undirected adjacency list from edge dicts.
    Edges touching blocked nodes are excluded entirely.
    Returns: { node_id: [(neighbour_id, edge_dict), ...] }
    """
    adj: dict[int, list[tuple[int, dict]]] = {}
    for edge in edges:
        u, v = edge["from"], edge["to"]
        if u in blocked_nodes or v in blocked_nodes:
            continue
        adj.setdefault(u, []).append((v, edge))
        adj.setdefault(v, []).append((u, edge))
    return adj


def reconstruct_path(
    prev: dict[int, tuple[int, dict] | None],
    start: int,
    end: int,
) -> tuple[list[int], list[dict]]:
    """
    Walk backwards through prev[] from end → start.
    Returns (node_id_list, edge_dict_list).
    Returns ([], []) if no path exists.
    """
    path_nodes: list[int] = []
    path_edges: list[dict] = []
    cur = end

    while cur != start:
        entry = prev.get(cur)
        if entry is None:
            return [], []
        parent, edge = entry
        path_nodes.append(cur)
        path_edges.append(edge)
        cur = parent

    path_nodes.append(start)
    path_nodes.reverse()
    path_edges.reverse()
    return path_nodes, path_edges