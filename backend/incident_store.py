"""
incident_store.py
In-memory store for active road incidents.
Resets on server restart — no database needed.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
import time

IncidentType = Literal["blocked", "dangerous"]


@dataclass
class Incident:
    node_id:    int
    type:       IncidentType
    severity:   float
    created_at: float = field(default_factory=time.time)


class IncidentStore:
    def __init__(self) -> None:
        self._incidents: dict[int, Incident] = {}

    def add(self, node_id: int, inc_type: IncidentType, severity: float) -> Incident:
        inc = Incident(
            node_id=node_id,
            type=inc_type,
            severity=max(0.0, min(1.0, severity))
        )
        self._incidents[node_id] = inc
        return inc

    def remove(self, node_id: int) -> bool:
        return self._incidents.pop(node_id, None) is not None

    def clear(self) -> None:
        self._incidents.clear()

    def get(self, node_id: int) -> Incident | None:
        return self._incidents.get(node_id)

    def all(self) -> list[Incident]:
        return list(self._incidents.values())

    def is_blocked(self, node_id: int) -> bool:
        inc = self._incidents.get(node_id)
        return inc is not None and inc.type == "blocked"

    def penalty_for_node(self, node_id: int) -> float:
        inc = self._incidents.get(node_id)
        if inc is None:
            return 0.0
        if inc.type == "blocked":
            return 1.0
        return inc.severity


# Singleton — shared across app.py and algorithm modules
incident_store = IncidentStore()