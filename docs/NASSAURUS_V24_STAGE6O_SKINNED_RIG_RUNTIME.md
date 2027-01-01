# Nassaurus v24 Stage 6O — Live Skinned Rig Runtime Validation

## Goal
Stage 6O adds a renderer-side gate that checks whether the canonical bone mapping resolves to actual bone objects in the loaded Three.js scene's live `SkinnedMesh.skeleton.bones` arrays.

## Implementation
- `nassaurus/renderer/skinned_rig_runtime.js` exports `inspectSkinnedRig()` to CommonJS and the browser global.
- The validator traverses the loaded scene, requires at least one `SkinnedMesh`, validates skeleton presence and bone-matrix buffer shape, resolves glTF node indices to actual loaded objects, and confirms required mapped objects are present in a live skeleton.
- `tests/js/skinned_rig_runtime.test.js` covers valid rigs, missing meshes/skeletons, non-bone nodes, invalid buffers, duplicate/out-of-range mappings, and missing required mappings.
- `.github/workflows/validate.yml` runs the new Node test.

## Acceptance
A valid report proves structural correspondence between mapped glTF node objects and a loaded Three.js skeleton. It does not prove the character visibly deforms correctly, that inverse bind matrices are correct, or that animation tracks drive the expected skin vertices.

## Limitations / next work
This stage does not load a representative production character GLB, validate skin weights or inverse-bind matrices, test bind-pose correctness, or measure vertex deformation. Next acceptance should add a real browser fixture with a skinned mesh and animated bone, then test bone-matrix and vertex deformation results. A representative production character asset is still required before claiming character rig compatibility.

## Production boundary
This is an experimental renderer module and validation only. Production generation, audio, scheduling, Facebook publishing, secrets, and auto-post behavior remain untouched.
