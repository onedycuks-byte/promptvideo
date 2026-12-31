# Nassaurus v24 Stage 6J — Morph Target Binding

## Implemented

- Reads glTF mesh extras.targetNames.
- Resolves canonical morph target names from the rig manifest.
- Supports explicit name-to-index overrides.
- Rejects ambiguous mappings, invalid name counts, and inconsistent primitive
  morph target counts.
- Supports strict required targets or optional unresolved targets.

## Limitation

The binding is metadata-only. It does not evaluate morph accessor data,
deformation ranges, facial topology, or Three.js morphTargetInfluences. Actual
facial quality and lip-sync behavior remain unverified until real assets and
renderer runtime are exercised.
