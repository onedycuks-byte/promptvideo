# Nassaurus Studio v24 — Stage 6M: Character Animation Adapter

## Purpose
Connect the additive character catalog and the renderer-neutral motion plan.
An actor can use the existing default character or an explicitly assigned
additional character. A scene-level character override is also supported.

## API
- `compile_character_animation_adapter(catalog, actor_assignments=None)`
  validates catalog IDs, keeps the catalog default unchanged, and records
  actor-specific assignments.
- `resolve_actor_character(adapter, actor_id, scene_character_id=None)`
  resolves scene override, actor assignment, then the original default.
  Assets must have `asset_status: ready`.
- `resolve_character_clip(character, clip_id)` accepts an exact declared
  clip ID or exact animation name.
- `bind_motion_plan(adapter, compiled_motion_plan)` enriches animation tracks
  with character ID, asset URI, clip ID/name, and declared duration.

## Safety and compatibility
- Existing catalog entries are retained; new characters are additive.
- The catalog's default character is never changed by actor assignments.
- A clip must exist on the actor's resolved character. Missing clips fail
  closed instead of silently substituting a different animation.
- Non-animation tracks and all authored timing remain unchanged.
- Pending/unreviewed character assets cannot be resolved for production.
- This is metadata binding only. It does not parse GLB binaries, retarget
  skeletons, load assets, play clips, generate keyframes, or render MP4.
- Clip metadata is only as accurate as the supplied/validated character
  catalog. Binary inspection and renderer runtime integration remain separate.

## Validation
Run:
`python -m unittest tests.test_nassaurus_character_animation_adapter -v`

The GitHub Actions planning validation workflow includes this test module.
