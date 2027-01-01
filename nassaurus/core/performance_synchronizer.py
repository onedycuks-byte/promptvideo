"""Cross-channel character performance synchronization.

Provides deterministic beat/marker alignment metadata for already-authored cues.
It does not synthesize speech, facial motion, animation clips, or audio.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Sequence


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be finite")
    return float(value)


@dataclass(frozen=True)
class PerformanceCue:
    cue_id: str
    actor_id: str
    channel: str
    start: float
    duration: float
    sync_group: str | None = None
    priority: int = 0
    payload: Any = None


@dataclass(frozen=True)
class PerformanceMarker:
    marker_id: str
    time: float
    kind: str = "beat"


def compile_performance_timeline(
    actor_ids: Sequence[str],
    cues: Sequence[PerformanceCue],
    markers: Sequence[PerformanceMarker] = (),
) -> dict[str, Any]:
    actors = list(actor_ids)
    if not actors or any(not isinstance(a, str) or not a.strip() for a in actors) or len(set(actors)) != len(actors):
        raise ValueError("actor_ids must be unique non-empty strings")
    ids: set[str] = set()
    normalized_cues = []
    for cue in cues:
        if not cue.cue_id or cue.cue_id in ids:
            raise ValueError("cue IDs must be unique and non-empty")
        ids.add(cue.cue_id)
        if cue.actor_id not in actors:
            raise ValueError(f"unknown actor: {cue.actor_id}")
        if not isinstance(cue.channel, str) or not cue.channel.strip():
            raise ValueError("channel must be a non-empty string")
        start, duration = _finite(cue.start, "start"), _finite(cue.duration, "duration")
        if start < 0 or duration <= 0:
            raise ValueError("cue start must be >= 0 and duration > 0")
        if cue.sync_group is not None and (not isinstance(cue.sync_group, str) or not cue.sync_group.strip()):
            raise ValueError("sync_group must be a non-empty string or null")
        if isinstance(cue.priority, bool) or not isinstance(cue.priority, int):
            raise ValueError("priority must be an integer")
        normalized_cues.append({
            "id": cue.cue_id, "actor_id": cue.actor_id, "channel": cue.channel,
            "start": start, "duration": duration, "end": start + duration,
            "sync_group": cue.sync_group, "priority": cue.priority, "payload": cue.payload,
        })
    normalized_markers = []
    for marker in markers:
        if not marker.marker_id or marker.marker_id in ids:
            raise ValueError("marker IDs must be unique and non-empty")
        ids.add(marker.marker_id)
        time = _finite(marker.time, "marker time")
        if time < 0 or not isinstance(marker.kind, str) or not marker.kind.strip():
            raise ValueError("marker time must be >= 0 and kind must be non-empty")
        normalized_markers.append({"id": marker.marker_id, "time": time, "kind": marker.kind})
    groups: dict[str, list[dict[str, Any]]] = {}
    for cue in normalized_cues:
        if cue["sync_group"]:
            groups.setdefault(cue["sync_group"], []).append(cue)
    sync_groups = []
    for name, items in sorted(groups.items()):
        anchor = min(item["start"] for item in items)
        sync_groups.append({
            "id": name, "anchor": anchor,
            "members": [item["id"] for item in sorted(items, key=lambda x: (x["start"], x["actor_id"], x["channel"], x["id"]))],
            "offsets": {item["id"]: item["start"] - anchor for item in items},
        })
    return {
        "schema": "nassaurus.performance-timeline.v1",
        "actors": actors,
        "duration": max([c["end"] for c in normalized_cues] + [m["time"] for m in normalized_markers] + [0.0]),
        "cues": sorted(normalized_cues, key=lambda x: (x["start"], x["actor_id"], x["channel"], x["id"])),
        "markers": sorted(normalized_markers, key=lambda x: (x["time"], x["id"])),
        "sync_groups": sync_groups,
    }


def sample_performance_timeline(plan: dict[str, Any], time: float) -> dict[str, Any]:
    now = _finite(time, "time")
    if now < 0:
        raise ValueError("time must be >= 0")
    active = []
    for cue in plan["cues"]:
        if cue["start"] <= now < cue["end"]:
            active.append({
                **cue,
                "progress": (now - cue["start"]) / cue["duration"],
                "elapsed": now - cue["start"],
                "remaining": cue["end"] - now,
            })
    markers = [m for m in plan["markers"] if abs(m["time"] - now) <= 1e-9]
    groups = []
    for group in plan["sync_groups"]:
        members = [cue for cue in active if cue["id"] in group["members"]]
        if members:
            groups.append({"id": group["id"], "active_member_ids": [m["id"] for m in members]})
    return {"time": now, "active_cues": active, "markers": markers, "active_sync_groups": groups}


def to_performance_timeline_manifest(plan: dict[str, Any]) -> dict[str, Any]:
    import copy
    return copy.deepcopy(plan)
