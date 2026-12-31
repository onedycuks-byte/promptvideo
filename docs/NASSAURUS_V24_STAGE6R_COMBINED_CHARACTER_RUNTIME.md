# Stage 6R — Combined Character Runtime Integration

## Goal

Exercise skeletal deformation and facial morph animation simultaneously on the same GLTF-loaded character mesh using the existing Three.js runtime adapter.

## Browser fixture

The deterministic synthetic glTF contains one SkinnedMesh, a two-bone hierarchy (RootBone → ChildBone), one named morph target (JawOpen), and two animation clips. Playwright loads the glTF with Three.js GLTFLoader and applies both clips at absolute time 0.5 seconds in a single runtime frame.

Assertions:
- The live rig validator resolves both bones.
- A root-weighted vertex remains stationary.
- A child-weighted vertex moves +0.5 on X.
- The JawOpen morph influence becomes 0.5.
- Both clips are active through one AnimationMixer adapter instance.

Run from `nassaurus/renderer` after installing the declared dependencies:

```bash
python test_combined_character_runtime.py
```

## Limitations

This is an integration proof for a synthetic fixture, not visual acceptance of a production character. It does not establish realistic skin weights, facial topology, expression quality, phoneme timing, audio-driven lip-sync, retargeting, or arbitrary GLB compatibility. Production pipeline and auto-post remain untouched.
