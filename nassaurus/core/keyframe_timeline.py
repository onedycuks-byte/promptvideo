"""Renderer-neutral keyframe timeline with deterministic sampling."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

EASINGS = {"linear", "ease_in", "ease_out", "ease_in_out", "step"}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _ease(name: str, t: float) -> float:
    t = min(1.0, max(0.0, t))
    if name == "ease_in":
        return t * t
    if name == "ease_out":
        return 1 - (1 - t) * (1 - t)
    if name == "ease_in_out":
        return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2
    if name == "step":
        return 0.0 if t < 1.0 else 1.0
    return t


@dataclass(frozen=True)
class Keyframe:
    time: float
    value: float | tuple[float, ...]
    easing: str = "linear"


@dataclass(frozen=True)
class Track:
    id: str
    target_type: str
    target: str
    property: str
    keyframes: tuple[Keyframe, ...]


def validate_timeline(timeline: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(timeline, dict):
        return ["timeline must be an object"]
    duration = timeline.get("duration_seconds")
    if not _number(duration) or duration <= 0:
        errors.append("duration_seconds must be positive")
    tracks = timeline.get("tracks")
    if not isinstance(tracks, list) or not tracks:
        errors.append("tracks must be a non-empty list")
        return errors
    seen: set[str] = set()
    for ti, track in enumerate(tracks):
        label = f"tracks[{ti}]"
        if not isinstance(track, dict):
            errors.append(f"{label} must be an object")
            continue
        tid = track.get("id")
        if not isinstance(tid, str) or not tid.strip():
            errors.append(f"{label}.id must be non-empty")
        elif tid in seen:
            errors.append(f"duplicate track id: {tid}")
        else:
            seen.add(tid)
        if track.get("target_type") not in {"bone", "morph", "root", "camera", "prop"}:
            errors.append(f"{label}.target_type is invalid")
        for field in ("target", "property"):
            if not isinstance(track.get(field), str) or not track[field].strip():
                errors.append(f"{label}.{field} must be non-empty")
        frames = track.get("keyframes")
        if not isinstance(frames, list) or not frames:
            errors.append(f"{label}.keyframes must be non-empty")
            continue
        previous = -1.0
        for ki, frame in enumerate(frames):
            flabel = f"{label}.keyframes[{ki}]"
            if not isinstance(frame, dict) or not _number(frame.get("time")):
                errors.append(f"{flabel}.time must be numeric")
                continue
            t = float(frame["time"])
            if t < 0 or t <= previous:
                errors.append(f"{flabel}.time must be non-negative and strictly increasing")
            if _number(duration) and t > duration:
                errors.append(f"{flabel}.time exceeds timeline duration")
            previous = t
            value = frame.get("value")
            if not (_number(value) or (
                isinstance(value, list) and len(value) in (2, 3, 4)
                and all(_number(v) for v in value)
            )):
                errors.append(f"{flabel}.value must be numeric or a 2/3/4 component vector")
            if frame.get("easing", "linear") not in EASINGS:
                errors.append(f"{flabel}.easing is invalid")
    return errors


def _interpolate(a: Any, b: Any, t: float) -> Any:
    if _number(a) and _number(b):
        return float(a) + (float(b) - float(a)) * t
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        return tuple(float(x) + (float(y) - float(x)) * t for x, y in zip(a, b))
    raise ValueError("adjacent keyframe values must have matching shapes")


def sample_track(track: dict[str, Any], time_seconds: float) -> Any:
    frames = track["keyframes"]
    if time_seconds <= frames[0]["time"]:
        return frames[0]["value"]
    if time_seconds >= frames[-1]["time"]:
        return frames[-1]["value"]
    for left, right in zip(frames, frames[1:]):
        if left["time"] <= time_seconds <= right["time"]:
            span = right["time"] - left["time"]
            alpha = _ease(left.get("easing", "linear"), (time_seconds - left["time"]) / span)
            return _interpolate(left["value"], right["value"], alpha)
    return frames[-1]["value"]


def sample_timeline(timeline: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("invalid timeline: " + "; ".join(errors))
    if not _number(time_seconds):
        raise ValueError("time_seconds must be numeric")
    t = min(float(timeline["duration_seconds"]), max(0.0, float(time_seconds)))
    return {
        "time_seconds": t,
        "values": {
            track["id"]: {
                "target_type": track["target_type"],
                "target": track["target"],
                "property": track["property"],
                "value": sample_track(track, t),
            }
            for track in timeline["tracks"]
        },
    }
