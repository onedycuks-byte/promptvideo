"""Compile a project-scoped scene brief into voice and GLTF animation manifests.

This adapter is additive: it does not invoke TTS, load GLTF, render video, or
change the legacy production pipeline.
"""
from __future__ import annotations

from typing import Any, Mapping
import math

from nassaurus.adapters.voice_adapter import build_voice_manifest
from nassaurus.core.animation_runtime_binding import compile_runtime_bindings


class SceneProductionAdapterError(ValueError):
    """Raised when a scene brief cannot be compiled safely."""


def _positive_number(value: Any, label: str) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value <= 0):
        raise SceneProductionAdapterError(f"{label} must be a positive number")
    return float(value)


def _build_animation_segments(
    scene: dict[str, Any],
    clip_by_id: dict[str, dict[str, Any]],
    catalog_by_id: dict[str, dict[str, Any]],
    compatibility_report: dict[str, Any],
) -> list[dict[str, Any]]:
    requested = scene.get("animation")
    if not isinstance(requested, list) or not requested:
        raise SceneProductionAdapterError(f"{scene.get('id')}: animation must be a non-empty list")

    scene_start = float(scene["start_seconds"])
    scene_end = float(scene["end_seconds"])
    scene_duration = scene_end - scene_start
    resolved = []
    for clip_id in requested:
        if not isinstance(clip_id, str):
            raise SceneProductionAdapterError(
                f"{scene.get('id')}: animation IDs must be strings"
            )
        catalog_clip = catalog_by_id.get(clip_id)
        compatible_clip = clip_by_id.get(clip_id)
        if catalog_clip is None:
            raise SceneProductionAdapterError(
                f"{scene.get('id')}: animation {clip_id!r} is absent from character catalog"
            )
        if compatible_clip is None:
            raise SceneProductionAdapterError(
                f"{scene.get('id')}: animation {clip_id!r} has no compatible GLTF clip"
            )
        duration = _positive_number(
            compatible_clip.get("duration_seconds"),
            f"{scene.get('id')}.{clip_id}.duration_seconds",
        )
        resolved.append({
            "clip_id": clip_id,
            "runtime_clip_id": compatible_clip["animation_clip_id"],
            "animation_index": compatible_clip["animation_index"],
            "clip_duration_seconds": duration,
            "loop": bool(catalog_clip.get("loop", False)),
        })

    # A looping clip may fill a scene or the lead-in before a final action.
    # It may not be followed by another looping clip: that ordering is ambiguous.
    looping_positions = [i for i, item in enumerate(resolved) if item["loop"]]
    if len(looping_positions) > 1:
        raise SceneProductionAdapterError(
            f"{scene.get('id')}: only one looping animation may be used per scene"
        )
    if looping_positions and looping_positions[0] not in (0, len(resolved) - 1):
        raise SceneProductionAdapterError(
            f"{scene.get('id')}: looping animation must be first or last"
        )

    fixed_duration = sum(item["clip_duration_seconds"] for item in resolved if not item["loop"])
    if fixed_duration > scene_duration + 1e-6:
        raise SceneProductionAdapterError(
            f"{scene.get('id')}: non-looping animations exceed scene duration"
        )
    loop_duration = scene_duration - fixed_duration if looping_positions else 0.0
    hold_duration = scene_duration - fixed_duration if not looping_positions else 0.0

    segments = []
    cursor = scene_start
    for item in resolved:
        occupied = loop_duration if item["loop"] else item["clip_duration_seconds"]
        if occupied <= 0:
            continue
        snapshot = {
            "current_state": item["clip_id"],
            "layers": [{
                "clip_id": item["runtime_clip_id"],
                "state": item["clip_id"],
                "role": "current",
                "time_seconds": 0.0,
                "weight": 1.0,
            }],
            "transition_progress": 1.0,
        }
        binding = compile_runtime_bindings(compatibility_report, snapshot)
        segments.append({
            "clip_id": item["clip_id"],
            "gltf_animation_clip_id": item["runtime_clip_id"],
            "animation_index": item["animation_index"],
            "start_seconds": round(cursor, 6),
            "end_seconds": round(cursor + occupied, 6),
            "duration_seconds": round(occupied, 6),
            "clip_duration_seconds": item["clip_duration_seconds"],
            "loop": item["loop"],
            "runtime_binding": binding,
        })
        cursor += occupied

    if hold_duration > 1e-6:
        final_clip = resolved[-1]
        hold_time = max(0.0, final_clip["clip_duration_seconds"] - min(
            1e-4, final_clip["clip_duration_seconds"] / 1000.0
        ))
        hold_snapshot = {
            "current_state": final_clip["clip_id"],
            "layers": [{
                "clip_id": final_clip["runtime_clip_id"],
                "state": final_clip["clip_id"],
                "role": "current",
                "time_seconds": hold_time,
                "weight": 1.0,
            }],
            "transition_progress": 1.0,
        }
        hold_binding = compile_runtime_bindings(compatibility_report, hold_snapshot)
        for command in hold_binding["commands"]:
            command["hold"] = True
        segments.append({
            "kind": "hold_last_pose",
            "clip_id": final_clip["clip_id"],
            "gltf_animation_clip_id": final_clip["runtime_clip_id"],
            "animation_index": final_clip["animation_index"],
            "start_seconds": round(cursor, 6),
            "end_seconds": round(scene_end, 6),
            "duration_seconds": round(hold_duration, 6),
            "hold_time_seconds": hold_time,
            "requires_renderer_pose_clamp": True,
            "runtime_binding": hold_binding,
        })
        cursor = scene_end

    if abs(cursor - scene_end) > 1e-5:
        raise SceneProductionAdapterError(f"{scene.get('id')}: compiled animation timeline has a gap")
    return segments


