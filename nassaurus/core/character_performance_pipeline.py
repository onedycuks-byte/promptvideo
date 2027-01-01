"""Unified, renderer-neutral character performance pipeline.

Combines already-authored subsystem descriptors into one deterministic timeline.
It does not generate animation, load GLB assets, or invoke a renderer.
"""
from __future__ import annotations

from copy import deepcopy
from math import isfinite
from typing import Any, Sequence


class CharacterPerformancePipelineError(ValueError):
    """Invalid unified character performance input."""


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise CharacterPerformancePipelineError(f"{field} must be finite")
    return float(value)


def compile_character_performance(
    actor_ids: Sequence[str], tracks: Sequence[dict[str, Any]],
    markers: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """Validate and compile heterogeneous authored tracks into one timeline."""
    actors = list(actor_ids)
    if (not actors or any(not isinstance(a, str) or not a.strip() for a in actors)
            or len(set(actors)) != len(actors)):
        raise CharacterPerformancePipelineError("actor_ids must be unique non-empty strings")
    if not isinstance(tracks, (list, tuple)):
        raise CharacterPerformancePipelineError("tracks must be a sequence")
    if not isinstance(markers, (list, tuple)):
        raise CharacterPerformancePipelineError("markers must be a sequence")

    normalized, ids = [], set()
    for index, raw in enumerate(tracks):
        label = f"tracks[{index}]"
        if not isinstance(raw, dict):
            raise CharacterPerformancePipelineError(f"{label} must be an object")
        tid, actor = raw.get("id"), raw.get("actor_id")
        if not isinstance(tid, str) or not tid.strip() or tid in ids:
            raise CharacterPerformancePipelineError("track IDs must be unique non-empty strings")
        ids.add(tid)
        if actor not in actors:
            raise CharacterPerformancePipelineError(f"{tid}: unknown actor_id")
        channel, source = raw.get("channel"), raw.get("source")
        if not isinstance(channel, str) or not channel.strip():
            raise CharacterPerformancePipelineError(f"{tid}: channel must be non-empty")
        if not isinstance(source, str) or not source.strip():
            raise CharacterPerformancePipelineError(f"{tid}: source must be non-empty")
        start, duration = _number(raw.get("start"), f"{tid}.start"), _number(raw.get("duration"), f"{tid}.duration")
        if start < 0 or duration <= 0:
            raise CharacterPerformancePipelineError(f"{tid}: start >= 0 and duration > 0 required")
        priority = raw.get("priority", 0)
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise CharacterPerformancePipelineError(f"{tid}: priority must be an integer")
        mode = raw.get("blend_mode", "override")
        if mode not in {"override", "additive", "layered"}:
            raise CharacterPerformancePipelineError(f"{tid}: unsupported blend_mode")
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            raise CharacterPerformancePipelineError(f"{tid}: payload must be an object")
        normalized.append({
            "id": tid, "actor_id": actor, "channel": channel, "source": source,
            "start": start, "duration": duration, "end": start + duration,
            "priority": priority, "blend_mode": mode, "payload": deepcopy(payload),
            "authored_index": index,
        })

    normalized_markers = []
    for raw in markers:
        if not isinstance(raw, dict):
            raise CharacterPerformancePipelineError("markers must contain objects")
        mid = raw.get("id")
        if not isinstance(mid, str) or not mid.strip() or mid in ids:
            raise CharacterPerformancePipelineError("marker IDs must be unique and distinct from track IDs")
        ids.add(mid)
        time = _number(raw.get("time"), f"{mid}.time")
        kind = raw.get("kind", "event")
        if time < 0 or not isinstance(kind, str) or not kind.strip():
            raise CharacterPerformancePipelineError(f"{mid}: invalid marker time or kind")
        normalized_markers.append({"id": mid, "time": time, "kind": kind})

    normalized.sort(key=lambda t: (t["start"], t["actor_id"], t["channel"], -t["priority"], t["authored_index"]))
    normalized_markers.sort(key=lambda m: (m["time"], m["id"]))
    duration = max([t["end"] for t in normalized] + [m["time"] for m in normalized_markers] + [0.0])
    return {
        "schema": "nassaurus.character-performance.v1",
        "actors": actors, "duration": duration,
        "tracks": normalized, "markers": normalized_markers,
    }


def sample_character_performance(plan: dict[str, Any], time_seconds: float,
                                 actor_id: str | None = None) -> dict[str, Any]:
    """Return active tracks at time; intervals are start-inclusive/end-exclusive."""
    now = _number(time_seconds, "time_seconds")
    if now < 0:
        raise CharacterPerformancePipelineError("time_seconds must be >= 0")
    if actor_id is not None and actor_id not in plan.get("actors", []):
        raise CharacterPerformancePipelineError(f"unknown actor_id: {actor_id}")
    active = []
    for track in plan.get("tracks", []):
        if track["start"] <= now < track["end"] and (actor_id is None or track["actor_id"] == actor_id):
            item = deepcopy(track)
            item["progress"] = (now - track["start"]) / track["duration"]
            item["elapsed"] = now - track["start"]
            item["remaining"] = track["end"] - now
            active.append(item)
    markers = [deepcopy(m) for m in plan.get("markers", []) if abs(m["time"] - now) <= 1e-9]
    return {"time_seconds": now, "active_tracks": active, "markers": markers}


def to_character_performance_manifest(plan: dict[str, Any]) -> dict[str, Any]:
    """Return a detached adapter-facing manifest."""
    return deepcopy(plan)
