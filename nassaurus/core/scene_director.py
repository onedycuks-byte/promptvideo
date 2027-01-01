"""Scene orchestration and story-continuity planning (renderer-neutral)."""
from __future__ import annotations
from typing import Any

EVENT_KINDS = {"dialogue", "emotion", "interaction", "prop", "camera", "transition"}
TRANSITIONS = {"cut", "fade", "dissolve", "wipe", "none"}

class SceneDirectorError(ValueError):
    """Invalid scene/story timeline."""

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def compile_story_timeline(plan: dict[str, Any]) -> dict[str, Any]:
    """Compile scenes, continuity links and authored events into one stable timeline.

    Events use scene-local seconds. This module validates planning metadata only;
    it does not load assets, animate cameras, or render frames.
    """
    if not isinstance(plan, dict):
        raise SceneDirectorError("plan must be an object")
    actors = plan.get("actors")
    raw_scenes = plan.get("scenes")
    props = plan.get("props", [])
    if not isinstance(actors, list) or not actors or any(not isinstance(x, str) or not x.strip() for x in actors):
        raise SceneDirectorError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise SceneDirectorError("actor ids must be unique")
    if not isinstance(props, list) or any(not isinstance(x, str) or not x.strip() for x in props):
        raise SceneDirectorError("props must be a list of prop ids")
    if len(set(props)) != len(props):
        raise SceneDirectorError("prop ids must be unique")
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise SceneDirectorError("scenes must be a non-empty list")

    scenes, scene_ids, all_events = [], set(), []
    previous = None
    cursor = 0.0
    for index, raw in enumerate(raw_scenes):
        label = f"scenes[{index}]"
        if not isinstance(raw, dict):
            raise SceneDirectorError(f"{label} must be an object")
        sid = raw.get("id")
        if not isinstance(sid, str) or not sid.strip() or sid in scene_ids:
            raise SceneDirectorError(f"{label}.id must be non-empty and unique")
        scene_ids.add(sid)
        start, duration = raw.get("start", cursor), raw.get("duration")
        if not _number(start) or start < 0 or not _number(duration) or duration <= 0:
            raise SceneDirectorError(f"{sid}: start must be >= 0 and duration > 0")
        end = float(start + duration)
        if start < cursor:
            raise SceneDirectorError(f"{sid}: scene overlaps or is out of authored sequence")
        scene_actors = raw.get("actors", actors)
        if not isinstance(scene_actors, list) or any(a not in actors for a in scene_actors):
            raise SceneDirectorError(f"{sid}: actors must reference known actor ids")
        if len(set(scene_actors)) != len(scene_actors):
            raise SceneDirectorError(f"{sid}: actor ids must be unique")
        transition_in = raw.get("transition_in", "cut")
        transition_out = raw.get("transition_out", "cut")
        if transition_in not in TRANSITIONS or transition_out not in TRANSITIONS:
            raise SceneDirectorError(f"{sid}: unsupported transition")
        previous_id = raw.get("previous_scene_id")
        expected_previous = previous["id"] if previous else None
        if previous_id != expected_previous:
            raise SceneDirectorError(f"{sid}: previous_scene_id must be {expected_previous!r}")
        continuity = raw.get("continuity", {})
        if not isinstance(continuity, dict):
            raise SceneDirectorError(f"{sid}: continuity must be an object")
        carry_actors = continuity.get("carry_actor_ids", [])
        carry_props = continuity.get("carry_prop_ids", [])
        if not isinstance(carry_actors, list) or any(a not in scene_actors for a in carry_actors):
            raise SceneDirectorError(f"{sid}: carry_actor_ids must be present in this scene")
        if not isinstance(carry_props, list) or any(p not in props for p in carry_props):
            raise SceneDirectorError(f"{sid}: carry_prop_ids must reference known props")
        if len(set(carry_actors)) != len(carry_actors) or len(set(carry_props)) != len(carry_props):
            raise SceneDirectorError(f"{sid}: continuity carry-over ids must be unique")
        events = raw.get("events", [])
        if not isinstance(events, list):
            raise SceneDirectorError(f"{sid}: events must be a list")
        event_ids = set()
        for event_index, event in enumerate(events):
            if not isinstance(event, dict):
                raise SceneDirectorError(f"{sid}.events[{event_index}] must be an object")
            eid, kind, at = event.get("id"), event.get("kind"), event.get("at")
            if not isinstance(eid, str) or not eid.strip() or eid in event_ids:
                raise SceneDirectorError(f"{sid}: event ids must be non-empty and unique per scene")
            event_ids.add(eid)
            if kind not in EVENT_KINDS:
                raise SceneDirectorError(f"{eid}: unsupported event kind")
            if not _number(at) or at < 0 or at > duration:
                raise SceneDirectorError(f"{eid}: at must be within scene duration")
            event_duration = event.get("duration", 0.0)
            if not _number(event_duration) or event_duration < 0 or at + event_duration > duration:
                raise SceneDirectorError(f"{eid}: event duration must fit within scene")
            actor_id = event.get("actor_id")
            if actor_id is not None and actor_id not in scene_actors:
                raise SceneDirectorError(f"{eid}: actor_id is not present in scene")
            ref_id = event.get("ref_id")
            if ref_id is not None and (not isinstance(ref_id, str) or not ref_id.strip()):
                raise SceneDirectorError(f"{eid}: ref_id must be a non-empty string")
            normalized = {"id": eid, "scene_id": sid, "kind": kind,
                "at": float(at), "time": float(start + at),
                "duration": float(event_duration), "actor_id": actor_id,
                "ref_id": ref_id, "payload": dict(event.get("payload", {}))}
            if not isinstance(event.get("payload", {}), dict):
                raise SceneDirectorError(f"{eid}: payload must be an object")
            all_events.append(normalized)
        scene = {"id": sid, "start": float(start), "end": end,
            "duration": float(duration), "actors": list(scene_actors),
            "location": raw.get("location"), "continuity": dict(continuity),
            "previous_scene_id": previous_id, "transition_in": transition_in,
            "transition_out": transition_out, "events": [e for e in all_events if e["scene_id"] == sid]}
        scenes.append(scene)
        previous, cursor = scene, end

    all_events.sort(key=lambda e: (e["time"], next(i for i,s in enumerate(scenes) if s["id"] == e["scene_id"])))
    return {"actors": list(actors), "props": list(props), "scenes": scenes,
        "events": all_events, "duration": max(s["end"] for s in scenes)}

def sample_story_timeline(compiled: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    """Return active scene and authored events at a global timeline time."""
    if not _number(time_seconds) or time_seconds < 0:
        raise SceneDirectorError("time_seconds must be >= 0")
    active = next((s for s in compiled.get("scenes", [])
                   if s["start"] <= time_seconds < s["end"]), None)
    events = [e for e in compiled.get("events", []) if e["time"] <= time_seconds]
    current = [e for e in events if e["time"] <= time_seconds < e["time"] + e["duration"]] 
    return {"time_seconds": float(time_seconds),
        "scene_id": active["id"] if active else None,
        "location": active["location"] if active else None,
        "actors": list(active["actors"]) if active else [],
        "continuity": dict(active["continuity"]) if active else {},
        "active_events": current, "events_so_far": events}

def to_production_manifest(compiled: dict[str, Any]) -> dict[str, Any]:
    """Export a deterministic, renderer-neutral scene manifest."""
    return {"schema": "nassaurus.scene-timeline.v1", "duration": compiled["duration"],
        "actors": list(compiled["actors"]), "props": list(compiled["props"]),
        "scenes": [{k: v for k, v in scene.items() if k != "events"}
                   for scene in compiled["scenes"]],
        "events": [dict(event) for event in compiled["events"]]}
