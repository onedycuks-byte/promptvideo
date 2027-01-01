# Nassaurus v24 — Stage 6X: Character Awareness & Environment Perception

## Purpose
Creates deterministic per-character awareness snapshots from authored actor positions, sense radii, and environment-object descriptors.

## Output
- Nearby actors and props within each actor's sense radius.
- Deterministically sorted nearest actor and object.
- Object category, tags, authored radius, surface distance, and metadata.
- Detached scene context for downstream decision rules.

## Boundaries
This is a proximity-based planning model. It does not perform raycasts, occlusion, vision cones, audio sensing, mesh analysis, physics, semantic inference, or autonomous action execution. Positions and radii must be supplied by the caller. It does not modify the existing production pipeline.

## Validation
Run: python -m unittest tests.test_nassaurus_character_awareness -v