def compile_scene_production(
    brief: dict[str, Any],
    compatibility_report: dict[str, Any],
    character_catalog: dict[str, Any],
    *,
    voice_mapping: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Compile each scene to a separate Edge TTS manifest and animation timeline."""
    if not isinstance(brief, dict) or not isinstance(brief.get("scenes"), list) or not brief["scenes"]:
        raise SceneProductionAdapterError("brief must contain a non-empty scenes list")
    if (not isinstance(compatibility_report, dict)
            or compatibility_report.get("valid") is not True
            or not isinstance(compatibility_report.get("clips"), list)):
        raise SceneProductionAdapterError("a valid GLTF animation compatibility report is required")
    if not isinstance(character_catalog, dict) or not isinstance(character_catalog.get("characters"), list):
        raise SceneProductionAdapterError("character_catalog must contain a characters list")

    character_id = brief.get("character", {}).get("character_id")
    character = next(
        (item for item in character_catalog["characters"]
         if isinstance(item, dict) and item.get("character_id") == character_id),
        None,
    )
    if character is None or character.get("asset_status") != "ready":
        raise SceneProductionAdapterError(f"selected character is not ready: {character_id!r}")
    catalog_clips = character.get("animation_clips")
    if not isinstance(catalog_clips, list):
        raise SceneProductionAdapterError("selected character has no animation catalog")
    catalog_by_id = {
        item.get("id"): item for item in catalog_clips
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    # Catalog IDs are stable lowercase IDs; glTF/registry names may preserve
    # display casing. Resolve by either ID or display name, case-insensitively.
    report_by_name = {}
    for clip in compatibility_report["clips"]:
        if not isinstance(clip, dict) or clip.get("valid") is not True:
            continue
        runtime_id = clip.get("animation_clip_id")
        if not isinstance(runtime_id, str) or not runtime_id.strip():
            continue
        key = runtime_id.casefold()
        if key in report_by_name:
            raise SceneProductionAdapterError(f"duplicate compatible GLTF clip name: {runtime_id}")
        report_by_name[key] = clip

    clip_by_id = {}
    for catalog_id, catalog_clip in catalog_by_id.items():
        candidates = [catalog_id, catalog_clip.get("name")]
        matches = [report_by_name[value.casefold()] for value in candidates
                   if isinstance(value, str) and value.casefold() in report_by_name]
        unique = {item["animation_clip_id"]: item for item in matches}
        if len(unique) > 1:
            raise SceneProductionAdapterError(
                f"ambiguous GLTF clip mapping for catalog animation {catalog_id}"
            )
        if unique:
            clip_by_id[catalog_id] = next(iter(unique.values()))

    if any(not isinstance(item, dict) for item in brief["scenes"]):
        raise SceneProductionAdapterError("every scene must be an object")
    scenes = sorted(brief["scenes"], key=lambda item: item.get("start_seconds", -1))
    compiled_scenes = []
    previous_end = 0.0
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict) or not isinstance(scene.get("id"), str):
            raise SceneProductionAdapterError(f"scene {index} must have an id")
        start = scene.get("start_seconds")
        end = scene.get("end_seconds")
        if (isinstance(start, bool) or not isinstance(start, (int, float))
                or isinstance(end, bool) or not isinstance(end, (int, float))
                or start < 0 or end <= start):
            raise SceneProductionAdapterError(f"{scene['id']}: invalid scene interval")
        if abs(float(start) - previous_end) > 1e-6:
            raise SceneProductionAdapterError(f"{scene['id']}: scene intervals must be contiguous")
        dialogue = scene.get("dialogue")
        voice_manifest = build_voice_manifest(
            {"dialogue": dialogue}, mapping=voice_mapping, environ=environ
        )
        animation_segments = _build_animation_segments(
            scene, clip_by_id, catalog_by_id, compatibility_report
        )
        compiled_scenes.append({
            "scene_id": scene["id"],
            "start_seconds": float(start),
            "end_seconds": float(end),
            "voice_manifest": voice_manifest,
            "animation_segments": animation_segments,
            "camera": scene.get("camera", {}),
        })
        previous_end = float(end)

    production = brief.get("production", {})
    target_duration = production.get("target_duration_seconds") if isinstance(production, dict) else None
    if target_duration is not None:
        if (isinstance(target_duration, bool) or not isinstance(target_duration, (int, float))
                or not math.isfinite(target_duration) or target_duration <= 0):
            raise SceneProductionAdapterError("target_duration_seconds must be a positive finite number")
        if abs(previous_end - float(target_duration)) > 1e-6:
            raise SceneProductionAdapterError("scene timeline does not match target_duration_seconds")

    return {
        "project_id": brief.get("project_id"),
        "character_id": character_id,
        "provider": "edge_tts",
        "background_music": False,
        "render_requested": False,
        "scenes": compiled_scenes,
        "metadata_only": True,
        "tts_synthesis_performed": False,
        "render_performed": False,
    }
