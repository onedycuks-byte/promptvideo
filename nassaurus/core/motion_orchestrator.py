"""Unified renderer-neutral motion and animation orchestration."""
from __future__ import annotations
from typing import Any

TRACK_KINDS = {"animation", "acting", "emotion", "dialogue", "lipsync", "interaction", "prop", "camera"}
BLEND_MODES = {"override", "additive"}

class MotionOrchestratorError(ValueError):
    """Invalid unified motion plan."""

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def compile_motion_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Compile scene-local tracks into one global, stable production timeline.

    Track payloads intentionally remain renderer-neutral. Animation tracks may
    reference existing GLB clip names, but this compiler never loads or plays them.
    """
    if not isinstance(plan, dict):
        raise MotionOrchestratorError("plan must be an object")
    actors, scenes, raw_tracks = plan.get("actors"), plan.get("scenes"), plan.get("tracks")
    if not isinstance(actors, list) or not actors or any(not isinstance(a, str) or not a.strip() for a in actors):
        raise MotionOrchestratorError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise MotionOrchestratorError("actor ids must be unique")
    if not isinstance(scenes, list) or not scenes:
        raise MotionOrchestratorError("scenes must be a non-empty list")
    scene_map, cursor = {}, 0.0
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise MotionOrchestratorError(f"scenes[{i}] must be an object")
        sid, duration, start = scene.get("id"), scene.get("duration"), scene.get("start", cursor)
        if not isinstance(sid, str) or not sid.strip() or sid in scene_map:
            raise MotionOrchestratorError("scene ids must be non-empty and unique")
        if not _number(start) or start < cursor or not _number(duration) or duration <= 0:
            raise MotionOrchestratorError(f"{sid}: invalid or overlapping scene timing")
        scene_map[sid] = {"start": float(start), "duration": float(duration),
                          "end": float(start + duration)}
        cursor = float(start + duration)
    if not isinstance(raw_tracks, list):
        raise MotionOrchestratorError("tracks must be a list")
    tracks, ids = [], set()
    for i, raw in enumerate(raw_tracks):
        label = f"tracks[{i}]"
        if not isinstance(raw, dict):
            raise MotionOrchestratorError(f"{label} must be an object")
        tid, kind, sid = raw.get("id"), raw.get("kind"), raw.get("scene_id")
        if not isinstance(tid, str) or not tid.strip() or tid in ids:
            raise MotionOrchestratorError(f"{label}.id must be non-empty and unique")
        ids.add(tid)
        if kind not in TRACK_KINDS:
            raise MotionOrchestratorError(f"{tid}: unsupported track kind")
        if sid not in scene_map:
            raise MotionOrchestratorError(f"{tid}: unknown scene_id")
        start, duration = raw.get("start"), raw.get("duration")
        scene = scene_map[sid]
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0 or start + duration > scene["duration"]:
            raise MotionOrchestratorError(f"{tid}: track timing must fit within scene")
        actor = raw.get("actor_id")
        if actor is not None and actor not in actors:
            raise MotionOrchestratorError(f"{tid}: unknown actor_id")
        priority = raw.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise MotionOrchestratorError(f"{tid}: priority must be an integer")
        blend = raw.get("blend_mode", "additive" if kind in {"emotion", "lipsync", "camera"} else "override")
        if blend not in BLEND_MODES:
            raise MotionOrchestratorError(f"{tid}: invalid blend_mode")
        mask = raw.get("mask", ["camera"] if kind == "camera" else ["face"] if kind in {"emotion", "lipsync"} else ["body"])
        if not isinstance(mask, list) or not mask or any(not isinstance(x, str) or not x.strip() for x in mask):
            raise MotionOrchestratorError(f"{tid}: mask must be a non-empty list of channel names")
        if len(set(mask)) != len(mask):
            raise MotionOrchestratorError(f"{tid}: mask entries must be unique")
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            raise MotionOrchestratorError(f"{tid}: payload must be an object")
        clip_id = raw.get("clip_id")
        if kind == "animation" and (not isinstance(clip_id, str) or not clip_id.strip()):
            raise MotionOrchestratorError(f"{tid}: animation tracks require clip_id")
        if clip_id is not None and (not isinstance(clip_id, str) or not clip_id.strip()):
            raise MotionOrchestratorError(f"{tid}: clip_id must be a non-empty string")
        tracks.append({"id": tid, "kind": kind, "scene_id": sid, "actor_id": actor,
            "start": float(start), "duration": float(duration), "end": float(start + duration),
            "global_start": scene["start"] + float(start),
            "global_end": scene["start"] + float(start + duration),
            "priority": priority, "blend_mode": blend, "mask": list(mask),
            "clip_id": clip_id, "payload": dict(payload), "authored_index": i})
    # Detect simultaneous override conflicts only when same actor and body channel overlap.
    for i, left in enumerate(tracks):
        if left["actor_id"] is None or left["blend_mode"] != "override":
            continue
        for right in tracks[i + 1:]:
            if right["actor_id"] != left["actor_id"] or right["blend_mode"] != "override":
                continue
            if left["scene_id"] != right["scene_id"]:
                continue
            if max(left["start"], right["start"]) < min(left["end"], right["end"]) and set(left["mask"]) & set(right["mask"]):
                raise MotionOrchestratorError(f"override track conflict: {left['id']} and {right['id']}")
    tracks.sort(key=lambda x: (x["global_start"], -x["priority"], x["authored_index"]))
    return {"schema": "nassaurus.motion-plan.v1", "actors": list(actors),
            "scenes": [{"id": sid, **data} for sid, data in scene_map.items()],
            "duration": max((s["end"] for s in scene_map.values()), default=0.0),
            "tracks": tracks}

def sample_motion_plan(compiled: dict[str, Any], time_seconds: float,
                       actor_id: str | None = None) -> dict[str, Any]:
    """Sample all active tracks at global time; preserve priority and authored ties."""
    if not _number(time_seconds) or time_seconds < 0:
        raise MotionOrchestratorError("time_seconds must be >= 0")
    if actor_id is not None and actor_id not in compiled.get("actors", []):
        raise MotionOrchestratorError(f"unknown actor_id: {actor_id}")
    active = [t for t in compiled.get("tracks", [])
              if t["global_start"] <= time_seconds < t["global_end"]
              and (actor_id is None or t["actor_id"] == actor_id or t["kind"] == "camera")]
    active.sort(key=lambda t: (-t["priority"], t["authored_index"]))
    scene = next((s for s in compiled.get("scenes", [])
                  if s["start"] <= time_seconds < s["end"]), None)
    return {"time_seconds": float(time_seconds), "scene_id": scene["id"] if scene else None,
            "active_tracks": [dict(t) for t in active]}

def to_animation_manifest(compiled: dict[str, Any]) -> dict[str, Any]:
    """Export unified descriptors for a future animation/renderer adapter."""
    return {"schema": compiled["schema"], "duration": compiled["duration"],
            "actors": list(compiled["actors"]), "scenes": [dict(s) for s in compiled["scenes"]],
            "tracks": [{k: v for k, v in t.items() if k != "authored_index"}
                       for t in compiled["tracks"]]}
