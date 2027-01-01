"""Timed multi-character placement and facing plans (renderer-neutral)."""
from __future__ import annotations
import math
from typing import Any

class CharacterPlacementError(ValueError):
    """Invalid character placement plan."""

def _finite_vector(value: Any, label: str) -> list[float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise CharacterPlacementError(f"{label} must contain exactly three numbers")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise CharacterPlacementError(f"{label} values must be finite numbers")
    return [float(v) for v in value]

def compile_character_placement_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate actor transform keyframes and actor-to-actor facing targets.

    Keyframe times are scene-local seconds. Positions and Euler rotations are
    authored in the host application's coordinate convention; no units or
    coordinate-system assumptions are imposed here.
    """
    if not isinstance(plan, dict):
        raise CharacterPlacementError("plan must be an object")
    actors, scenes, tracks = plan.get("actors"), plan.get("scenes"), plan.get("tracks")
    if not isinstance(actors, list) or not actors or any(not isinstance(a, str) or not a.strip() for a in actors):
        raise CharacterPlacementError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise CharacterPlacementError("actor ids must be unique")
    if not isinstance(scenes, list) or not scenes:
        raise CharacterPlacementError("scenes must be a non-empty list")
    scene_map = {}
    cursor = 0.0
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise CharacterPlacementError(f"scenes[{i}] must be an object")
        sid, start, duration = scene.get("id"), scene.get("start", cursor), scene.get("duration")
        if not isinstance(sid, str) or not sid.strip() or sid in scene_map:
            raise CharacterPlacementError("scene ids must be non-empty and unique")
        if isinstance(start, bool) or not isinstance(start, (int, float)) or not math.isfinite(start) or start < 0:
            raise CharacterPlacementError(f"{sid}: start must be finite and >= 0")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
            raise CharacterPlacementError(f"{sid}: duration must be finite and > 0")
        if start < cursor:
            raise CharacterPlacementError(f"{sid}: scenes cannot overlap or be out of order")
        scene_map[sid] = {"id": sid, "start": float(start), "duration": float(duration), "end": float(start + duration)}
        cursor = float(start + duration)
    if not isinstance(tracks, list):
        raise CharacterPlacementError("tracks must be a list")
    ids, normalized = set(), []
    for i, track in enumerate(tracks):
        if not isinstance(track, dict):
            raise CharacterPlacementError(f"tracks[{i}] must be an object")
        tid, sid, actor = track.get("id"), track.get("scene_id"), track.get("actor_id")
        if not isinstance(tid, str) or not tid.strip() or tid in ids:
            raise CharacterPlacementError("track ids must be non-empty and unique")
        ids.add(tid)
        if sid not in scene_map or actor not in actors:
            raise CharacterPlacementError(f"{tid}: scene_id and actor_id must reference known entries")
        frames = track.get("keyframes")
        if not isinstance(frames, list) or not frames:
            raise CharacterPlacementError(f"{tid}: keyframes must be a non-empty list")
        scene = scene_map[sid]
        last = -1.0
        out_frames = []
        for j, frame in enumerate(frames):
            if not isinstance(frame, dict):
                raise CharacterPlacementError(f"{tid}.keyframes[{j}] must be an object")
            at = frame.get("at")
            if isinstance(at, bool) or not isinstance(at, (int, float)) or not math.isfinite(at) or at < 0 or at > scene["duration"]:
                raise CharacterPlacementError(f"{tid}: keyframe time must fit within scene")
            if at <= last:
                raise CharacterPlacementError(f"{tid}: keyframe times must be strictly increasing")
            last = float(at)
            item = {"at": float(at)}
            if "position" in frame:
                item["position"] = _finite_vector(frame["position"], f"{tid}.position")
            if "rotation" in frame:
                item["rotation"] = _finite_vector(frame["rotation"], f"{tid}.rotation")
            target = frame.get("look_at_actor_id")
            if target is not None and (target not in actors or target == actor):
                raise CharacterPlacementError(f"{tid}: look_at_actor_id must reference another known actor")
            if not item.keys() - {"at"} and target is None:
                raise CharacterPlacementError(f"{tid}: keyframe must define position, rotation or facing target")
            if target is not None:
                item["look_at_actor_id"] = target
            out_frames.append(item)
        normalized.append({"id": tid, "scene_id": sid, "actor_id": actor,
            "global_start": scene["start"], "duration": scene["duration"], "keyframes": out_frames})
    normalized.sort(key=lambda x: (x["global_start"], x["actor_id"], x["id"]))
    return {"actors": list(actors), "scenes": list(scene_map.values()), "tracks": normalized,
        "duration": max(s["end"] for s in scene_map.values())}

def _lerp(a: list[float], b: list[float], t: float) -> list[float]:
    return [x + (y - x) * t for x, y in zip(a, b)]

def _angle_lerp(a: list[float], b: list[float], t: float) -> list[float]:
    out = []
    for x, y in zip(a, b):
        delta = (y - x + math.pi) % (2 * math.pi) - math.pi
        out.append(x + delta * t)
    return out

def sample_character_placements(compiled: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    """Sample latest actor transforms, interpolating position and shortest Euler arcs."""
    if isinstance(time_seconds, bool) or not isinstance(time_seconds, (int, float)) or not math.isfinite(time_seconds) or time_seconds < 0:
        raise CharacterPlacementError("time_seconds must be finite and >= 0")
    result = {}
    for track in compiled.get("tracks", []):
        local = float(time_seconds) - track["global_start"]
        if local < 0 or local > track["duration"]:
            continue
        frames = track["keyframes"]
        before = [f for f in frames if f["at"] <= local]
        if not before:
            continue
        left = before[-1]
        right = next((f for f in frames if f["at"] > local), None)
        t = 0.0 if right is None else (local - left["at"]) / (right["at"] - left["at"])
        sample = {"actor_id": track["actor_id"], "track_id": track["id"], "scene_id": track["scene_id"]}
        for field, interp in (("position", _lerp), ("rotation", _angle_lerp)):
            if field in left:
                value = list(left[field])
                if right is not None and field in right:
                    value = interp(left[field], right[field], t)
                sample[field] = value
        if "look_at_actor_id" in left:
            sample["look_at_actor_id"] = left["look_at_actor_id"]
        result[track["actor_id"]] = sample
    return {"time_seconds": float(time_seconds), "placements": [result[k] for k in sorted(result)]}

def to_character_placement_manifest(compiled: dict[str, Any]) -> dict[str, Any]:
    """Export a deterministic renderer-neutral placement manifest."""
    return {"schema": "nassaurus.character-placement.v1", "duration": compiled["duration"],
        "actors": list(compiled["actors"]), "scenes": [dict(s) for s in compiled["scenes"]],
        "tracks": [{"id": t["id"], "scene_id": t["scene_id"], "actor_id": t["actor_id"],
            "keyframes": [dict(f) for f in t["keyframes"]]} for t in compiled["tracks"]]}
