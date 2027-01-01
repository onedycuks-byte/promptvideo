"""Character/GLB animation adapter for the renderer-neutral motion plan.

This module binds existing character catalog metadata to animation tracks. It
never loads a GLB, changes a default character, or invokes a renderer.
"""
from __future__ import annotations

from typing import Any

from .character_catalog import CharacterCatalogError, resolve_scene_character


class CharacterAnimationAdapterError(ValueError):
    """Invalid character assignment or unavailable animation clip."""


def compile_character_animation_adapter(
    catalog: dict[str, Any],
    actor_assignments: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compile selectable character assets and actor bindings without replacing defaults.

    actor_assignments maps motion-plan actor IDs to catalog character IDs. Actors
    not listed use the catalog's existing default character.
    """
    if not isinstance(catalog, dict):
        raise CharacterAnimationAdapterError("catalog must be an object")
    characters = catalog.get("characters")
    default_id = catalog.get("default_character_id")
    if not isinstance(characters, list) or not characters:
        raise CharacterAnimationAdapterError("catalog.characters must be non-empty")
    if not isinstance(default_id, str) or not default_id.strip():
        raise CharacterAnimationAdapterError("catalog.default_character_id is required")
    if actor_assignments is None:
        actor_assignments = {}
    if not isinstance(actor_assignments, dict):
        raise CharacterAnimationAdapterError("actor_assignments must be an object")

    by_id: dict[str, dict[str, Any]] = {}
    for index, character in enumerate(characters):
        if not isinstance(character, dict):
            raise CharacterAnimationAdapterError(f"characters[{index}] must be an object")
        character_id = character.get("character_id")
        if not isinstance(character_id, str) or not character_id.strip():
            raise CharacterAnimationAdapterError(f"characters[{index}].character_id is required")
        if character_id in by_id:
            raise CharacterAnimationAdapterError(f"duplicate character_id: {character_id}")
        by_id[character_id] = dict(character)
    if default_id not in by_id:
        raise CharacterAnimationAdapterError("default_character_id is not in catalog")

    bindings: dict[str, str] = {}
    for actor_id, character_id in actor_assignments.items():
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise CharacterAnimationAdapterError("actor assignment keys must be non-empty strings")
        if not isinstance(character_id, str) or character_id not in by_id:
            raise CharacterAnimationAdapterError(f"{actor_id}: unknown character_id {character_id}")
        bindings[actor_id] = character_id

    # Keep the catalog's default intact; explicit actor assignments are additive.
    return {
        "schema": "nassaurus.character-animation-adapter.v1",
        "default_character_id": default_id,
        "characters": [dict(item) for item in characters],
        "actor_assignments": bindings,
        "selectable_character_ids": [
            item["character_id"] for item in characters
            if item.get("asset_status") == "ready"
        ],
    }


def resolve_actor_character(
    adapter: dict[str, Any], actor_id: str, scene_character_id: str | None = None
) -> dict[str, Any]:
    """Resolve explicit scene override, actor assignment, then catalog default."""
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise CharacterAnimationAdapterError("actor_id must be a non-empty string")
    catalog = {
        "characters": adapter.get("characters", []),
        "default_character_id": adapter.get("actor_assignments", {}).get(
            actor_id, adapter.get("default_character_id")
        ),
    }
    try:
        return resolve_scene_character(scene_character_id, catalog)
    except CharacterCatalogError as exc:
        raise CharacterAnimationAdapterError(str(exc)) from exc


def resolve_character_clip(character: dict[str, Any], clip_id: str) -> dict[str, Any]:
    """Resolve a clip by declared clip id or exact GLB animation name."""
    if not isinstance(clip_id, str) or not clip_id.strip():
        raise CharacterAnimationAdapterError("clip_id must be a non-empty string")
    clips = character.get("animation_clips", [])
    matches = [
        clip for clip in clips if isinstance(clip, dict)
        and clip_id in {clip.get("id"), clip.get("name")}
    ]
    if len(matches) != 1:
        raise CharacterAnimationAdapterError(
            f"{character.get('character_id')}: animation clip not found or ambiguous: {clip_id}"
        )
    return dict(matches[0])


def bind_motion_plan(
    adapter: dict[str, Any], compiled_motion_plan: dict[str, Any]
) -> dict[str, Any]:
    """Attach the selected GLB asset and validated clip metadata to animation tracks."""
    if not isinstance(compiled_motion_plan, dict):
        raise CharacterAnimationAdapterError("compiled_motion_plan must be an object")
    actors = compiled_motion_plan.get("actors")
    if not isinstance(actors, list):
        raise CharacterAnimationAdapterError("motion plan actors must be a list")
    character_by_actor: dict[str, dict[str, Any]] = {}
    for actor_id in actors:
        character_by_actor[actor_id] = resolve_actor_character(adapter, actor_id)

    bound_tracks: list[dict[str, Any]] = []
    for track in compiled_motion_plan.get("tracks", []):
        item = dict(track)
        if track.get("kind") == "animation":
            actor_id = track.get("actor_id")
            if actor_id is None:
                raise CharacterAnimationAdapterError(
                    f"{track.get('id')}: animation track requires actor_id"
                )
            character = character_by_actor.get(actor_id)
            if character is None:
                raise CharacterAnimationAdapterError(f"unknown motion-plan actor: {actor_id}")
            clip = resolve_character_clip(character, track.get("clip_id"))
            item["character_binding"] = {
                "character_id": character["character_id"],
                "asset_uri": character["asset_uri"],
                "clip_id": clip["id"],
                "clip_name": clip["name"],
                "duration_seconds": clip["duration_seconds"],
            }
        bound_tracks.append(item)
    return {
        **compiled_motion_plan,
        "tracks": bound_tracks,
        "character_adapter_schema": adapter.get("schema"),
        "character_bindings": {
            actor_id: character["character_id"]
            for actor_id, character in character_by_actor.items()
        },
        "character_bindings_complete": True,
    }
