"""Deterministic prop and scene-state planning for Nassaurus Studio."""
from __future__ import annotations

from typing import Any

PROP_ACTIONS = {"move", "attach", "release", "show", "hide", "activate", "deactivate"}


class PropScenePlanError(ValueError):
    """Invalid prop/scene plan."""


def _vec(value: Any, label: str, *, positive: bool = False) -> list[float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise PropScenePlanError(f"{label} must contain exactly 3 numbers")
    if any(not isinstance(n, (int, float)) or isinstance(n, bool) for n in value):
        raise PropScenePlanError(f"{label} must contain exactly 3 numbers")
    if positive and any(n <= 0 for n in value):
        raise PropScenePlanError(f"{label} values must be > 0")
    return [float(n) for n in value]


def compile_prop_scene(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate prop definitions and timed events; no renderer or physics required."""
    if not isinstance(plan, dict):
        raise PropScenePlanError("plan must be an object")
    actors, raw_props, raw_events = plan.get("actors"), plan.get("props"), plan.get("events")
    if not isinstance(actors, list) or any(not isinstance(x, str) or not x.strip() for x in actors):
        raise PropScenePlanError("actors must be a list of non-empty ids")
    if len(set(actors)) != len(actors):
        raise PropScenePlanError("actor ids must be unique")
    if not isinstance(raw_props, list) or not raw_props:
        raise PropScenePlanError("props must be a non-empty list")
    props: dict[str, dict[str, Any]] = {}
    for i, prop in enumerate(raw_props):
        if not isinstance(prop, dict):
            raise PropScenePlanError(f"props[{i}] must be an object")
        pid = prop.get("id")
        if not isinstance(pid, str) or not pid.strip() or pid in props:
            raise PropScenePlanError(f"props[{i}].id must be non-empty and unique")
        position = _vec(prop.get("position", [0, 0, 0]), f"{pid}.position")
        rotation = _vec(prop.get("rotation", [0, 0, 0]), f"{pid}.rotation")
        scale = _vec(prop.get("scale", [1, 1, 1]), f"{pid}.scale", positive=True)
        owner = prop.get("owner")
        if owner is not None and owner not in actors:
            raise PropScenePlanError(f"{pid}: unknown owner {owner}")
        visible, active = prop.get("visible", True), prop.get("active", True)
        if not isinstance(visible, bool) or not isinstance(active, bool):
            raise PropScenePlanError(f"{pid}: visible and active must be booleans")
        props[pid] = {"id": pid, "name": prop.get("name", pid), "position": position,
                      "rotation": rotation, "scale": scale, "owner": owner,
                      "visible": visible, "active": active}
    if not isinstance(raw_events, list):
        raise PropScenePlanError("events must be a list")
    events, ids = [], set()
    for i, event in enumerate(raw_events):
        if not isinstance(event, dict):
            raise PropScenePlanError(f"events[{i}] must be an object")
        eid, pid, action = event.get("id"), event.get("prop_id"), event.get("action")
        if not isinstance(eid, str) or not eid.strip() or eid in ids:
            raise PropScenePlanError(f"events[{i}].id must be non-empty and unique")
        ids.add(eid)
        if pid not in props:
            raise PropScenePlanError(f"{eid}: unknown prop_id {pid}")
        if action not in PROP_ACTIONS:
            raise PropScenePlanError(f"{eid}: unsupported action {action}")
        at = event.get("at")
        if not isinstance(at, (int, float)) or isinstance(at, bool) or at < 0:
            raise PropScenePlanError(f"{eid}: at must be >= 0")
        normalized = {"id": eid, "prop_id": pid, "action": action, "at": float(at)}
        if action == "move":
            normalized["position"] = _vec(event.get("position"), f"{eid}.position")
            if "rotation" in event:
                normalized["rotation"] = _vec(event["rotation"], f"{eid}.rotation")
        if action == "attach":
            owner = event.get("actor_id")
            if owner not in actors:
                raise PropScenePlanError(f"{eid}: attach requires a known actor_id")
            normalized["actor_id"] = owner
        events.append(normalized)
    events.sort(key=lambda e: e["at"])  # stable: preserve authoring order for simultaneous events
    return {"actors": list(actors), "props": list(props.values()), "events": events,
            "duration": max((e["at"] for e in events), default=0.0)}


def sample_prop_scene(compiled: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    """Return prop states after applying all events at or before the requested time."""
    if not isinstance(time_seconds, (int, float)) or isinstance(time_seconds, bool) or time_seconds < 0:
        raise PropScenePlanError("time_seconds must be >= 0")
    states = {p["id"]: {**p, "position": list(p["position"]),
                        "rotation": list(p["rotation"]), "scale": list(p["scale"])}
              for p in compiled["props"]}
    for event in compiled["events"]:
        if event["at"] > time_seconds:
            break
        state = states[event["prop_id"]]
        action = event["action"]
        if action == "move":
            state["position"] = list(event["position"])
            if "rotation" in event:
                state["rotation"] = list(event["rotation"])
        elif action == "attach":
            state["owner"] = event["actor_id"]
        elif action == "release":
            state["owner"] = None
        elif action == "show":
            state["visible"] = True
        elif action == "hide":
            state["visible"] = False
        elif action == "activate":
            state["active"] = True
        elif action == "deactivate":
            state["active"] = False
    return {"time_seconds": float(time_seconds), "props": list(states.values())}


def prop_state_at(compiled: dict[str, Any], prop_id: str, time_seconds: float) -> dict[str, Any]:
    """Convenience lookup for one prop's sampled state."""
    result = sample_prop_scene(compiled, time_seconds)
    for prop in result["props"]:
        if prop["id"] == prop_id:
            return prop
    raise PropScenePlanError(f"unknown prop_id: {prop_id}")
