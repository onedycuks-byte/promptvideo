"""Renderer-neutral character/prop interaction planning for Nassaurus Studio."""
from __future__ import annotations

from typing import Any

ALLOWED_TYPES = {"approach", "look_at", "point_to", "touch", "handshake", "give", "receive", "talk_to", "react_to"}
ALLOWED_TARGET_TYPES = {"actor", "prop"}
ALLOWED_CONTACT = {"none", "near", "touch", "grip"}


class InteractionPlanError(ValueError):
    """Invalid character interaction plan."""


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def compile_interaction_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize timed interactions without invoking a renderer."""
    if not isinstance(plan, dict):
        raise InteractionPlanError("plan must be an object")
    actors, props, raw = plan.get("actors"), plan.get("props", []), plan.get("interactions")
    if not isinstance(actors, list) or not actors or any(not isinstance(x, str) or not x.strip() for x in actors):
        raise InteractionPlanError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise InteractionPlanError("actor ids must be unique")
    if not isinstance(props, list) or any(not isinstance(x, str) or not x.strip() for x in props):
        raise InteractionPlanError("props must be a list of prop ids")
    if len(set(props)) != len(props):
        raise InteractionPlanError("prop ids must be unique")
    if not isinstance(raw, list) or not raw:
        raise InteractionPlanError("interactions must be a non-empty list")

    normalized: list[dict[str, Any]] = []
    ids: set[str] = set()
    for i, item in enumerate(raw):
        label = f"interactions[{i}]"
        if not isinstance(item, dict):
            raise InteractionPlanError(f"{label} must be an object")
        iid, actor, target_type, target = (item.get("id"), item.get("actor_id"),
                                           item.get("target_type"), item.get("target_id"))
        if not isinstance(iid, str) or not iid.strip() or iid in ids:
            raise InteractionPlanError(f"{label}.id must be non-empty and unique")
        ids.add(iid)
        if actor not in actors:
            raise InteractionPlanError(f"{iid}: unknown actor_id {actor}")
        if target_type not in ALLOWED_TARGET_TYPES:
            raise InteractionPlanError(f"{iid}: target_type must be actor or prop")
        valid_targets = actors if target_type == "actor" else props
        if target not in valid_targets:
            raise InteractionPlanError(f"{iid}: unknown {target_type} target {target}")
        if target_type == "actor" and target == actor:
            raise InteractionPlanError(f"{iid}: actor cannot interact with itself")
        kind = item.get("type")
        if kind not in ALLOWED_TYPES:
            raise InteractionPlanError(f"{iid}: unsupported interaction type {kind}")
        if target_type == "prop" and kind in {"handshake", "talk_to", "react_to"}:
            raise InteractionPlanError(f"{iid}: {kind} requires an actor target")
        start, duration = item.get("start"), item.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0:
            raise InteractionPlanError(f"{iid}: start must be >= 0 and duration > 0")
        contact = item.get("contact", "none")
        if contact not in ALLOWED_CONTACT:
            raise InteractionPlanError(f"{iid}: invalid contact")
        distance = item.get("distance")
        if distance is not None and (not _number(distance) or distance < 0):
            raise InteractionPlanError(f"{iid}: distance must be >= 0 or null")
        priority = item.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise InteractionPlanError(f"{iid}: priority must be an integer")
        cue = item.get("cue")
        if cue is not None and (not isinstance(cue, str) or not cue.strip()):
            raise InteractionPlanError(f"{iid}: cue must be a non-empty string")
        params = item.get("params", {})
        if not isinstance(params, dict):
            raise InteractionPlanError(f"{iid}: params must be an object")
        normalized.append({
            "id": iid, "actor_id": actor, "target_type": target_type, "target_id": target,
            "type": kind, "start": float(start), "duration": float(duration),
            "end": float(start + duration), "contact": contact,
            "distance": float(distance) if distance is not None else None,
            "priority": priority, "cue": cue, "params": dict(params),
        })
    normalized.sort(key=lambda x: (x["start"], -x["priority"], x["id"]))
    return {"actors": list(actors), "props": list(props),
            "duration": max(x["end"] for x in normalized), "interactions": normalized}


def active_interactions(compiled: dict[str, Any], time_seconds: float,
                        actor_id: str | None = None) -> list[dict[str, Any]]:
    """Return active interactions in [start, end), optionally involving one actor."""
    if not _number(time_seconds) or time_seconds < 0:
        raise InteractionPlanError("time_seconds must be >= 0")
    if actor_id is not None and actor_id not in compiled.get("actors", []):
        raise InteractionPlanError(f"unknown actor_id: {actor_id}")
    active = [x for x in compiled.get("interactions", [])
              if x["start"] <= time_seconds < x["end"]
              and (actor_id is None or x["actor_id"] == actor_id
                   or (x["target_type"] == "actor" and x["target_id"] == actor_id))]
    return sorted(active, key=lambda x: (-x["priority"], x["id"]))


def to_acting_cues(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    """Export interaction descriptors as acting-director cues; no motion is synthesized."""
    return [{
        "id": x["id"], "actor_id": x["actor_id"], "action": x["type"],
        "start": x["start"], "duration": x["duration"], "end": x["end"],
        "target": x["target_id"], "priority": x["priority"],
        "mask": ["root", "body", "head", "hands"],
        "params": {"target_type": x["target_type"], "contact": x["contact"],
                   "distance": x["distance"], "cue": x["cue"], **x["params"]},
    } for x in compiled["interactions"]]
