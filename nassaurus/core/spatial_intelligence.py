"""Spatial analysis and deterministic formation layout for Nassaurus actors."""
from __future__ import annotations
import math
from typing import Any

class SpatialIntelligenceError(ValueError):
    """Invalid spatial input or formation request."""

def _vector3(value: Any, label: str) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise SpatialIntelligenceError(f"{label} must contain exactly three numbers")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise SpatialIntelligenceError(f"{label} must contain finite numbers")
    return tuple(float(v) for v in value)

def analyze_actor_spacing(actors: list[dict[str, Any]], collision_padding: float = 0.0) -> dict[str, Any]:
    """Return pair distances, collision flags and each actor's nearest neighbour.

    Actor radius is an authored world-space bounding-sphere approximation, not
    a mesh-derived collider. No physics or continuous collision detection occurs.
    """
    if not isinstance(actors, list):
        raise SpatialIntelligenceError("actors must be a list")
    if isinstance(collision_padding, bool) or not isinstance(collision_padding, (int, float)) or not math.isfinite(collision_padding) or collision_padding < 0:
        raise SpatialIntelligenceError("collision_padding must be finite and >= 0")
    normalized, seen = [], set()
    for i, actor in enumerate(actors):
        if not isinstance(actor, dict):
            raise SpatialIntelligenceError(f"actors[{i}] must be an object")
        actor_id = actor.get("actor_id")
        if not isinstance(actor_id, str) or not actor_id.strip() or actor_id in seen:
            raise SpatialIntelligenceError("actor_id values must be non-empty and unique")
        seen.add(actor_id)
        position = _vector3(actor.get("position"), f"{actor_id}.position")
        radius = actor.get("radius", 0.5)
        if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius < 0:
            raise SpatialIntelligenceError(f"{actor_id}.radius must be finite and >= 0")
        normalized.append({"actor_id": actor_id, "position": position, "radius": float(radius)})
    pairs, nearest = [], {a["actor_id"]: None for a in normalized}
    for i, left in enumerate(normalized):
        for right in normalized[i + 1:]:
            distance = math.dist(left["position"], right["position"])
            required = left["radius"] + right["radius"] + float(collision_padding)
            collision = distance < required
            pairs.append({"actor_a": left["actor_id"], "actor_b": right["actor_id"],
                          "distance": distance, "required_clearance": required,
                          "collision": collision, "overlap": max(0.0, required - distance)})
            for actor, other in ((left, right), (right, left)):
                current = nearest[actor["actor_id"]]
                if current is None or distance < current["distance"]:
                    nearest[actor["actor_id"]] = {"actor_id": other["actor_id"], "distance": distance}
    return {"actor_count": len(normalized), "pair_count": len(pairs),
            "collision_count": sum(1 for p in pairs if p["collision"]),
            "pairs": pairs, "nearest_neighbors": nearest}

def build_character_formation(
    actor_ids: list[str], formation: str = "line", origin: Any = (0, 0, 0),
    spacing: float = 2.0, columns: int | None = None,
    radii: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Build deterministic line, circle, or grid placements on the XZ plane."""
    if not isinstance(actor_ids, list) or any(not isinstance(x, str) or not x.strip() for x in actor_ids):
        raise SpatialIntelligenceError("actor_ids must be a list of non-empty strings")
    if len(set(actor_ids)) != len(actor_ids):
        raise SpatialIntelligenceError("actor_ids must be unique")
    if formation not in {"line", "circle", "grid"}:
        raise SpatialIntelligenceError("formation must be line, circle or grid")
    if isinstance(spacing, bool) or not isinstance(spacing, (int, float)) or not math.isfinite(spacing) or spacing <= 0:
        raise SpatialIntelligenceError("spacing must be finite and > 0")
    ox, oy, oz = _vector3(origin, "origin")
    radii = {} if radii is None else radii
    if not isinstance(radii, dict):
        raise SpatialIntelligenceError("radii must be an object")
    checked_radii = {}
    for actor_id in actor_ids:
        radius = radii.get(actor_id, 0.5)
        if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius < 0:
            raise SpatialIntelligenceError(f"radius for {actor_id} must be finite and >= 0")
        checked_radii[actor_id] = float(radius)
    if actor_ids and spacing < 2 * max(checked_radii.values()):
        raise SpatialIntelligenceError("spacing is too small for the largest actor radius")
    count = len(actor_ids)
    positions = []
    if formation == "line":
        start = -(count - 1) * spacing / 2
        positions = [(ox + start + i * spacing, oy, oz) for i in range(count)]
    elif formation == "circle":
        if count == 1:
            positions = [(ox, oy, oz)]
        else:
            ring_radius = spacing / (2 * math.sin(math.pi / count))
            positions = [(ox + ring_radius * math.cos(2 * math.pi * i / count), oy,
                          oz + ring_radius * math.sin(2 * math.pi * i / count)) for i in range(count)]
    else:
        if columns is None:
            columns = max(1, math.ceil(math.sqrt(count)))
        if isinstance(columns, bool) or not isinstance(columns, int) or columns <= 0:
            raise SpatialIntelligenceError("columns must be a positive integer")
        rows = math.ceil(count / columns) if count else 0
        for i in range(count):
            row, col = divmod(i, columns)
            positions.append((ox + (col - (columns - 1) / 2) * spacing, oy,
                              oz + (row - (rows - 1) / 2) * spacing))
    placements = [{"actor_id": actor_id, "position": list(position),
                   "radius": checked_radii[actor_id]} for actor_id, position in zip(actor_ids, positions)]
    analysis = analyze_actor_spacing(placements)
    return {"formation": formation, "origin": [ox, oy, oz], "spacing": float(spacing),
            "placements": placements, "clearance": analysis,
            "is_clear": analysis["collision_count"] == 0}

def validate_formation_clearance(placements: list[dict[str, Any]], padding: float = 0.0) -> dict[str, Any]:
    """Validate a proposed placement batch using authored bounding radii."""
    report = analyze_actor_spacing(placements, collision_padding=padding)
    return {**report, "is_clear": report["collision_count"] == 0}
