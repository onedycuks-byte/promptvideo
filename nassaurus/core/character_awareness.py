"""Deterministic environment awareness snapshots for character planning."""
from __future__ import annotations
from copy import deepcopy
import math
from typing import Any, Sequence

class CharacterAwarenessError(ValueError):
    """Invalid actor or environment perception input."""

def _vec(value: Any, label: str) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise CharacterAwarenessError(f"{label} must contain three finite numbers")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise CharacterAwarenessError(f"{label} must contain three finite numbers")
    return tuple(float(v) for v in value)

def _radius(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise CharacterAwarenessError(f"{label} must be finite and >= 0")
    return float(value)

def build_character_awareness(actor_states: Sequence[dict[str, Any]],
        environment_objects: Sequence[dict[str, Any]], *,
        scene_context: dict[str, Any] | None = None,
        default_sense_radius: float = 8.0) -> dict[str, Any]:
    """Build per-actor nearby-object/actor snapshots using 3D Euclidean distance.

    This is an authored-radius proximity model, not optical perception: no
    raycasts, occlusion, mesh geometry, physics, or inferred object semantics.
    """
    if not isinstance(actor_states, (list, tuple)) or not isinstance(environment_objects, (list, tuple)):
        raise CharacterAwarenessError("actor_states and environment_objects must be sequences")
    if scene_context is None:
        scene_context = {}
    if not isinstance(scene_context, dict):
        raise CharacterAwarenessError("scene_context must be an object")
    default_radius = _radius(default_sense_radius, "default_sense_radius")
    actors, actor_ids = [], set()
    for i, raw in enumerate(actor_states):
        if not isinstance(raw, dict):
            raise CharacterAwarenessError(f"actor_states[{i}] must be an object")
        aid = raw.get("actor_id")
        if not isinstance(aid, str) or not aid.strip() or aid in actor_ids:
            raise CharacterAwarenessError("actor IDs must be unique non-empty strings")
        actor_ids.add(aid)
        actors.append({"actor_id": aid, "position": _vec(raw.get("position"), f"{aid}.position"),
                       "sense_radius": _radius(raw.get("sense_radius", default_radius), f"{aid}.sense_radius")})
    objects, object_ids = [], set()
    for i, raw in enumerate(environment_objects):
        if not isinstance(raw, dict):
            raise CharacterAwarenessError(f"environment_objects[{i}] must be an object")
        oid = raw.get("id")
        if not isinstance(oid, str) or not oid.strip() or oid in object_ids or oid in actor_ids:
            raise CharacterAwarenessError("environment object IDs must be unique and distinct from actor IDs")
        object_ids.add(oid)
        tags = raw.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            raise CharacterAwarenessError(f"{oid}.tags must be a list of strings")
        objects.append({"id": oid, "name": raw.get("name", oid),
                        "category": raw.get("category", "object"),
                        "position": _vec(raw.get("position"), f"{oid}.position"),
                        "radius": _radius(raw.get("radius", 0.0), f"{oid}.radius"),
                        "tags": list(tags), "metadata": deepcopy(raw.get("metadata", {}))})
        if not isinstance(objects[-1]["name"], str) or not isinstance(objects[-1]["category"], str):
            raise CharacterAwarenessError(f"{oid}: name and category must be strings")
        if not isinstance(objects[-1]["metadata"], dict):
            raise CharacterAwarenessError(f"{oid}.metadata must be an object")

    snapshots = {}
    for actor in actors:
        aid, pos, sense = actor["actor_id"], actor["position"], actor["sense_radius"]
        nearby_actors, nearby_objects = [], []
        for other in actors:
            if other["actor_id"] == aid:
                continue
            distance = math.dist(pos, other["position"])
            if distance <= sense:
                nearby_actors.append({"actor_id": other["actor_id"], "distance": distance})
        for obj in objects:
            distance = math.dist(pos, obj["position"])
            if distance <= sense:
                nearby_objects.append({"id": obj["id"], "name": obj["name"],
                    "category": obj["category"], "distance": distance,
                    "surface_distance": max(0.0, distance - obj["radius"]),
                    "tags": list(obj["tags"]), "metadata": deepcopy(obj["metadata"])})
        nearby_actors.sort(key=lambda item: (item["distance"], item["actor_id"]))
        nearby_objects.sort(key=lambda item: (item["distance"], item["id"]))
        snapshots[aid] = {"position": list(pos), "sense_radius": sense,
            "nearby_actors": nearby_actors, "nearby_objects": nearby_objects,
            "nearest_actor": deepcopy(nearby_actors[0]) if nearby_actors else None,
            "nearest_object": deepcopy(nearby_objects[0]) if nearby_objects else None,
            "nearby_actor_count": len(nearby_actors), "nearby_object_count": len(nearby_objects)}
    return {"schema": "nassaurus.character-awareness.v1",
            "actors": snapshots, "scene_context": deepcopy(scene_context),
            "actor_count": len(actors), "object_count": len(objects)}

def to_character_awareness_manifest(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Return a detached awareness manifest suitable for decision rules."""
    return deepcopy(snapshot)
