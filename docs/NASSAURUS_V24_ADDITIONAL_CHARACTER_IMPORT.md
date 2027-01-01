# Nassaurus v24 — Additive Character Import

## Decision
The user-selected rigged GLB is an additional character in the existing
PromptVideo Auto / Nassaurus Studio v24 project. It must not replace, rename,
or delete any existing character, scene assignment, or default character.
The catalog display name remains **Nassaurus Rigged — Additional Character**.

## Source asset
- Stable ID: `nassaurus_rigged_v1`.
- Original filename: `e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb`.
- Repository path: `characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb`.
- Size: 23,366,180 bytes; SHA-256 verified by GitHub Actions.
- glTF 2.0; 1 skinned mesh, 24 joints, 26 nodes, 12 animation clips.
- No morph targets and no dedicated tail or jaw joint.

## Technical acceptance
GitHub Actions passed:
- Exact binary size and SHA-256 comparison.
- Browser load of the repository GLB using Three.js GLTFLoader.
- 1 SkinnedMesh and 24 skeleton joints detected.
- All 12 declared animation clips loaded and exercised through AnimationMixer.
- Existing code validation suite passed.

The structural report is stored at
`nassaurus/qa/reports/nassaurus_rigged_v1_structural_report.json`.

## Integration contract
- The catalog is additive; the existing project default remains authoritative.
- A scene may override its character with the new stable ID only after acceptance.
- A scene without an override continues using the existing project default.
- A missing/unready selected asset fails closed; it must not silently switch
  the scene to another character.
- Existing production rendering, scheduling, TTS, and Facebook publication
  paths remain unchanged.

## Remaining gate
Catalog status is `pending_visual_review`. Human visual review of all 12
animations is still required before the status becomes `ready` and before the
character is selectable for production scenes. No MP4 production render or
Facebook auto-post is part of this import task.
