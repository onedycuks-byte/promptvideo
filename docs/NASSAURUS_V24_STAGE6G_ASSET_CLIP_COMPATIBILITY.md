# Nassaurus v24 Stage 6G — Asset & Clip Compatibility Validator

## Purpose

Stage 6G cross-checks the existing rig manifest contract, clip registry, and
optional acting plan before runtime integration. It is deterministic and
renderer-neutral.

## Contract

- Every supplied character manifest is checked by validate_rig_manifest.
- Character IDs must be unique.
- Non-wildcard clip entries must have a matching character manifest.
- Clip asset_ref values must be safe repository-relative paths.
- Optional animation_clip_id references must exist in that character's
  animation_clips manifest.
- When linked, the clip asset must match the character asset URI or the
  animation clip's optional asset_uri.
- When both sides specify duration, they must agree.
- Wildcard entries are warnings because no single rig establishes compatibility.
- An optional acting plan is bound through the existing clip registry API.

## API

validate_asset_clip_compatibility(manifests, registry_data, acting_plan=None,
require_all_actions=True) returns compatible, errors, warnings, counts, and
the optional bound acting plan.

## Limitations

This stage does not parse GLB/GLTF binary data, inspect actual node or skeleton
contents, validate inverse-bind matrices, load Three.js AnimationClips,
retarget motion, or prove that a clip can play. Those require binary asset
inspection and renderer runtime work. An unlinked separate asset warning does
not prove that the referenced file exists.
