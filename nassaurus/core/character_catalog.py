"""Additive character catalog for scene-level character selection.

The catalog never replaces the existing default character. New characters are
registered as optional entries and can be selected by individual scenes once
their asset is present and marked ready.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any


class CharacterCatalogError(ValueError):
    """Invalid character catalog or unavailable scene selection."""


def _safe_asset_uri(value: Any) -> bool:
    return (
        isinstance(value, str) and bool(value.strip())
        and not value.startswith("/") and chr(92) not in value
        and ".." not in PurePosixPath(value).parts
    )


def validate_character_entry(entry: Any) -> list[str]:
    if not isinstance(entry, dict):
        return ["character entry must be an object"]
    errors: list[str] = []
    for field in ("character_id", "display_name"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if not _safe_asset_uri(entry.get("asset_uri")):
        errors.append("asset_uri must be a safe repository-relative path")
    if entry.get("asset_status") not in {
        "ready", "pending_binary_upload", "pending_binary_validation"
    }:
        errors.append(
            "asset_status must be ready, pending_binary_upload, or pending_binary_validation"
        )
    joint_count = entry.get("joint_count")
    if isinstance(joint_count, bool) or not isinstance(joint_count, int) or joint_count < 0:
        errors.append("joint_count must be a non-negative integer")
    clips = entry.get("animation_clips")
    if not isinstance(clips, list) or not clips:
        errors.append("animation_clips must be a non-empty list")
    else:
        ids: set[str] = set()
        for index, clip in enumerate(clips):
            label = f"animation_clips[{index}]"
            if not isinstance(clip, dict):
                errors.append(f"{label} must be an object")
                continue
            clip_id, name = clip.get("id"), clip.get("name")
            if not isinstance(clip_id, str) or not clip_id.strip() or clip_id in ids:
                errors.append(f"{label}.id must be non-empty and unique")
            else:
                ids.add(clip_id)
            if not isinstance(name, str) or not name.strip():
                errors.append(f"{label}.name must be non-empty")
            duration = clip.get("duration_seconds")
            if (isinstance(duration, bool) or not isinstance(duration, (int, float))
                    or duration <= 0):
                errors.append(f"{label}.duration_seconds must be positive")
    return errors


def merge_character_catalog(
    existing: list[dict[str, Any]],
    additions: list[dict[str, Any]],
    default_character_id: str,
) -> dict[str, Any]:
    """Merge additions without replacing existing entries or changing default."""
    if not isinstance(existing, list) or not isinstance(additions, list):
        raise CharacterCatalogError("existing and additions must be lists")
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source, entries in (("existing", existing), ("additions", additions)):
        for index, entry in enumerate(entries):
            errors = validate_character_entry(entry)
            if errors:
                raise CharacterCatalogError(
                    f"{source}[{index}]: " + "; ".join(errors)
                )
            character_id = entry["character_id"]
            if character_id in seen:
                raise CharacterCatalogError(f"duplicate character_id: {character_id}")
            seen.add(character_id)
            merged.append(dict(entry))
    if not isinstance(default_character_id, str) or default_character_id not in seen:
        raise CharacterCatalogError("default_character_id must reference an existing character")
    return {
        "characters": merged,
        "default_character_id": default_character_id,
    }


def resolve_scene_character(
    scene_character_id: str | None,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    """Resolve a scene override or unchanged project default; fail closed if unavailable."""
    default_id = catalog.get("default_character_id")
    selected_id = scene_character_id or default_id
    characters = {
        item["character_id"]: item for item in catalog.get("characters", [])
    }
    if selected_id not in characters:
        raise CharacterCatalogError(f"unknown scene character: {selected_id}")
    character = characters[selected_id]
    if character.get("asset_status") != "ready":
        raise CharacterCatalogError(
            f"character asset is not ready: {selected_id}"
        )
    return dict(character)
