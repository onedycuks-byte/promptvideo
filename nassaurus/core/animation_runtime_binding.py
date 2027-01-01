"""Compile renderer-neutral animation state into deterministic Three.js binding commands.

This module emits a data contract only. It does not import Three.js, load GLTF,
mutate scene objects, or execute animation clips.
"""
from __future__ import annotations
import math
from typing import Any

class AnimationRuntimeBindingError(ValueError):
    """Raised when runtime binding inputs are inconsistent."""

def compile_runtime_bindings(compatibility_report: Any, state_snapshot: Any, *,
        bone_mapping: dict[str, int] | None = None,
        morph_mapping: dict[str, int] | None = None,
        layers: list[dict[str, Any]] | None = None,
        strict: bool = True) -> dict[str, Any]:
    """Resolve active state/layers to glTF animation indices and target maps."""
    if not isinstance(compatibility_report, dict) or not compatibility_report.get("valid"):
        raise AnimationRuntimeBindingError("compatibility_report must be a valid Stage 6K report")
    if not isinstance(state_snapshot, dict) or not isinstance(state_snapshot.get("layers"), list):
        raise AnimationRuntimeBindingError("state_snapshot must contain a layers list")
    clips = compatibility_report.get("clips")
    if not isinstance(clips, list):
        raise AnimationRuntimeBindingError("compatibility_report.clips must be a list")
    by_id = {}
    for clip in clips:
        if not isinstance(clip, dict) or not clip.get("valid"):
            continue
        cid, ai = clip.get("animation_clip_id"), clip.get("animation_index")
        if not isinstance(cid, str) or isinstance(ai, bool) or not isinstance(ai, int) or ai < 0:
            raise AnimationRuntimeBindingError("compatibility report contains an invalid clip binding")
        if cid in by_id:
            raise AnimationRuntimeBindingError(f"duplicate compatible animation clip ID: {cid}")
        by_id[cid] = clip
    for label, mapping in (("bone_mapping", bone_mapping), ("morph_mapping", morph_mapping)):
        if mapping is not None and (not isinstance(mapping, dict) or any(
            not isinstance(k, str) or not k.strip() or isinstance(v, bool)
            or not isinstance(v, int) or v < 0 for k, v in mapping.items())):
            raise AnimationRuntimeBindingError(f"{label} must map non-empty IDs to non-negative integer indices")
    state_layers = state_snapshot["layers"]
    if not state_layers:
        raise AnimationRuntimeBindingError("state_snapshot.layers must not be empty")
    commands, errors = [], []
    for position, layer in enumerate(state_layers):
        if not isinstance(layer, dict):
            errors.append(f"state layer {position} must be an object")
            continue
        cid = layer.get("clip_id")
        clip = by_id.get(cid) if isinstance(cid, str) else None
        if clip is None:
            message = f"state layer {position}: clip {cid!r} has no compatible glTF animation"
            if strict: errors.append(message)
            continue
        weight, elapsed = layer.get("weight", 1.0), layer.get("time_seconds", 0.0)
        if (isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or not 0 <= weight <= 1
            or isinstance(elapsed, bool) or not isinstance(elapsed, (int, float))
            or not math.isfinite(elapsed) or elapsed < 0):
            errors.append(f"state layer {position}: weight/time_seconds is invalid")
            continue
        commands.append({"state": layer.get("state"), "role": layer.get("role", "current"),
            "clip_id": cid, "animation_index": clip["animation_index"],
            "time_seconds": float(elapsed), "weight": float(weight),
            "duration_seconds": clip.get("duration_seconds"), "tracks": clip.get("tracks", [])})
    if errors:
        raise AnimationRuntimeBindingError("; ".join(errors))
    resolved_layers = []
    if layers is not None:
        if not isinstance(layers, list):
            raise AnimationRuntimeBindingError("layers must be a list")
        seen = set()
        for index, layer in enumerate(layers):
            if not isinstance(layer, dict):
                raise AnimationRuntimeBindingError(f"layers[{index}] must be an object")
            lid, cid = layer.get("id"), layer.get("clip_id")
            if not isinstance(lid, str) or not lid.strip() or lid in seen:
                raise AnimationRuntimeBindingError(f"layers[{index}].id must be non-empty and unique")
            seen.add(lid)
            if cid not in by_id:
                if strict:
                    raise AnimationRuntimeBindingError(f"layers[{index}]: clip {cid!r} has no compatible glTF animation")
                continue
            weight = layer.get("weight", 1.0)
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or not 0 <= weight <= 1:
                raise AnimationRuntimeBindingError(f"layers[{index}].weight must be between 0 and 1")
            mode = layer.get("mode", "override")
            if mode not in {"override", "additive"}:
                raise AnimationRuntimeBindingError(f"layers[{index}].mode must be override or additive")
            priority = layer.get("priority", 0)
            if isinstance(priority, bool) or not isinstance(priority, int):
                raise AnimationRuntimeBindingError(f"layers[{index}].priority must be an integer")
            mask = layer.get("mask", [])
            if not isinstance(mask, list) or any(not isinstance(item, str) or not item.strip() for item in mask):
                raise AnimationRuntimeBindingError(f"layers[{index}].mask must contain non-empty strings")
            resolved_layers.append({"id": lid, "clip_id": cid,
                "animation_index": by_id[cid]["animation_index"], "weight": float(weight),
                "mode": mode, "priority": priority,
                "mask": list(mask)})
    transition_progress = state_snapshot.get("transition_progress", 1.0)
    if (isinstance(transition_progress, bool) or not isinstance(transition_progress, (int, float))
            or not math.isfinite(transition_progress) or not 0 <= transition_progress <= 1):
        raise AnimationRuntimeBindingError("state_snapshot.transition_progress must be between 0 and 1")
    return {"valid": True, "adapter": "threejs-gltf-animation-contract",
        "commands": commands, "layers": resolved_layers,
        "bone_mapping": dict(sorted((bone_mapping or {}).items())),
        "morph_mapping": dict(sorted((morph_mapping or {}).items())),
        "state": state_snapshot.get("current_state"),
        "transition_progress": float(transition_progress),
        "metadata_only": True, "requires_threejs_runtime": True}
