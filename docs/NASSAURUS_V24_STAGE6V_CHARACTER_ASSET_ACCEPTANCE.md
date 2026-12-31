# Stage 6V — Real Character Asset Acceptance Inventory

## Purpose
Inventory actual files for the configured Bimo and Jaka character manifests before attempting production-asset browser validation. This prevents a declared asset path or synthetic fixture from being mistaken for a real character asset.

## Checks
- Resolves every configured Bimo/Jaka 2D SVG layer under the repository root.
- Reports required missing layers separately from optional layers.
- Discovers GLB/GLTF files located in character-named folders.
- Reports missing assets explicitly; does not create, repair, or fabricate assets.
- Emits JSON for CI/artifact use.

## Important semantics
`PRESENT` means only that at least one matching GLB/GLTF file exists. It does not mean the file is structurally valid, rig-compatible, playable, or visually acceptable. The next acceptance stages must run GLB inspection, rig/bone/morph/clip checks, and browser deformation tests against the exact discovered production file.

The current Bimo/Jaka definitions are 2D SVG-layer manifests. The inventory therefore does not reinterpret them as 3D GLB characters. No production pipeline, renderer, TTS, scheduler, publisher, or auto-post behavior is changed.
