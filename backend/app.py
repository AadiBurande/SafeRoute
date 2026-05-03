"""
app.py
FastAPI application — all API endpoints for SafeRoute.
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal

from graph_loader import load_graph, CITY_PRESETS
from incident_store import incident_store
from algorithms import dijkstra, astar, bellman_ford

app = FastAPI(title="SafeRoute API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory graph cache — avoids re-parsing JSON on every request
_graph_cache: dict[str, dict] = {}


def _get_graph(city: str, seed: int, hour: int) -> dict:
    key = f"{city}_{seed}_{hour}"
    if key not in _graph_cache:
        _graph_cache[key] = load_graph(city, seed, hour)
    return _graph_cache[key]


# ── GET /ping ────────────────────────────────────────────────────
@app.get("/ping")
def ping():
    return {"status": "ok", "message": "SafeRoute API is running 🚀"}


# ── GET /api/cities ──────────────────────────────────────────────
@app.get("/api/cities")
def list_cities():
    return {"cities": list(CITY_PRESETS.keys())}


# ── GET /api/graph/{city} ────────────────────────────────────────
@app.get("/api/graph/{city}")
def get_graph(city: str, seed: int = 42, hour: int = 12):
    if city not in CITY_PRESETS:
        raise HTTPException(
            status_code=404,
            detail=f"City '{city}' not found. Options: {list(CITY_PRESETS.keys())}"
        )
    try:
        graph = _get_graph(city, seed, hour)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    return {
        **graph,
        "incidents": [
            {"node_id": i.node_id, "type": i.type, "severity": i.severity}
            for i in incident_store.all()
        ],
    }


# ── POST /api/route ──────────────────────────────────────────────
class RouteRequest(BaseModel):
    city:       str   = "kothrud"
    seed:       int   = 42
    hour:       int   = 12
    start:      int
    end:        int
    alpha:      float = Field(0.5, ge=0.0, le=1.0)
    algorithms: list[Literal["dijkstra", "astar", "bellman_ford"]] = [
        "dijkstra", "astar", "bellman_ford"
    ]


@app.post("/api/route")
def find_route(req: RouteRequest):
    if req.start == req.end:
        raise HTTPException(status_code=400, detail="Start and end must be different nodes.")

    graph  = _get_graph(req.city, req.seed, req.hour)
    nodes  = graph["nodes"]
    edges  = graph["edges"]

    blocked      = {i.node_id for i in incident_store.all() if i.type == "blocked"}
    max_dist     = max((e["distance"] for e in edges), default=500.0)

    kwargs = dict(
        nodes=nodes, edges=edges,
        start=req.start, end=req.end,
        alpha=req.alpha, blocked_nodes=blocked,
        max_distance=max_dist,
    )

    results = {}
    if "dijkstra"     in req.algorithms: results["dijkstra"]     = dijkstra.run(**kwargs).to_dict()
    if "astar"        in req.algorithms: results["astar"]        = astar.run(**kwargs).to_dict()
    if "bellman_ford" in req.algorithms: results["bellman_ford"] = bellman_ford.run(**kwargs).to_dict()

    return {"results": results, "request": req.model_dump()}


# ── POST /api/incidents ──────────────────────────────────────────
class IncidentRequest(BaseModel):
    node_id:  int
    type:     Literal["blocked", "dangerous"] = "dangerous"
    severity: float = Field(0.8, ge=0.0, le=1.0)


@app.post("/api/incidents")
def add_incident(req: IncidentRequest):
    inc = incident_store.add(req.node_id, req.type, req.severity)
    return {"status": "added", "incident": {
        "node_id": inc.node_id, "type": inc.type, "severity": inc.severity
    }}


@app.delete("/api/incidents/{node_id}")
def remove_incident(node_id: int):
    removed = incident_store.remove(node_id)
    return {"status": "removed" if removed else "not_found"}


@app.delete("/api/incidents")
def clear_incidents():
    incident_store.clear()
    return {"status": "cleared"}


# ── GET /api/regenerate ──────────────────────────────────────────
@app.get("/api/regenerate")
def regenerate(city: str = "kothrud", seed: int = 42, hour: int = 12, force: bool = False):
    if city not in CITY_PRESETS:
        raise HTTPException(status_code=404, detail=f"Unknown city: {city}")
    _graph_cache.pop(f"{city}_{seed}_{hour}", None)
    graph = load_graph(city, seed, hour, force_reload=force)
    return {"status": "ok", "meta": graph["meta"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)