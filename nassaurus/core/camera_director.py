"""Renderer-neutral cinematic camera planning and shot continuity."""
from __future__ import annotations
from typing import Any

SHOT_TYPES = {"establishing", "wide", "full", "medium", "close_up", "extreme_close_up", "over_shoulder", "point_of_view", "insert"}
FRAMINGS = {"center", "rule_of_thirds_left", "rule_of_thirds_right", "profile", "two_shot", "group", "headroom"}
ANGLES = {"eye_level", "low", "high", "birds_eye", "worms_eye", "dutch"}
MOVEMENTS = {"static", "pan", "tilt", "dolly", "truck", "orbit", "crane", "zoom", "handheld"}
EASINGS = {"linear", "ease_in", "ease_out", "ease_in_out", "step"}

class CameraDirectorError(ValueError):
    """Invalid cinematic camera plan."""

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def _ease(name: str, t: float) -> float:
    t = min(1.0, max(0.0, t))
    if name == "ease_in": return t * t
    if name == "ease_out": return 1 - (1 - t) ** 2
    if name == "ease_in_out": return 2*t*t if t < .5 else 1 - ((-2*t+2)**2)/2
    if name == "step": return 0.0 if t < 1 else 1.0
    return t

def compile_camera_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate and compile camera shots against scene/actor/prop registries."""
    if not isinstance(plan, dict):
        raise CameraDirectorError("plan must be an object")
    scenes, actors, props, shots = (plan.get("scenes"), plan.get("actors"),
                                    plan.get("props", []), plan.get("shots"))
    if not isinstance(scenes, list) or not scenes:
        raise CameraDirectorError("scenes must be a non-empty list")
    if not isinstance(actors, list) or not actors or any(not isinstance(x, str) or not x.strip() for x in actors):
        raise CameraDirectorError("actors must be a non-empty list")
    if len(set(actors)) != len(actors):
        raise CameraDirectorError("actor ids must be unique")
    if not isinstance(props, list) or any(not isinstance(x, str) or not x.strip() for x in props):
        raise CameraDirectorError("props must be a list")
    scene_map = {}
    for scene in scenes:
        if not isinstance(scene, dict) or not isinstance(scene.get("id"), str):
            raise CameraDirectorError("each scene must have an id")
        sid, duration = scene["id"], scene.get("duration")
        if sid in scene_map or not _number(duration) or duration <= 0:
            raise CameraDirectorError("scene ids must be unique and durations positive")
        scene_map[sid] = float(duration)
    if not isinstance(shots, list) or not shots:
        raise CameraDirectorError("shots must be a non-empty list")
    normalized, ids = [], set()
    for index, shot in enumerate(shots):
        label = f"shots[{index}]"
        if not isinstance(shot, dict):
            raise CameraDirectorError(f"{label} must be an object")
        sid, shot_id = shot.get("scene_id"), shot.get("id")
        if sid not in scene_map:
            raise CameraDirectorError(f"{label}.scene_id references an unknown scene")
        if not isinstance(shot_id, str) or not shot_id.strip() or shot_id in ids:
            raise CameraDirectorError(f"{label}.id must be non-empty and unique")
        ids.add(shot_id)
        start, duration = shot.get("start"), shot.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0 or start + duration > scene_map[sid]:
            raise CameraDirectorError(f"{shot_id}: shot timing must fit within its scene")
        shot_type, framing = shot.get("shot_type", "medium"), shot.get("framing", "center")
        angle, movement = shot.get("angle", "eye_level"), shot.get("movement", "static")
        if shot_type not in SHOT_TYPES or framing not in FRAMINGS or angle not in ANGLES or movement not in MOVEMENTS:
            raise CameraDirectorError(f"{shot_id}: unsupported shot type, framing, angle, or movement")
        subject = shot.get("subject_actor_id")
        if subject is not None and subject not in actors:
            raise CameraDirectorError(f"{shot_id}: unknown subject actor")
        target = shot.get("target_id")
        if target is not None and target not in actors and target not in props:
            raise CameraDirectorError(f"{shot_id}: target_id must reference a known actor or prop")
        focal = shot.get("focal_length_mm")
        if focal is not None and (not _number(focal) or focal <= 0 or focal > 500):
            raise CameraDirectorError(f"{shot_id}: focal_length_mm must be between 0 and 500")
        ease = shot.get("easing", "ease_in_out")
        if ease not in EASINGS:
            raise CameraDirectorError(f"{shot_id}: unsupported easing")
        params = shot.get("movement_params", {})
        if not isinstance(params, dict):
            raise CameraDirectorError(f"{shot_id}: movement_params must be an object")
        normalized.append({"id": shot_id, "scene_id": sid, "start": float(start),
            "duration": float(duration), "end": float(start + duration),
            "shot_type": shot_type, "framing": framing, "angle": angle,
            "movement": movement, "subject_actor_id": subject, "target_id": target,
            "focal_length_mm": float(focal) if focal is not None else None,
            "easing": ease, "movement_params": dict(params),
            "priority": shot.get("priority", 0)})
    # A scene can contain one camera at a time. Authored order breaks equal-time ties.
    scene_order = {s["id"]: i for i, s in enumerate(scenes)}
    normalized.sort(key=lambda s: (scene_order[s["scene_id"]], s["start"]))
    previous_by_scene = {}
    for shot in normalized:
        previous = previous_by_scene.get(shot["scene_id"])
        if previous and shot["start"] < previous["end"]:
            raise CameraDirectorError(f"overlapping camera shots: {previous['id']} and {shot['id']}")
        previous_by_scene[shot["scene_id"]] = shot
    return {"scenes": list(scene_map), "actors": list(actors), "props": list(props),
            "duration": max(scene_map.values()), "shots": normalized}

def sample_camera_plan(compiled: dict[str, Any], scene_id: str, time_seconds: float) -> dict[str, Any] | None:
    """Return the active camera shot at scene-local time, or None in an uncovered interval."""
    if scene_id not in compiled.get("scenes", []):
        raise CameraDirectorError(f"unknown scene_id: {scene_id}")
    if not _number(time_seconds) or time_seconds < 0:
        raise CameraDirectorError("time_seconds must be >= 0")
    shot = next((s for s in compiled["shots"]
                 if s["scene_id"] == scene_id and s["start"] <= time_seconds < s["end"]), None)
    if shot is None:
        return None
    progress = (time_seconds - shot["start"]) / shot["duration"]
    return {**shot, "progress": progress, "eased_progress": _ease(shot["easing"], progress)}

def to_camera_cues(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    """Export camera descriptors without invoking a renderer."""
    return [{"id": s["id"], "scene_id": s["scene_id"], "start": s["start"],
             "end": s["end"], "shot_type": s["shot_type"], "framing": s["framing"],
             "angle": s["angle"], "movement": s["movement"],
             "subject_actor_id": s["subject_actor_id"], "target_id": s["target_id"],
             "focal_length_mm": s["focal_length_mm"], "easing": s["easing"],
             "movement_params": dict(s["movement_params"])} for s in compiled["shots"]]
