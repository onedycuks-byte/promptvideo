# Stage 6P — Live glTF Skinning and Vertex Deformation

## Purpose

Stage 6P adds a browser-level integration test that loads a self-contained glTF 2.0 skinned mesh through Three.js `GLTFLoader`, validates the live skeleton using the Stage 6O runtime validator, plays a real translation animation through the Stage 6M `AnimationMixer` adapter, and checks the resulting skinned vertex position.

## Fixture

`skinned_rig_integration.html` builds a minimal glTF document in-browser with:
- one skinned triangular mesh;
- one root bone and one-joint skin;
- POSITION, JOINTS_0, WEIGHTS_0, index, and inverse-bind-matrix accessors;
- one LINEAR bone translation animation from X=0 to X=1.

The fixture is intentionally synthetic and deterministic. It is not a production character asset.

## Automated validation

Run from `nassaurus/renderer` after installing the declared npm and Playwright dependencies:

```bash
python test_skinned_rig_integration.py
```

The browser test animates the child bone at 0.5 seconds. It asserts that a vertex weighted to the root remains stationary while a vertex weighted to the child moves +0.5 on X. It also asserts that GLTFLoader creates a live SkinnedMesh and that the Stage 6O validator resolves both required bones against the loaded skeleton.

The experimental renderer-preview workflow runs this test before its existing preview render.

## Scope and limitations

This test demonstrates an end-to-end Three.js GLTFLoader → live Skeleton → AnimationMixer → skinned vertex deformation path for a minimal one-bone fixture. It does not establish:
- quality of a production character's topology, weights, bind pose, or multi-bone hierarchy;
- correctness of arbitrary downloaded GLB assets;
- multi-clip transitions, retargeting, facial morph animation, or lip-sync;
- production integration or permission to change the legacy PromptVideo pipeline.

A representative production-quality character GLB is still required for visual acceptance.
