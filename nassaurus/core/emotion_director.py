"""Renderer-neutral emotion and reaction cue planning for Nassaurus Studio."""
from __future__ import annotations
from typing import Any

EMOTIONS = {"neutral", "happy", "sad", "angry", "afraid", "surprised", "curious", "concerned", "disgusted", "embarrassed"}
SOURCES = {"manual", "dialogue", "action", "interaction"}
EASING = {"linear", "smoothstep"}

class EmotionPlanError(ValueError):
    """Invalid emotion or reaction plan."""

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def _ease(value: float, mode: str) -> float:
    value = max(0.0, min(1.0, value))
    return value if mode == "linear" else value * value * (3.0 - 2.0 * value)

def compile_emotion_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize emotion cues and event-to-emotion reaction rules."""
    if not isinstance(plan, dict):
        raise EmotionPlanError("plan must be an object")
    actors, raw_cues = plan.get("actors"), plan.get("cues")
    if not isinstance(actors, list) or not actors or any(not isinstance(a, str) or not a.strip() for a in actors):
        raise EmotionPlanError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise EmotionPlanError("actor ids must be unique")
    if not isinstance(raw_cues, list):
        raise EmotionPlanError("cues must be a list")
    cues, ids = [], set()
    for i, item in enumerate(raw_cues):
        label = f"cues[{i}]"
        if not isinstance(item, dict):
            raise EmotionPlanError(f"{label} must be an object")
        cid, actor, emotion = item.get("id"), item.get("actor_id"), item.get("emotion")
        if not isinstance(cid, str) or not cid.strip() or cid in ids:
            raise EmotionPlanError(f"{label}.id must be non-empty and unique")
        ids.add(cid)
        if actor not in actors:
            raise EmotionPlanError(f"{cid}: unknown actor_id {actor}")
        if emotion not in EMOTIONS:
            raise EmotionPlanError(f"{cid}: unsupported emotion {emotion}")
        start, duration = item.get("start"), item.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0:
            raise EmotionPlanError(f"{cid}: start must be >= 0 and duration > 0")
        intensity = item.get("intensity", 1.0)
        if not _number(intensity) or not 0.0 <= intensity <= 1.0:
            raise EmotionPlanError(f"{cid}: intensity must be between 0 and 1")
        fade_in, fade_out = item.get("fade_in", 0.0), item.get("fade_out", 0.0)
        if not _number(fade_in) or not _number(fade_out) or fade_in < 0 or fade_out < 0 or fade_in > duration or fade_out > duration or fade_in + fade_out > duration:
            raise EmotionPlanError(f"{cid}: fades must fit within duration")
        priority = item.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise EmotionPlanError(f"{cid}: priority must be an integer")
        source = item.get("source", "manual")
        if source not in SOURCES:
            raise EmotionPlanError(f"{cid}: unsupported source")
        trigger = item.get("trigger")
        if trigger is not None and (not isinstance(trigger, str) or not trigger.strip()):
            raise EmotionPlanError(f"{cid}: trigger must be a non-empty string")
        easing = item.get("easing", "smoothstep")
        if easing not in EASING:
            raise EmotionPlanError(f"{cid}: easing must be linear or smoothstep")
        target_actor = item.get("target_actor_id")
        if target_actor is not None and target_actor not in actors:
            raise EmotionPlanError(f"{cid}: unknown target_actor_id {target_actor}")
        cues.append({"id": cid, "actor_id": actor, "emotion": emotion,
            "start": float(start), "duration": float(duration), "end": float(start + duration),
            "intensity": float(intensity), "fade_in": float(fade_in), "fade_out": float(fade_out),
            "priority": priority, "source": source, "trigger": trigger,
            "target_actor_id": target_actor, "easing": easing})
    cues.sort(key=lambda c: (c["start"], -c["priority"], c["id"]))
    return {"actors": list(actors), "duration": max((c["end"] for c in cues), default=0.0), "cues": cues}

def sample_emotions(compiled: dict[str, Any], time_seconds: float, actor_id: str | None = None) -> list[dict[str, Any]]:
    """Sample active cues and calculate fade-weighted intensity at time t."""
    if not _number(time_seconds) or time_seconds < 0:
        raise EmotionPlanError("time_seconds must be >= 0")
    if actor_id is not None and actor_id not in compiled.get("actors", []):
        raise EmotionPlanError(f"unknown actor_id: {actor_id}")
    result = []
    for cue in compiled.get("cues", []):
        if not cue["start"] <= time_seconds < cue["end"]:
            continue
        if actor_id is not None and cue["actor_id"] != actor_id:
            continue
        elapsed, remaining = time_seconds - cue["start"], cue["end"] - time_seconds
        weight = 1.0
        if cue["fade_in"] > 0 and elapsed < cue["fade_in"]:
            weight = min(weight, _ease(elapsed / cue["fade_in"], cue["easing"]))
        if cue["fade_out"] > 0 and remaining < cue["fade_out"]:
            weight = min(weight, _ease(remaining / cue["fade_out"], cue["easing"]))
        result.append({**cue, "weight": round(cue["intensity"] * weight, 6)})
    return sorted(result, key=lambda c: (-c["priority"], c["id"]))

def compile_reaction_cues(compiled: dict[str, Any], event: dict[str, Any], time_seconds: float) -> list[dict[str, Any]]:
    """Instantiate rules whose trigger matches event.name and optional event actor."""
    if not isinstance(event, dict):
        raise EmotionPlanError("event must be an object")
    name, event_actor = event.get("name"), event.get("actor_id")
    if not isinstance(name, str) or not name.strip():
        raise EmotionPlanError("event.name must be a non-empty string")
    if event_actor is not None and event_actor not in compiled.get("actors", []):
        raise EmotionPlanError(f"unknown event actor_id {event_actor}")
    if not _number(time_seconds) or time_seconds < 0:
        raise EmotionPlanError("time_seconds must be >= 0")
    generated = []
    for rule in compiled.get("cues", []):
        if rule["source"] not in {"dialogue", "action", "interaction"} or rule["trigger"] != name:
            continue
        if rule["target_actor_id"] is not None and rule["target_actor_id"] != event_actor:
            continue
        generated.append({**rule, "id": f'{rule["id"]}@{time_seconds:g}',
            "start": float(time_seconds), "end": float(time_seconds) + rule["duration"],
            "triggered_by": name, "event_actor_id": event_actor})
    return sorted(generated, key=lambda c: (-c["priority"], c["id"]))

def to_acting_cues(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    """Export semantic emotion intent as face/head acting cues."""
    return [{"id": c["id"], "actor_id": c["actor_id"], "action": "react",
        "start": c["start"], "duration": c["duration"], "end": c["end"],
        "priority": c["priority"], "blend_mode": "additive", "mask": ["face", "head"],
        "expression": c["emotion"], "params": {"intensity": c["intensity"],
        "fade_in": c["fade_in"], "fade_out": c["fade_out"], "source": c["source"],
        "trigger": c["trigger"], "easing": c["easing"]}}
        for c in compiled.get("cues", [])]
