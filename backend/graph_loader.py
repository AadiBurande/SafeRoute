"""
graph_loader.py
Fetches real road network from OpenStreetMap via OSMnx using
GPS coordinates + radius (more reliable than place name lookup).
Enriches edges with dynamic safety scores and caches to JSON.

Cache location: graphs/{city}_{seed}.json
"""

from __future__ import annotations
import json
import math
import random
import re
import time
from pathlib import Path
from typing import Any

import osmnx as ox

from safety_engine import compute_edge_safety

GRAPHS_DIR = Path(__file__).parent / "graphs"
GRAPHS_DIR.mkdir(exist_ok=True)

# ── City presets — (lat, lng, radius_metres) ────────────────────
# Using coordinates + radius instead of place names because
# smaller neighbourhoods often lack boundary polygons in OSM.
CITY_PRESETS: dict[str, tuple[float, float, int]] = {
    "kothrud":       (18.5074, 73.8077, 1500),
    "koregaon_park": (18.5362, 73.8938, 1200),
    "shivajinagar":  (18.5308, 73.8474, 1200),
    "baner":         (18.5590, 73.7868, 1200),
    "hinjewadi":     (18.5912, 73.7380, 1500),
    "viman_nagar":   (18.5679, 73.9143, 1200),
}

ox.settings.log_console = False
ox.settings.use_cache   = True


def _slug(city_key: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", city_key.lower())


def _cache_path(city_key: str, seed: int) -> Path:
    return GRAPHS_DIR / f"{_slug(city_key)}_{seed}.json"


def _node_label(data: dict) -> str:
    for key in ("name", "ref", "addr:street"):
        if data.get(key):
            return str(data[key])
    return f"Node {data.get('osmid', '?')}"


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a  = math.sin(dp/2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def load_graph(
    city_key:     str  = "kothrud",
    seed:         int  = 42,
    hour:         int  = 12,
    force_reload: bool = False,
) -> dict[str, Any]:
    """
    Returns graph dict with keys: nodes, edges, meta.
    Loads from cache if available, otherwise fetches from OSM.
    """

    if city_key not in CITY_PRESETS:
        raise ValueError(
            f"Unknown city '{city_key}'. Valid: {list(CITY_PRESETS.keys())}"
        )

    cache = _cache_path(city_key, seed)

    if cache.exists() and not force_reload:
        with cache.open() as f:
            return json.load(f)

    lat, lng, radius = CITY_PRESETS[city_key]

    # ── Fetch from OSM using coordinates + radius ────────────────
    try:
        G_raw = ox.graph_from_point(
            (lat, lng),
            dist=radius,
            network_type="drive",
            simplify=True,
        )
    except Exception as e:
        raise RuntimeError(
            f"OSM fetch failed for '{city_key}' at ({lat},{lng}) r={radius}m: {e}"
        ) from e

    G = ox.convert.to_undirected(G_raw)

    rng = random.Random(seed)

    # ── Build node list ──────────────────────────────────────────
    osmid_to_idx: dict[int, int] = {}
    nodes: list[dict] = []

    for idx, (osmid, data) in enumerate(G.nodes(data=True)):
        osmid_to_idx[osmid] = idx
        nodes.append({
            "id":         idx,
            "osmid":      osmid,
            "name":       _node_label(data),
            "lat":        round(data.get("y", 0.0), 6),
            "lng":        round(data.get("x", 0.0), 6),
            "safety_avg": 0.0,
        })

    # ── Build edge list ──────────────────────────────────────────
    edges: list[dict] = []
    edge_id = 0
    node_safety_acc: dict[int, list[float]] = {n["id"]: [] for n in nodes}

    for u_osmid, v_osmid, key, data in G.edges(data=True, keys=True):
        u_idx = osmid_to_idx.get(u_osmid)
        v_idx = osmid_to_idx.get(v_osmid)
        if u_idx is None or v_idx is None:
            continue

        dist_m = float(data.get("length", 0))
        if dist_m <= 0:
            nu, nv = nodes[u_idx], nodes[v_idx]
            dist_m = _haversine(nu["lat"], nu["lng"], nv["lat"], nv["lng"])

        highway = data.get("highway", "default")
        safety  = compute_edge_safety(
            highway=highway,
            hour=hour,
            incident_penalty=rng.uniform(0, 0.05),
        )

        edge_name = data.get("name", "")
        if isinstance(edge_name, list):
            edge_name = edge_name[0] if edge_name else ""

        edge_dict = {
            "id":       edge_id,
            "from":     u_idx,
            "to":       v_idx,
            "distance": round(dist_m, 2),
            "safety":   safety,
            "highway":  highway if isinstance(highway, str) else (highway[0] if highway else "default"),
            "name":     str(edge_name or ""),
        }
        edges.append(edge_dict)
        node_safety_acc[u_idx].append(safety)
        node_safety_acc[v_idx].append(safety)
        edge_id += 1

    # ── Fill node safety_avg ─────────────────────────────────────
    for node in nodes:
        acc = node_safety_acc[node["id"]]
        node["safety_avg"] = round(sum(acc) / len(acc), 4) if acc else 0.5

    result: dict[str, Any] = {
        "nodes": nodes,
        "edges": edges,
        "meta": {
            "city":         city_key,
            "center":       {"lat": lat, "lng": lng},
            "radius_m":     radius,
            "seed":         seed,
            "hour":         hour,
            "node_count":   len(nodes),
            "edge_count":   len(edges),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    }

    # ── Cache to disk ────────────────────────────────────────────
    with cache.open("w") as f:
        json.dump(result, f, separators=(",", ":"))

    return result