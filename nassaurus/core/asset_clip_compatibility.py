"""Cross-check character rig manifests, clip registry entries, and acting plans.

Metadata-level validation only: no GLB/GLTF binary parsing or renderer playback.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

from .clip_registry import ClipRegistryError, bind_acting_actions, compile_clip_registry
from .rig_contract import validate_rig_manifest


class CompatibilityError(ValueError):
    """Invalid compatibility input."""


def _safe_asset_ref(value: Any) -> bool:
    return (isinstance(value, str) and bool(value.strip())
            and not value.startswith("/") and chr(92) not in value
            and ".." not in PurePosixPath(value).parts)


def validate_asset_clip_compatibility(
    manifests: Any,
    registry_data: Any,
    acting_plan: dict[str, Any] | None = None,
    *,
    require_all_actions: bool = True,
) -> dict[str, Any]:
    """Cross-check manifests, registry paths/clip IDs, durations, and acting cues."""
    if not isinstance(manifests, list) or not manifests:
        raise CompatibilityError("manifests must be a non-empty list")
    errors: list[str] = []
    warnings: list[str] = []
    manifest_by_actor: dict[str, dict[str, Any]] = {}
    for index, manifest in enumerate(manifests):
        manifest_errors = validate_rig_manifest(manifest)
        if manifest_errors:
            errors.extend(f"manifests[{index}]: {message}" for message in manifest_errors)
            continue
        actor_id = manifest["character_id"]
        if actor_id in manifest_by_actor:
            errors.append(f"duplicate character manifest: {actor_id}")
        else:
            manifest_by_actor[actor_id] = manifest

    try:
        registry = compile_clip_registry(registry_data)
    except (ClipRegistryError, TypeError, AttributeError) as exc:
        raise CompatibilityError(f"invalid clip registry: {exc}") from exc

    checked = 0
    for clip in registry["clips"]:
        actor_id = clip["character_id"]
        if not _safe_asset_ref(clip["asset_ref"]):
            errors.append(f"{clip['id']}: asset_ref must be a safe relative path")
            continue
        if actor_id == "*":
            warnings.append(f"{clip['id']}: wildcard clip is not checked against a character rig")
            continue
        manifest = manifest_by_actor.get(actor_id)
        if manifest is None:
            errors.append(f"{clip['id']}: no rig manifest for character {actor_id}")
            continue
        declared_clips = {
            item["id"]: item for item in manifest.get("animation_clips", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        animation_clip_id = clip.get("animation_clip_id")
        if animation_clip_id is not None:
            if animation_clip_id not in declared_clips:
                errors.append(f"{clip['id']}: animation_clip_id not found in {actor_id} manifest: {animation_clip_id}")
                continue
            declared = declared_clips[animation_clip_id]
            allowed_assets = {manifest["asset"].get("uri")}
            if isinstance(declared.get("asset_uri"), str):
                allowed_assets.add(declared["asset_uri"])
            if clip["asset_ref"] not in allowed_assets:
                errors.append(f"{clip['id']}: asset_ref does not match character asset or declared clip asset for {animation_clip_id}")
                continue
            if clip.get("duration_seconds") is not None:
                declared_duration = declared.get("duration_seconds")
                if declared_duration is not None and abs(clip["duration_seconds"] - declared_duration) > 1e-6:
                    errors.append(f"{clip['id']}: duration_seconds disagrees with manifest clip {animation_clip_id}")
                    continue
        elif clip["asset_ref"] != manifest["asset"].get("uri"):
            warnings.append(f"{clip['id']}: separate clip asset has no animation_clip_id metadata link")
        checked += 1

    bound_plan = None
    if acting_plan is not None and not errors:
        try:
            bound_plan = bind_acting_actions(acting_plan, registry, required=require_all_actions)
        except (ClipRegistryError, KeyError, TypeError) as exc:
            errors.append(f"acting plan binding failed: {exc}")

    return {
        "compatible": not errors,
        "errors": errors,
        "warnings": warnings,
        "characters_checked": len(manifest_by_actor),
        "registry_clips_checked": checked,
        "acting_plan_bound": bound_plan is not None,
        "bound_acting_plan": bound_plan,
    }
