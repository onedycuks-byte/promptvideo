# Portrait camera plan contract (experimental)

The camera plan is a renderer-neutral contract for the Nassaurus v24 adapter.
It deliberately does not change `engine.js` or claim that the current MP4 has
been reframed. A future adapter must consume this contract and translate the
normalized subject anchors/bounds and camera target into actual Three.js camera
and character transforms.

## Coordinate system

- Canvas origin is top-left.
- x, y, width, height are normalized to 0..1.
- Portrait canvas is 9:16.
- `safe_zone` is the allowed region for faces and essential body parts.
- `overlay_regions` reserve caption/title areas. Subject bounds must not
  overlap them.
- `character_height_ratio` bounds the character's projected height as a
  fraction of canvas height; adjacent shots should use compatible ranges
  unless a deliberate close-up is called for.

## Required shot fields

Each shot supplies a unique id, shot size, normalized subject anchor,
normalized subject bounds, projected character-height range, 3D camera target,
and transition type. This makes shot intent explicit and machine-checkable.

## Current scope

The validator catches malformed plans, out-of-frame subjects, subject/caption
overlap, invalid scale ranges, duplicate shot IDs, and incomplete camera
targets. It does not inspect rendered pixels, infer 3D bounds, prevent foot
sliding, or guarantee continuity. Those require the renderer adapter and
rendered-frame tests.

## Integration sequence

1. Validate a camera plan before rendering.
2. Map each shot to a camera/subject transform in a separate adapter module.
3. Render a contact sheet for each shot.
4. Compare projected subject bounds with the plan.
5. Keep the legacy production renderer untouched until user review passes.
