# Nassaurus v24 — Additive Character Import

## Decision
The user-selected rigged GLB is an additional character in the existing
PromptVideo Auto / Nassaurus Studio v24 project. It must not replace, rename,
or delete any existing character, scene assignment, or default character.

## Source asset inspection
The uploaded GLB was structurally read as glTF 2.0. Its JSON chunk declares:
- 1 mesh, 1 skin, 24 joints, and 26 nodes.
- 12 animation clips: Idle, Walk, Run, Jump, Wave, Dance, Punch, Kick,
  Crouch idle, Victory, Zombie walk, and Fall down.
- 1 material, 3 textures, and 3 images.
- No morph targets and no dedicated tail or jaw joint were found.

Animation durations recorded from the clip input accessors:
Idle 3.0s; Walk 1.0s; Run 0.66s; Jump 1.2s; Wave 1.6s; Dance 2.0s;
Punch 0.9s; Kick 1.1s; Crouch idle 2.0s; Victory 1.4s;
Zombie walk 1.8s; Fall down 1.6s.

## Integration contract
- Stable ID: `nassaurus_rigged_v1`.
- Target asset path: `characters/nassaurus_rigged_v1/character.glb`.
- The catalog is additive; the existing project default remains authoritative.
- A scene may override its character with the new stable ID.
- A scene without an override continues using the existing project default.
- A missing/unready selected asset fails closed; it must not silently switch
  the scene to another character.
- Existing render, scheduling, TTS, and Facebook publication paths are out
  of scope and remain unchanged.

## Binary asset status
The uploaded 23.4 MB GLB has been inspected in this session. The GitHub
repository write interface used for this metadata change accepts text content
but does not provide a binary file upload operation. Therefore the catalog
entry is staged as `pending_binary_upload`; it is intentionally not marked
selectable until the exact GLB bytes are committed at the target asset path.

## Acceptance still required
1. Commit the exact uploaded GLB bytes to the target path.
2. Change the catalog entry to `asset_status: ready`.
3. Run structural GLB acceptance, browser GLTFLoader playback, skinned mesh
   deformation checks, and human visual review of all 12 clips.
4. Only then expose the character as selectable in production scenes.

MP4 rendering and Facebook auto-post are not part of this import task.
