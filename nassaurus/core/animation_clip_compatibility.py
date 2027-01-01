"""Validate glTF animation clips and track compatibility with Nassaurus bindings.

Metadata-only validation: accessor payloads are not decoded and clips are not played.
"""
from __future__ import annotations
from typing import Any
from .clip_registry import compile_clip_registry
from .gltf_inspector import inspect_gltf_document

class AnimationClipCompatibilityError(ValueError):
    """Invalid compatibility validation inputs."""

def validate_animation_clip_compatibility(gltf_document: Any, clip_registry: Any, *,
        bone_mapping: dict[str, int] | None = None,
        morph_mapping: dict[str, int] | None = None,
        strict_unmapped_tracks: bool = True) -> dict[str, Any]:
    """Match registry clip IDs to glTF animations and validate channel metadata."""
    inspection = inspect_gltf_document(gltf_document)
    if not inspection["valid"]:
        raise AnimationClipCompatibilityError("invalid glTF document: " + "; ".join(inspection["errors"]))
    try:
        registry = compile_clip_registry(clip_registry)
    except (TypeError, ValueError, KeyError) as exc:
        raise AnimationClipCompatibilityError(f"invalid clip registry: {exc}") from exc
    for label, mapping in (("bone_mapping", bone_mapping), ("morph_mapping", morph_mapping)):
        if mapping is not None and (not isinstance(mapping, dict) or any(
            not isinstance(k, str) or not k.strip() or isinstance(v, bool)
            or not isinstance(v, int) or v < 0 for k, v in mapping.items()
        )):
            raise AnimationClipCompatibilityError(f"{label} must map non-empty IDs to non-negative integer indices")

    nodes, meshes = gltf_document.get("nodes", []), gltf_document.get("meshes", [])
    accessors, animations = gltf_document.get("accessors", []), gltf_document.get("animations", [])
    results, errors, warnings = [], [], []
    for entry in registry["clips"]:
        clip_id = entry["animation_clip_id"]
        if clip_id is None:
            warnings.append(f'{entry["id"]}: animation_clip_id is not declared; skipped glTF binding')
            continue
        matches = [i for i, a in enumerate(animations) if isinstance(a, dict) and a.get("name") == clip_id]
        if len(matches) != 1:
            errors.append(f'{entry["id"]}: animation {clip_id!r} resolves to {len(matches)} glTF animations')
            continue
        ai = matches[0]
        animation = animations[ai]
        samplers, channels = animation.get("samplers", []), animation.get("channels", [])
        clip_errors, clip_warnings, times, tracks = [], [], [], []
        for ci, channel in enumerate(channels):
            si = channel.get("sampler")
            if isinstance(si, bool) or not isinstance(si, int) or not 0 <= si < len(samplers):
                clip_errors.append(f"channel {ci}: sampler index is invalid")
                continue
            sampler, target = samplers[si], channel.get("target", {})
            path, ni = target.get("path"), target.get("node")
            if isinstance(ni, bool) or not isinstance(ni, int) or not 0 <= ni < len(nodes):
                clip_errors.append(f"channel {ci}: target node is invalid")
                continue
            if path in {"translation", "rotation", "scale"} and bone_mapping is not None:
                if ni not in set(bone_mapping.values()):
                    msg = f"channel {ci}: node {ni} is not present in bone mapping"
                    (clip_errors if strict_unmapped_tracks else clip_warnings).append(msg)
            if path == "weights":
                mesh_index = nodes[ni].get("mesh")
                if mesh_index is None:
                    clip_errors.append(f"channel {ci}: weights target node has no mesh")
                    continue
                counts = {len(p.get("targets", [])) for p in meshes[mesh_index].get("primitives", [])}
                if len(counts) != 1 or not next(iter(counts), 0):
                    clip_errors.append(f"channel {ci}: weights target mesh has no consistent morph targets")
                elif morph_mapping is not None and any(v >= next(iter(counts)) for v in morph_mapping.values()):
                    clip_errors.append(f"channel {ci}: morph mapping exceeds target mesh count")
            ii, oi = sampler.get("input"), sampler.get("output")
            ia, oa = accessors[ii], accessors[oi]
            if ia.get("type") != "SCALAR":
                clip_errors.append(f"channel {ci}: sampler input accessor must be SCALAR")
            expected = {"translation": "VEC3", "scale": "VEC3", "rotation": "VEC4"}.get(path)
            if expected and oa.get("type") != expected:
                clip_errors.append(f"channel {ci}: {path} output accessor must be {expected}")
            if path == "weights" and oa.get("type") != "SCALAR":
                clip_errors.append(f"channel {ci}: weights output accessor must be SCALAR")
            minimum, maximum = ia.get("min"), ia.get("max")
            if (isinstance(minimum, list) and len(minimum) == 1 and isinstance(maximum, list)
                and len(maximum) == 1 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                               for v in (minimum[0], maximum[0]))):
                start, end = float(minimum[0]), float(maximum[0])
                if start < 0 or end < start:
                    clip_errors.append(f"channel {ci}: input time range is invalid")
                else:
                    times.append((start, end))
            else:
                clip_warnings.append(f"channel {ci}: input accessor has no usable min/max time metadata")
            interpolation = sampler.get("interpolation", "LINEAR")
            if interpolation not in {"LINEAR", "STEP", "CUBICSPLINE"}:
                clip_errors.append(f"channel {ci}: unsupported interpolation {interpolation!r}")
            tracks.append({"channel_index": ci, "node": ni, "path": path,
                           "sampler": si, "interpolation": interpolation})
        duration = max((end for _, end in times), default=None)
        if duration is None:
            clip_warnings.append("clip duration cannot be determined from accessor min/max metadata")
        declared = entry.get("duration_seconds")
        if duration is not None and declared is not None and abs(duration - float(declared)) > 0.05:
            clip_warnings.append(f"registry duration {declared:g}s differs from glTF maximum key time {duration:g}s")
        results.append({"registry_clip_id": entry["id"], "animation_clip_id": clip_id,
            "animation_index": ai, "duration_seconds": duration, "channel_count": len(channels),
            "tracks": tracks, "valid": not clip_errors, "errors": clip_errors, "warnings": clip_warnings})
        errors.extend(f'{entry["id"]}: {message}' for message in clip_errors)
        warnings.extend(f'{entry["id"]}: {message}' for message in clip_warnings)
    return {"valid": not errors, "errors": errors, "warnings": warnings, "clips": results,
            "matched_clip_count": len(results), "metadata_only": True}
