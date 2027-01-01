# Stage 6P — Live glTF Skinning and Vertex Deformation

## Purpose

Stage 6P adds a browser-level integration test that loads a self-contained glTF 2.0 skinned mesh through Three.js `GLTFLoader`, validates the live skeleton using the Stage 6O runtime validator, plays a real translation animation through the Stage 6M `AnimationMixer` adapter, and checks resulting skinned vertex positions.

## Fixture

`skinned_rig_integration.html` builds a deterministic synthetic glTF document with:
- one skinned triangular mesh;
- a two-bone hierarchy (RootBone → ChildBone);
- a skin whose joint list contains both bones;
- POSITION, JOINTS_0, WEIGHTS_0, index, and inverse-bind-matrix accessors;
- a LINEAR translation animation that moves ChildBone from X=0 to X=1.

## Automated validation

Run from `nassaurus/renderer` after installing the declared npm and Playwright dependencies:

```bash
python test_skinned_rig_integration.py
```

The browser test asserts that GLTFLoader creates a live SkinnedMesh and that the Stage 6O validator resolves both required bones. At 0.5 seconds, a root-weighted vertex must remain stationary and a child-weighted vertex must move +0.5 on X.

The experimental renderer-preview workflow runs this test before the silent preview render.

## Scope and limitations

This is a synthetic two-bone fixture, not a production character asset. It does not establish production topology/weight quality, bind-pose correctness across arbitrary assets, retargeting, facial morph animation, or lip-sync. A representative production-quality character GLB is still required for visual acceptance.

No production pipeline or auto-post behavior is changed.
