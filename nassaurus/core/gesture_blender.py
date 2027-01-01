"""Deterministic body-part gesture blending and sampling.

The module emits renderer-neutral animation layer weights. It never loads clips,
retargets skeletons, or changes the existing character runtime.
"""
from __future__ import annotations

import math
from typing import Any

BODY_PARTS = {"root", "body", "head", "face", "left_arm", "right_arm",
              "left_leg", "right_leg", "legs", "hands"}
BLEND_MODES = {"override", "additive"}
EASINGS = {"linear", "smoothstep"}


class GestureBlendError(ValueError):
    """Invalid gesture blend plan."""


def _finite(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _ease(value: float, easing: str) -> float:
    value = max(0.0, min(1.0, value))
    return value if easing == "linear" else value * value * (3.0 - 2.0 * value)


def compile_gesture_blend_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate gesture layers and retain deterministic authored ordering."""
    if not isinstance(plan, dict):
        raise GestureBlendError("plan must be an object")
    actors, raw_layers = plan.get("actors"), plan.get("layers")
    if (not isinstance(actors, list) or not actors
            or any(not isinstance(a, str) or not a.strip() for a in actors)):
        raise GestureBlendError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise GestureBlendError("actor ids must be unique")
    if not isinstance(raw_layers, list):
        raise GestureBlendError("layers must be a list")

    layers, ids = [], set()
    for index, raw in enumerate(raw_layers):
        if not isinstance(raw, dict):
            raise GestureBlendError(f"layers[{index}] must be an object")
        lid, actor, clip = raw.get("id"), raw.get("actor_id"), raw.get("clip_id")
        if not isinstance(lid, str) or not lid.strip() or lid in ids:
            raise GestureBlendError("layer ids must be non-empty and unique")
        ids.add(lid)
        if actor not in actors:
            raise GestureBlendError(f"{lid}: unknown actor_id")
        if not isinstance(clip, str) or not clip.strip():
            raise GestureBlendError(f"{lid}: clip_id must be a non-empty string")
        start, duration = raw.get("start"), raw.get("duration")
        if not _finite(start) or start < 0 or not _finite(duration) or duration <= 0:
            raise GestureBlendError(f"{lid}: invalid start or duration")
        mask = raw.get("mask", ["body"])
        if (not isinstance(mask, list) or not mask
                or any(part not in BODY_PARTS for part in mask)
                or len(set(mask)) != len(mask)):
            raise GestureBlendError(f"{lid}: mask must contain unique supported body parts")
        weight = raw.get("weight", 1.0)
        if not _finite(weight) or not 0 <= weight <= 1:
            raise GestureBlendError(f"{lid}: weight must be between 0 and 1")
        priority = raw.get("priority", 0)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise GestureBlendError(f"{lid}: priority must be an integer")
        mode = raw.get("blend_mode", "override")
        if mode not in BLEND_MODES:
            raise GestureBlendError(f"{lid}: unsupported blend_mode")
        fade_in, fade_out = raw.get("fade_in", 0.0), raw.get("fade_out", 0.0)
        if (not _finite(fade_in) or not _finite(fade_out)
                or fade_in < 0 or fade_out < 0 or fade_in + fade_out > duration):
            raise GestureBlendError(f"{lid}: fades must be non-negative and fit duration")
        easing = raw.get("easing", "smoothstep")
        if easing not in EASINGS:
            raise GestureBlendError(f"{lid}: unsupported easing")
        params = raw.get("params", {})
        if not isinstance(params, dict):
            raise GestureBlendError(f"{lid}: params must be an object")
        layers.append({
            "id": lid, "actor_id": actor, "clip_id": clip,
            "start": float(start), "duration": float(duration),
            "end": float(start + duration), "mask": list(mask),
            "weight": float(weight), "priority": priority,
            "blend_mode": mode, "fade_in": float(fade_in),
            "fade_out": float(fade_out), "easing": easing,
            "params": dict(params), "authored_index": index,
        })
    layers.sort(key=lambda item: (item["start"], -item["priority"], item["authored_index"]))
    return {
        "schema": "nassaurus.gesture-blend.v1",
        "actors": list(actors),
        "duration": max((layer["end"] for layer in layers), default=0.0),
        "layers": layers,
    }


def sample_gesture_blend_plan(
    compiled: dict[str, Any], time_seconds: float, actor_id: str | None = None
) -> dict[str, Any]:
    """Sample active layers and resolve override winners independently per body part."""
    if not _finite(time_seconds) or time_seconds < 0:
        raise GestureBlendError("time_seconds must be finite and >= 0")
    if actor_id is not None and actor_id not in compiled.get("actors", []):
        raise GestureBlendError(f"unknown actor_id: {actor_id}")
    active = [
        layer for layer in compiled.get("layers", [])
        if layer["start"] <= time_seconds < layer["end"]
        and (actor_id is None or layer["actor_id"] == actor_id)
    ]
    active.sort(key=lambda layer: (
        layer["actor_id"], -layer["priority"], -layer["start"], layer["authored_index"]
    ))
    winners: dict[tuple[str, str], str] = {}
    for layer in active:
        if layer["blend_mode"] == "additive":
            continue
        for part in layer["mask"]:
            winners.setdefault((layer["actor_id"], part), layer["id"])

    sampled = []
    for layer in active:
        elapsed = time_seconds - layer["start"]
        remaining = layer["end"] - time_seconds
        envelope = 1.0
        if layer["fade_in"] > 0 and elapsed < layer["fade_in"]:
            envelope = min(envelope, _ease(elapsed / layer["fade_in"], layer["easing"]))
        if layer["fade_out"] > 0 and remaining < layer["fade_out"]:
            envelope = min(envelope, _ease(remaining / layer["fade_out"], layer["easing"]))
        effective_parts = [
            part for part in layer["mask"]
            if layer["blend_mode"] == "additive"
            or winners.get((layer["actor_id"], part)) == layer["id"]
        ]
        sampled.append({
            **layer,
            "effective_parts": effective_parts,
            "effective": bool(effective_parts),
            "sampled_weight": layer["weight"] * envelope if effective_parts else 0.0,
            "envelope": envelope,
        })
    return {
        "time_seconds": float(time_seconds),
        "actor_id": actor_id,
        "layers": sampled,
        "part_winners": [
            {"actor_id": actor, "body_part": part, "layer_id": lid}
            for (actor, part), lid in sorted(winners.items())
        ],
    }


def to_gesture_animation_manifest(compiled: dict[str, Any]) -> dict[str, Any]:
    """Export renderer-neutral gesture layers for a compatible animation adapter."""
    return {
        "schema": compiled.get("schema", "nassaurus.gesture-blend.v1"),
        "actors": list(compiled.get("actors", [])),
        "duration": compiled.get("duration", 0.0),
        "layers": [
            {key: layer[key] for key in (
                "id", "actor_id", "clip_id", "start", "end", "mask",
                "weight", "priority", "blend_mode", "fade_in", "fade_out",
                "easing", "params"
            )}
            for layer in compiled.get("layers", [])
        ],
    }
