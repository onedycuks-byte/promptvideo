"""Unified renderer-neutral coordination of character performance cues.

This module schedules already-authored movement, acting, emotion, dialogue,
interaction and gaze cues. It does not generate animation or drive a renderer.
"""
from __future__ import annotations

from typing import Any

CUE_CHANNELS = {
    "movement": "locomotion",
    "acting": "body",
    "emotion": "face",
    "dialogue": "voice",
    "interaction": "interaction",
    "gaze": "gaze",
}
BLEND_MODES = {"override", "additive"}


class PerformancePlanError(ValueError):
    """Invalid coordinated performance plan."""


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def compile_performance_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize heterogeneous performance cues.

    Cues may overlap across channels. Override cues on the same actor/channel
    are retained and resolved deterministically at sample time by priority,
    then latest start, then authored order.
    """
    if not isinstance(plan, dict):
        raise PerformancePlanError("plan must be an object")
    actors, raw_cues = plan.get("actors"), plan.get("cues")
    if (not isinstance(actors, list) or not actors
            or any(not isinstance(a, str) or not a.strip() for a in actors)):
        raise PerformancePlanError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise PerformancePlanError("actor ids must be unique")
    if not isinstance(raw_cues, list):
        raise PerformancePlanError("cues must be a list")

    normalized, ids = [], set()
    for index, raw in enumerate(raw_cues):
        label = f"cues[{index}]"
        if not isinstance(raw, dict):
            raise PerformancePlanError(f"{label} must be an object")
        cue_id, actor, kind = raw.get("id"), raw.get("actor_id"), raw.get("type")
        if not isinstance(cue_id, str) or not cue_id.strip() or cue_id in ids:
            raise PerformancePlanError(f"{label}.id must be non-empty and unique")
        ids.add(cue_id)
        if actor not in actors:
            raise PerformancePlanError(f"{cue_id}: unknown actor_id {actor}")
        if kind not in CUE_CHANNELS:
            raise PerformancePlanError(f"{cue_id}: unsupported cue type {kind}")
        start, duration = raw.get("start"), raw.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0:
            raise PerformancePlanError(f"{cue_id}: start must be >= 0 and duration > 0")
        priority = raw.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise PerformancePlanError(f"{cue_id}: priority must be an integer")
        blend = raw.get("blend_mode", "override")
        if blend not in BLEND_MODES:
            raise PerformancePlanError(f"{cue_id}: invalid blend_mode")
        channel = raw.get("channel", CUE_CHANNELS[kind])
        if not isinstance(channel, str) or not channel.strip():
            raise PerformancePlanError(f"{cue_id}: channel must be a non-empty string")
        target_actor = raw.get("target_actor_id")
        if target_actor is not None and target_actor not in actors:
            raise PerformancePlanError(f"{cue_id}: unknown target_actor_id {target_actor}")
        target = raw.get("target")
        if target is not None and not isinstance(target, (str, dict, list)):
            raise PerformancePlanError(f"{cue_id}: target must be a string, object, list or null")
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            raise PerformancePlanError(f"{cue_id}: payload must be an object")
        end = float(start + duration)
        normalized.append({
            "id": cue_id, "actor_id": actor, "type": kind, "channel": channel,
            "start": float(start), "duration": float(duration), "end": end,
            "priority": priority, "blend_mode": blend, "target": target,
            "target_actor_id": target_actor, "payload": dict(payload),
            "authored_index": index,
        })

    normalized.sort(key=lambda cue: (cue["start"], -cue["priority"], cue["authored_index"]))
    return {
        "schema": "nassaurus.performance-coordination.v1",
        "actors": list(actors),
        "duration": max((cue["end"] for cue in normalized), default=0.0),
        "cues": normalized,
    }


def sample_performance_plan(
    compiled: dict[str, Any], time_seconds: float, actor_id: str | None = None
) -> dict[str, Any]:
    """Return active cues and deterministic channel winners at time t."""
    if not _number(time_seconds) or time_seconds < 0:
        raise PerformancePlanError("time_seconds must be >= 0")
    actors = compiled.get("actors", [])
    if actor_id is not None and actor_id not in actors:
        raise PerformancePlanError(f"unknown actor_id: {actor_id}")
    active = [
        cue for cue in compiled.get("cues", [])
        if cue["start"] <= time_seconds < cue["end"]
        and (actor_id is None or cue["actor_id"] == actor_id)
    ]
    active.sort(key=lambda cue: (
        cue["actor_id"], cue["channel"], -cue["priority"],
        -cue["start"], cue["authored_index"],
    ))
    winners, additive = {}, []
    for cue in active:
        if cue["blend_mode"] == "additive":
            additive.append(cue)
            continue
        key = (cue["actor_id"], cue["channel"])
        winners.setdefault(key, cue)
    winner_ids = {cue["id"] for cue in winners.values()}
    resolved = []
    for cue in active:
        item = {**cue, "effective": (
            cue["blend_mode"] == "additive" or cue["id"] in winner_ids
        )}
        resolved.append(item)
    return {
        "time_seconds": float(time_seconds),
        "actor_id": actor_id,
        "active_cues": resolved,
        "channel_winners": [
            {"actor_id": actor, "channel": channel, "cue_id": cue["id"]}
            for (actor, channel), cue in sorted(winners.items())
        ],
    }


def to_performance_manifest(compiled: dict[str, Any]) -> dict[str, Any]:
    """Export a stable adapter-facing manifest without renderer instructions."""
    return {
        "schema": compiled.get("schema", "nassaurus.performance-coordination.v1"),
        "actors": list(compiled.get("actors", [])),
        "duration": compiled.get("duration", 0.0),
        "tracks": [
            {
                "id": cue["id"], "actor_id": cue["actor_id"],
                "kind": cue["type"], "channel": cue["channel"],
                "start": cue["start"], "end": cue["end"],
                "priority": cue["priority"], "blend_mode": cue["blend_mode"],
                "target": cue["target"], "target_actor_id": cue["target_actor_id"],
                "payload": dict(cue["payload"]),
            }
            for cue in compiled.get("cues", [])
        ],
    }
