# Nassaurus v24 Stage 6F — Clip Binding Registry

## Purpose
Maps renderer-neutral acting actions to named animation clip assets. Character-specific mappings take precedence over wildcard mappings. Missing actions can follow explicit fallback chains.

## API
- compile_clip_registry(data): validates unique clip IDs and unique character/action mappings, asset references, duration, loop flag, tags, and fallback declarations.
- resolve_clip(registry, character_id, action, required=True): returns a deterministic binding or raises when required.
- bind_acting_actions(compiled_plan, registry, required=True): attaches bindings while preserving the original timing and acting metadata.

## Resolution order
1. Exact character ID + requested action.
2. Wildcard character ID + requested action.
3. Declared fallback actions in listed order, each checked exact-character then wildcard.
4. Return null only when required=False; otherwise raise ClipRegistryError.

## Limits
Asset references are metadata strings. This stage does not open GLB/GLTF files, inspect skeletons, verify animation names inside files, load clips into Three.js, retarget motion, or guarantee visual suitability. Fallbacks are explicit and deterministic, not inferred.

## Safety
No production rendering, scheduler, TTS, script bank, publisher, credentials, or Facebook auto-post path is changed.
