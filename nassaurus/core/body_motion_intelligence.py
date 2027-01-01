"""Renderer-neutral body pose transitions and footstep cue planning.

This module authors timing and normalized pose intent only. It does not evaluate
skeletons, solve biomechanics, or execute animation in a renderer.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Mapping, Sequence

BODY_PARTS = frozenset({
    "root", "torso", "head", "left_arm", "right_arm",
    "left_leg", "right_leg", "left_hand", "right_hand",
})
EASINGS = frozenset({"linear", "smoothstep"})
SIDES = frozenset({"left", "right"})


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{field} must be a finite number")
    return float(value)


def _pose(value: Mapping[str, Any], field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be a mapping")
    result: dict[str, Any] = {}
    for part, target in value.items():
        if part not in BODY_PARTS:
            raise ValueError(f"unsupported body part: {part}")
        if isinstance(target, (list, tuple)):
            if len(target) not in (2, 3):
                raise ValueError(f"{field}.{part} vectors must have 2 or 3 values")
            result[part] = tuple(_number(v, f"{field}.{part}") for v in target)
        else:
            result[part] = _number(target, f"{field}.{part}")
    return result


@dataclass(frozen=True)
class PoseTransition:
    transition_id: str
    actor_id: str
    start: float
    duration: float
    from_pose: Mapping[str, Any]
    to_pose: Mapping[str, Any]
    easing: str = "smoothstep"
    priority: int = 0


@dataclass(frozen=True)
class FootstepCue:
    cue_id: str
    actor_id: str
    side: str
    start: float
    duration: float
    contact_ratio: float = 0.6
    stride_phase: float = 0.0


def compile_body_motion_plan(
    actor_ids: Sequence[str],
    transitions: Sequence[PoseTransition],
    footsteps: Sequence[FootstepCue] = (),
) -> dict[str, Any]:
    actors = set(actor_ids)
    if len(actors) != len(actor_ids) or any(not isinstance(a, str) or not a for a in actor_ids):
        raise ValueError("actor_ids must be unique non-empty strings")
    ids: set[str] = set()
    compiled_transitions = []
    for item in transitions:
        if not item.transition_id or item.transition_id in ids:
            raise ValueError("transition IDs must be unique and non-empty")
        ids.add(item.transition_id)
        if item.actor_id not in actors:
            raise ValueError(f"unknown actor: {item.actor_id}")
        start, duration = _number(item.start, "start"), _number(item.duration, "duration")
        if start < 0 or duration <= 0:
            raise ValueError("transition start must be >= 0 and duration > 0")
        if item.easing not in EASINGS:
            raise ValueError(f"unsupported easing: {item.easing}")
        if isinstance(item.priority, bool) or not isinstance(item.priority, int):
            raise ValueError("priority must be an integer")
        source, target = _pose(item.from_pose, "from_pose"), _pose(item.to_pose, "to_pose")
        if set(source) != set(target):
            raise ValueError("from_pose and to_pose must address the same body parts")
        compiled_transitions.append({
            "id": item.transition_id, "actor_id": item.actor_id,
            "start": start, "duration": duration, "end": start + duration,
            "from_pose": source, "to_pose": target,
            "easing": item.easing, "priority": item.priority,
        })

    compiled_steps = []
    for item in footsteps:
        if not item.cue_id or item.cue_id in ids:
            raise ValueError("cue IDs must be unique and non-empty")
        ids.add(item.cue_id)
        if item.actor_id not in actors:
            raise ValueError(f"unknown actor: {item.actor_id}")
        if item.side not in SIDES:
            raise ValueError("footstep side must be left or right")
        start, duration = _number(item.start, "start"), _number(item.duration, "duration")
        ratio, phase = _number(item.contact_ratio, "contact_ratio"), _number(item.stride_phase, "stride_phase")
        if start < 0 or duration <= 0 or not 0 <= ratio <= 1:
            raise ValueError("invalid footstep timing or contact_ratio")
        compiled_steps.append({
            "id": item.cue_id, "actor_id": item.actor_id, "side": item.side,
            "start": start, "duration": duration, "end": start + duration,
            "contact_ratio": ratio, "stride_phase": phase,
        })
    return {
        "schema": "nassaurus.body_motion_plan.v1",
        "actors": list(actor_ids),
        "transitions": sorted(compiled_transitions, key=lambda x: (x["start"], x["actor_id"], x["id"])),
        "footsteps": sorted(compiled_steps, key=lambda x: (x["start"], x["actor_id"], x["side"], x["id"])),
    }


def _interpolate(a: Any, b: Any, t: float) -> Any:
    if isinstance(a, tuple):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def sample_body_motion_plan(plan: Mapping[str, Any], time: float) -> dict[str, Any]:
    now = _number(time, "time")
    if now < 0:
        raise ValueError("time must be >= 0")
    active = []
    for transition in plan["transitions"]:
        if transition["start"] <= now <= transition["end"]:
            raw = min(1.0, max(0.0, (now - transition["start"]) / transition["duration"]))
            eased = raw if transition["easing"] == "linear" else raw * raw * (3 - 2 * raw)
            pose = {part: _interpolate(transition["from_pose"][part], transition["to_pose"][part], eased)
                    for part in transition["from_pose"]}
            active.append({
                "id": transition["id"], "actor_id": transition["actor_id"],
                "progress": eased, "priority": transition["priority"], "pose": pose,
            })
    steps = []
    for cue in plan["footsteps"]:
        if cue["start"] <= now <= cue["end"]:
            progress = (now - cue["start"]) / cue["duration"]
            steps.append({
                "id": cue["id"], "actor_id": cue["actor_id"], "side": cue["side"],
                "progress": progress,
                "in_contact": progress <= cue["contact_ratio"],
                "stride_phase": (cue["stride_phase"] + progress) % 1.0,
            })
    return {"time": now, "active_transitions": active, "active_footsteps": steps}


def to_body_motion_manifest(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached JSON-compatible manifest for downstream adapters."""
    import copy
    return copy.deepcopy(dict(plan))
