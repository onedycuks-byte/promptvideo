"""Deterministic registry mapping acting cues to available animation clips.

No renderer or GLTF loader is invoked here; this module resolves metadata only.
"""
from __future__ import annotations
from typing import Any

class ClipRegistryError(ValueError):
    """Invalid clip registry or unresolved required action."""

def compile_clip_registry(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ClipRegistryError("registry must be an object")
    raw = data.get("clips")
    if not isinstance(raw, list) or not raw:
        raise ClipRegistryError("clips must be a non-empty list")
    entries: dict[tuple[str, str], dict[str, Any]] = {}
    ids: set[str] = set()
    for i, clip in enumerate(raw):
        if not isinstance(clip, dict):
            raise ClipRegistryError(f"clips[{i}] must be an object")
        cid, actor, action, asset = (clip.get("id"), clip.get("character_id", "*"),
                                     clip.get("action"), clip.get("asset_ref"))
        if not isinstance(cid, str) or not cid.strip() or cid in ids:
            raise ClipRegistryError(f"clips[{i}].id must be non-empty and unique")
        ids.add(cid)
        if not isinstance(actor, str) or not actor.strip():
            raise ClipRegistryError(f"{cid}: character_id must be a string or '*'")
        if not isinstance(action, str) or not action.strip():
            raise ClipRegistryError(f"{cid}: action must be a non-empty string")
        if not isinstance(asset, str) or not asset.strip():
            raise ClipRegistryError(f"{cid}: asset_ref must be a non-empty string")
        duration = clip.get("duration_seconds")
        if duration is not None and (isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration <= 0):
            raise ClipRegistryError(f"{cid}: duration_seconds must be > 0 or null")
        loop = clip.get("loop", False)
        if not isinstance(loop, bool):
            raise ClipRegistryError(f"{cid}: loop must be boolean")
        if (actor, action) in entries:
            raise ClipRegistryError(f"duplicate mapping for {actor}:{action}")
        tags = clip.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(t, str) or not t.strip() for t in tags):
            raise ClipRegistryError(f"{cid}: tags must be a list of non-empty strings")
        animation_clip_id = clip.get("animation_clip_id")
        if animation_clip_id is not None and (
            not isinstance(animation_clip_id, str) or not animation_clip_id.strip()
        ):
            raise ClipRegistryError(f"{cid}: animation_clip_id must be a non-empty string when supplied")
        entries[(actor, action)] = {"id": cid, "character_id": actor, "action": action,
                                    "asset_ref": asset, "duration_seconds": duration,
                                    "loop": loop, "tags": list(tags),
                                    "animation_clip_id": animation_clip_id}
    fallback = data.get("fallbacks", {})
    if not isinstance(fallback, dict):
        raise ClipRegistryError("fallbacks must be an object")
    normalized_fallbacks = {}
    for action, chain in fallback.items():
        if not isinstance(action, str) or not isinstance(chain, list) or any(not isinstance(x, str) or not x.strip() for x in chain):
            raise ClipRegistryError(f"invalid fallback chain for {action}")
        if action in chain:
            raise ClipRegistryError(f"fallback chain for {action} cannot refer to itself")
        normalized_fallbacks[action] = list(chain)
    return {"clips": list(entries.values()), "fallbacks": normalized_fallbacks}

def resolve_clip(registry: dict[str, Any], character_id: str, action: str,
                 required: bool = True) -> dict[str, Any] | None:
    """Resolve exact character mapping, then wildcard mapping, then declared fallbacks."""
    if not isinstance(character_id, str) or not character_id.strip():
        raise ClipRegistryError("character_id must be non-empty")
    if not isinstance(action, str) or not action.strip():
        raise ClipRegistryError("action must be non-empty")
    index = {(c["character_id"], c["action"]): c for c in registry.get("clips", [])}
    candidates, visited = [action], set()
    fallbacks = registry.get("fallbacks", {})
    while candidates:
        candidate = candidates.pop(0)
        if candidate in visited:
            continue
        visited.add(candidate)
        match = index.get((character_id, candidate)) or index.get(("*", candidate))
        if match:
            result = dict(match)
            result["requested_action"] = action
            result["resolved_action"] = candidate
            result["used_fallback"] = candidate != action
            return result
        candidates.extend(fallbacks.get(candidate, []))
    if required:
        raise ClipRegistryError(f"no clip found for {character_id}:{action} or its fallback chain")
    return None

def bind_acting_actions(compiled_plan: dict[str, Any], registry: dict[str, Any],
                        required: bool = True) -> dict[str, Any]:
    """Attach resolved clip metadata to every action without changing plan timing."""
    bound = []
    for action in compiled_plan.get("actions", []):
        clip = resolve_clip(registry, action["actor_id"], action["action"], required=required)
        item = dict(action)
        item["clip_binding"] = clip
        bound.append(item)
    return {**compiled_plan, "actions": bound, "clip_bindings_complete": all(a["clip_binding"] is not None for a in bound)}
