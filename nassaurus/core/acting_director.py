"""Renderer-neutral character acting and gesture plan compiler."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

ALLOWED_ACTIONS = {"idle", "walk", "turn_head", "point", "wave", "talk", "react"}
ALLOWED_BLEND_MODES = {"override", "additive"}
ALLOWED_EXPRESSIONS = {"neutral", "happy", "sad", "angry", "surprised", "curious", "concerned"}
ALLOWED_MASKS = {"root", "body", "head", "face", "left_arm", "right_arm", "legs", "hands", "voice", "camera", "props"}

class ActingPlanError(ValueError):
    """Invalid acting plan."""

@dataclass(frozen=True)
class ActingAction:
    id: str
    actor_id: str
    action: str
    start: float
    duration: float
    target: str | None = None
    priority: int = 0
    blend_mode: str = "override"
    mask: tuple[str, ...] = ("body",)
    expression: str | None = None
    speech_cue: str | None = None
    params: dict[str, Any] | None = None
    @property
    def end(self) -> float:
        return self.start + self.duration

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def compile_acting_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate, normalize, and deterministically order an acting plan."""
    if not isinstance(plan, dict):
        raise ActingPlanError("plan must be an object")
    actors, raw_actions = plan.get("actors"), plan.get("actions")
    if not isinstance(actors, list) or not actors or any(not isinstance(a, str) or not a.strip() for a in actors):
        raise ActingPlanError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise ActingPlanError("actor ids must be unique")
    if not isinstance(raw_actions, list) or not raw_actions:
        raise ActingPlanError("actions must be a non-empty list")
    actions: list[ActingAction] = []
    ids: set[str] = set()
    for i, item in enumerate(raw_actions):
        if not isinstance(item, dict):
            raise ActingPlanError(f"actions[{i}] must be an object")
        aid, actor, name = item.get("id"), item.get("actor_id"), item.get("action")
        if not isinstance(aid, str) or not aid.strip() or aid in ids:
            raise ActingPlanError(f"actions[{i}].id must be non-empty and unique")
        ids.add(aid)
        if actor not in actors:
            raise ActingPlanError(f"unknown actor_id: {actor}")
        if name not in ALLOWED_ACTIONS:
            raise ActingPlanError(f"unsupported action: {name}")
        start, duration = item.get("start"), item.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0:
            raise ActingPlanError(f"{aid}: start must be >= 0 and duration > 0")
        priority = item.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise ActingPlanError(f"{aid}: priority must be an integer")
        blend = item.get("blend_mode", "override")
        if blend not in ALLOWED_BLEND_MODES:
            raise ActingPlanError(f"{aid}: invalid blend_mode")
        mask = item.get("mask", ["body"])
        if not isinstance(mask, list) or not mask or any(m not in ALLOWED_MASKS for m in mask):
            raise ActingPlanError(f"{aid}: mask must contain supported body channels")
        if len(set(mask)) != len(mask):
            raise ActingPlanError(f"{aid}: mask entries must be unique")
        expression, target, speech = item.get("expression"), item.get("target"), item.get("speech_cue")
        if expression is not None and expression not in ALLOWED_EXPRESSIONS:
            raise ActingPlanError(f"{aid}: unsupported expression")
        if target is not None and (not isinstance(target, str) or not target.strip()):
            raise ActingPlanError(f"{aid}: target must be a non-empty string")
        if speech is not None and (not isinstance(speech, str) or not speech.strip()):
            raise ActingPlanError(f"{aid}: speech_cue must be a non-empty string")
        params = item.get("params", {})
        if not isinstance(params, dict):
            raise ActingPlanError(f"{aid}: params must be an object")
        actions.append(ActingAction(aid, actor, name, float(start), float(duration), target,
                                    priority, blend, tuple(mask), expression, speech, params))
    for i, left in enumerate(actions):
        for right in actions[i + 1:]:
            if left.actor_id != right.actor_id or left.blend_mode != "override" or right.blend_mode != "override":
                continue
            time_overlap = max(left.start, right.start) < min(left.end, right.end)
            mask_overlap = bool(set(left.mask) & set(right.mask))
            if time_overlap and mask_overlap:
                raise ActingPlanError(f"overlapping override actions conflict: {left.id} and {right.id}")
    ordered = sorted(actions, key=lambda a: (a.start, -a.priority, a.id))
    return {"actors": list(actors), "duration": max(a.end for a in actions),
            "actions": [{"id": a.id, "actor_id": a.actor_id, "action": a.action,
                         "start": a.start, "duration": a.duration, "end": a.end,
                         "target": a.target, "priority": a.priority, "blend_mode": a.blend_mode,
                         "mask": list(a.mask), "expression": a.expression,
                         "speech_cue": a.speech_cue, "params": a.params or {}} for a in ordered]}

def active_actions(compiled: dict[str, Any], time_seconds: float, actor_id: str | None = None) -> list[dict[str, Any]]:
    """Return active actions at t, ordered by descending priority and stable id."""
    if not _number(time_seconds) or time_seconds < 0:
        raise ActingPlanError("time_seconds must be >= 0")
    if actor_id is not None and actor_id not in compiled.get("actors", []):
        raise ActingPlanError(f"unknown actor_id: {actor_id}")
    active = [a for a in compiled["actions"] if a["start"] <= time_seconds < a["end"]
              and (actor_id is None or a["actor_id"] == actor_id)]
    return sorted(active, key=lambda a: (-a["priority"], a["id"]))

def to_animation_layers(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    """Export action descriptors for the renderer-neutral animation layer system."""
    return [{"id": a["id"], "actor_id": a["actor_id"], "clip_id": a["action"],
             "start": a["start"], "end": a["end"], "weight": 1.0,
             "mode": a["blend_mode"], "priority": a["priority"], "mask": a["mask"],
             "target": a["target"], "expression": a["expression"],
             "speech_cue": a["speech_cue"], "params": a["params"]} for a in compiled["actions"]]
