# Nassaurus v24 — Animation Layers & Blending

## Purpose

Animation layers allow independent clips to contribute to one character pose.
A layer carries a clip ID, weight, priority, blend mode, and optional target
mask. The resolver returns a deterministic evaluation order.

## Blend modes

- `override`: interpolate the current value toward the layer sample by weight.
- `additive`: add the layer sample multiplied by weight.

Layers are sorted by ascending priority and stable ID; higher-priority layers
therefore evaluate later. Zero-weight layers are omitted. An empty mask means
the layer can affect any target; a populated mask limits it to those target IDs.

## Important limitation

The current scalar blender is a contract/reference implementation. It does
not blend quaternion rotations, evaluate Three.js AnimationMixer clips, or
retarget skeletons. Those require type-aware pose blending in the renderer
adapter. The mask target IDs must be mapped to actual rig nodes by that adapter.
