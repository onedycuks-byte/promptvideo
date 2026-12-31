# Nassaurus v24 — Additive Character Import

## Decision
The user-selected rigged GLB is an additional character in the existing
PromptVideo Auto / Nassaurus Studio v24 project. It must not replace, rename,
or delete any existing character, scene assignment, or default character.
The catalog display name remains **Nassaurus Rigged — Additional Character**.

## Source asset inspection
The uploaded GLB is glTF 2.0 and declares:
- 1 mesh, 1 skin, 24 joints, and 26 nodes.
- 12 animation clips: Idle, Walk, Run, Jump, Wave, Dance, Punch, Kick,
  Crouch idle, Victory, Zombie walk, and Fall down.
- 1 material, 3 textures, and 3 images.
- No morph targets and no dedicated tail or jaw joint.

Animation durations recorded from the clip input accessors:
Idle 3.0s; Walk 1.0s; Run 0.66s; Jump 1.2s; Wave 1.6s; Dance 2.0s;
Punch 0.9s; Kick 1.1s; Crouch idle 2.0s; Victory 1.4s;
Zombie walk 1.8s; Fall down 1.6s.

## Repository asset
- Stable ID: `nassaurus_rigged_v1`.
- Original filename retained: `e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb`.
- Repository path: `characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb`.
- Repository tree confirms the file exists and is 23,366,180 bytes.
- Expected SHA-256: `5a6d7c5b84e8432b3e99c0944b95fb9153383f5fc77349a5ea7ee983ad637e03`.

## Integration contract
- The catalog is additive; the existing project default remains authoritative.
- A scene may override its character with the new stable ID.
- A scene without an override continues using the existing project default.
- A missing/unready selected asset fails closed; it must not silently switch
  the scene to another character.
- Existing render, scheduling, TTS, and Facebook publication paths are out
  of scope and remain unchanged.

## Validation status
The catalog entry is `pending_binary_validation`. GitHub Actions is checking
the repository binary's exact size and SHA-256, then loading this same GLB in
Chromium through Three.js GLTFLoader and exercising all 12 clips with
AnimationMixer. The structural GLB inspection passed earlier, but the browser
acceptance result is not yet confirmed. Human visual review of all 12 clips
remains a separate acceptance step.

MP4 rendering and Facebook auto-post are not part of this import task.
