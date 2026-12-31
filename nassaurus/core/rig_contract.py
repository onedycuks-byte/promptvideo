"""Renderer-neutral character rig and asset manifest validation.

This contract describes assets before they are loaded by a renderer. It does
not claim that a GLB/GLTF file is renderable or that its animations are valid.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

SUPPORTED_FORMATS = {"glb", "gltf", "procedural"}
SUPPORTED_AXES = {"X", "Y", "Z", "-X", "-Y", "-Z"}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_rig_manifest(manifest: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]

    if manifest.get("schema_version") != 1:
        errors.append("schema_version must be 1")

    character_id = manifest.get("character_id")
    if not isinstance(character_id, str) or not character_id.strip():
        errors.append("character_id must be a non-empty string")

    asset = manifest.get("asset")
    if not isinstance(asset, dict):
        errors.append("asset must be an object")
        asset = {}
    fmt = asset.get("format")
    if fmt not in SUPPORTED_FORMATS:
        errors.append("asset.format must be glb, gltf, or procedural")
    uri = asset.get("uri")
    if fmt == "procedural":
        if uri not in (None, ""):
            errors.append("procedural assets must not define asset.uri")
    elif not isinstance(uri, str) or not uri.strip():
        errors.append("asset.uri is required for glb/gltf assets")
    elif chr(92) in uri or uri.startswith("/") or ".." in PurePosixPath(uri).parts:
        errors.append("asset.uri must be a safe repository-relative path")

    axes = manifest.get("coordinate_system", {})
    if not isinstance(axes, dict):
        errors.append("coordinate_system must be an object")
        axes = {}
    if axes.get("up_axis") not in SUPPORTED_AXES:
        errors.append("coordinate_system.up_axis is invalid")
    if axes.get("forward_axis") not in SUPPORTED_AXES:
        errors.append("coordinate_system.forward_axis is invalid")
    if axes.get("up_axis") == axes.get("forward_axis"):
        errors.append("up_axis and forward_axis must be different")

    scale = manifest.get("unit_scale_meters", 1.0)
    if not _is_number(scale) or scale <= 0:
        errors.append("unit_scale_meters must be a positive number")

    rig = manifest.get("rig")
    if not isinstance(rig, dict):
        errors.append("rig must be an object")
        rig = {}
    bones = rig.get("bones", [])
    if not isinstance(bones, list):
        errors.append("rig.bones must be a list")
        bones = []
    bone_ids: set[str] = set()
    parents: dict[str, str | None] = {}
    for index, bone in enumerate(bones):
        label = f"rig.bones[{index}]"
        if not isinstance(bone, dict):
            errors.append(f"{label} must be an object")
            continue
        bone_id = bone.get("id")
        if not isinstance(bone_id, str) or not bone_id.strip():
            errors.append(f"{label}.id must be a non-empty string")
            continue
        if bone_id in bone_ids:
            errors.append(f"duplicate bone id: {bone_id}")
        bone_ids.add(bone_id)
        parent = bone.get("parent")
        if parent is not None and not isinstance(parent, str):
            errors.append(f"{label}.parent must be a string or null")
        parents[bone_id] = parent if isinstance(parent, str) else None

    for bone_id, parent in parents.items():
        if parent == bone_id:
            errors.append(f"bone {bone_id} cannot parent itself")
        elif parent is not None and parent not in bone_ids:
            errors.append(f"bone {bone_id} references missing parent: {parent}")

    # Detect cycles in parent chains, including cycles longer than two bones.
    for start in parents:
        visited: set[str] = set()
        current: str | None = start
        while current is not None and current in parents:
            if current in visited:
                errors.append(f"bone hierarchy contains a cycle at: {current}")
                break
            visited.add(current)
            current = parents[current]

    required = rig.get("required_bones", [])
    if not isinstance(required, list) or any(not isinstance(x, str) for x in required):
        errors.append("rig.required_bones must be a list of bone ids")
    else:
        for bone_id in required:
            if bone_id not in bone_ids:
                errors.append(f"required bone is missing: {bone_id}")

    morphs = rig.get("morph_targets", [])
    if not isinstance(morphs, list) or any(not isinstance(x, str) or not x.strip() for x in morphs):
        errors.append("rig.morph_targets must be a list of non-empty strings")
    elif len(morphs) != len(set(morphs)):
        errors.append("rig.morph_targets must not contain duplicates")

    clips = manifest.get("animation_clips", [])
    if not isinstance(clips, list):
        errors.append("animation_clips must be a list")
        clips = []
    clip_ids: set[str] = set()
    for index, clip in enumerate(clips):
        label = f"animation_clips[{index}]"
        if not isinstance(clip, dict):
            errors.append(f"{label} must be an object")
            continue
        clip_id = clip.get("id")
        if not isinstance(clip_id, str) or not clip_id.strip():
            errors.append(f"{label}.id must be a non-empty string")
        elif clip_id in clip_ids:
            errors.append(f"duplicate animation clip id: {clip_id}")
        else:
            clip_ids.add(clip_id)
        duration = clip.get("duration_seconds")
        if not _is_number(duration) or duration <= 0:
            errors.append(f"{label}.duration_seconds must be positive")
        fps = clip.get("source_fps")
        if fps is not None and (not _is_number(fps) or fps <= 0):
            errors.append(f"{label}.source_fps must be positive when supplied")
        tracks = clip.get("tracks", [])
        if not isinstance(tracks, list):
            errors.append(f"{label}.tracks must be a list")
            continue
        for track_index, track in enumerate(tracks):
            if not isinstance(track, dict):
                errors.append(f"{label}.tracks[{track_index}] must be an object")
                continue
            target_type, target = track.get("target_type"), track.get("target")
            if target_type == "bone" and target not in bone_ids:
                errors.append(f"{label}.tracks[{track_index}] references missing bone: {target}")
            elif target_type == "morph" and target not in morphs:
                errors.append(f"{label}.tracks[{track_index}] references missing morph: {target}")
            elif target_type not in {"bone", "morph", "root"}:
                errors.append(f"{label}.tracks[{track_index}].target_type is invalid")
            if target_type == "root" and target not in (None, "root"):
                errors.append(f"{label}.tracks[{track_index}] root target must be null or 'root'")

    return errors
