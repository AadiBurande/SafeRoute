"""
safety_engine.py
Computes dynamic safety scores for road edges.

Factors:
  - Road type (motorway is safer than a footway)
  - Time of day (night = lower safety)
  - Lighting (well-lit roads score higher)
  - Active incident penalty (injected at runtime)
"""

from __future__ import annotations

# ── Base safety score by OSM highway tag ────────────────────────
ROAD_SAFETY: dict[str, float] = {
    "motorway":       0.92,
    "motorway_link":  0.88,
    "trunk":          0.85,
    "trunk_link":     0.82,
    "primary":        0.78,
    "primary_link":   0.75,
    "secondary":      0.68,
    "secondary_link": 0.65,
    "tertiary":       0.58,
    "tertiary_link":  0.55,
    "residential":    0.50,
    "living_street":  0.48,
    "service":        0.42,
    "unclassified":   0.45,
    "pedestrian":     0.60,
    "footway":        0.38,
    "path":           0.30,
    "cycleway":       0.44,
    "track":          0.25,
    "default":        0.50,
}

# ── Lighting factor by road type ─────────────────────────────────
LIGHTING_FACTOR: dict[str, float] = {
    "motorway":    1.00,
    "trunk":       0.97,
    "primary":     0.95,
    "secondary":   0.88,
    "tertiary":    0.80,
    "residential": 0.72,
    "service":     0.65,
    "footway":     0.50,
    "path":        0.40,
    "default":     0.70,
}


def time_of_day_factor(hour: int) -> float:
    """
    Safety multiplier based on hour (0-23).
      06:00 - 19:59  →  1.00  (daytime)
      20:00 - 21:59  →  0.85  (evening)
      22:00 - 05:59  →  0.60  (night)
    """
    if 6 <= hour < 20:
        return 1.00
    elif 20 <= hour < 22:
        return 0.85
    else:
        return 0.60


def get_base_safety(highway: str | list | None) -> float:
    """Resolve OSMnx highway tag (can be a list) to a base safety score."""
    if isinstance(highway, list):
        highway = highway[0]
    return ROAD_SAFETY.get(highway or "default", ROAD_SAFETY["default"])


def get_lighting(highway: str | list | None) -> float:
    """Resolve highway tag to a lighting factor."""
    if isinstance(highway, list):
        highway = highway[0]
    return LIGHTING_FACTOR.get(highway or "default", LIGHTING_FACTOR["default"])


def compute_edge_safety(
    highway: str | list | None,
    hour: int = 12,
    incident_penalty: float = 0.0,
) -> float:
    """
    Final edge safety score in [0.0, 1.0].

    Formula:
        safety = base_road_safety
               × time_of_day_factor
               × lighting_factor
               × (1 - incident_penalty)

    Clamped to [0.05, 1.0].
    """
    base    = get_base_safety(highway)
    tod     = time_of_day_factor(hour)
    light   = get_lighting(highway)
    penalty = 1.0 - max(0.0, min(1.0, incident_penalty))

    score = base * tod * light * penalty
    return round(max(0.05, min(1.0, score)), 4)


def compute_edge_cost(
    distance_m: float,
    safety: float,
    alpha: float,
    max_distance: float = 500.0,
) -> float:
    """
    Weighted cost used by ALL routing algorithms.

    Formula:
        cost = distance_m × (1 - alpha)
             + (1 - safety) × alpha × max_distance

    alpha = 0.0  →  pure shortest distance routing
    alpha = 1.0  →  pure safest route routing
    alpha = 0.5  →  balanced (default)

    max_distance normalises the safety penalty to the
    same numerical scale as distance.
    """
    dist_component    = distance_m * (1.0 - alpha)
    safety_penalty    = (1.0 - safety) * alpha * max_distance
    return dist_component + safety_penalty