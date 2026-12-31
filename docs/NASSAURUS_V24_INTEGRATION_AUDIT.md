# Nassaurus Studio Hybrid v24 — Integration Audit

Audit date: 2027-01-01
Repository: onedycuks-byte/promptvideo
Branch: main
Audited baseline commit: dae65f53aac4c911d2a483a05bb30e7f79a37b65
Nassaurus package: nassaurus-studio-hybrid-v24.skill
Package SHA-256: 0da0fc1783e7988ca0ed581a8ca535dde887284eefc1969d7dd6584a06a99cd2

## 1. Executive summary

The existing PromptVideo Auto pipeline is operational and must remain the production default. The repository already contains a meaningful 2D SVG character-animation system (rig, poses, acting, facial state, word-timed visemes, shot planning, SVG composition) and a working FFmpeg/Edge TTS output pipeline. It is not a blank renderer.

Nassaurus v24 is a separate procedural 3D/hybrid studio. Its package validators and preparation tools run, but its browser/Three.js renderer did not pass preflight or a real render in this audit environment. Therefore, v24 must not be enabled on scheduled production jobs.

Recommended strategy: preserve the current generator, script bank, TTS, MP4 validation and Facebook publisher; introduce an isolated Nassaurus package and a strict adapter/configuration boundary. Start with non-publishing preview jobs. Only promote a renderer mode after real MP4, audio, visual, and regression acceptance.

## 2. PromptVideo Auto audit

### Repository baseline

- Current main commit: dae65f53aac4c911d2a483a05bb30e7f79a37b65.
- Existing production workflow: .github/workflows/generate.yml.
- Existing validation workflow: .github/workflows/validate.yml.
- Existing animation test workflow: .github/workflows/animation-test-reel.yml.
- Script bank: data/knowledge_scripts.json.
- Generator: generate.py.
- Current render path: character_frame_renderer.py -> SVG frame sequence -> FFmpeg.
- Fallback: Pillow-based drawing path selected with USE_SVG_CHARACTER_RENDERER=0.
- Output contract: portrait 1080x1920, 24 FPS, H.264/AAC MP4.
- Audio: Edge TTS Bimo/Jaka dialogue; current main path maps dialogue as the sole audio stream, without a music bed.
- Word timing: Edge TTS WordBoundary events normalized by tts_word_timing.py.
- Subtitles: SRT sidecar retained in work/; designed captions are drawn into the visual frames.
- Validation: mp4_validation.py checks video/audio streams, H.264/AAC, dimensions, duration and reported A/V drift.

### Script bank and schedule

A direct parse of data/knowledge_scripts.json found 240 scripts, 240 unique IDs, 240 unique titles, and 12 categories. The generator selects four deterministic slots per WIB day. The workflow schedule is 00:00, 05:00, 09:00 and 13:00 UTC (07:00, 12:00, 16:00 and 20:00 WIB).

### Existing runtime modules

The repository already includes:
- Character data and assets: character_assets.py, build_character_assets.py, build_character_assets.py, character_composer.py, svg_renderer.py.
- Animation/acting: character_rig.py, character_animation.py, acting_engine.py, timeline_engine.py, cartoon_effects.py.
- Face and mouth: facial_animation.py, phoneme_lipsync.py.
- Camera: scene_director.py.
- Full frame composition: character_frame_renderer.py.
- TTS timing: tts_word_timing.py.
- MP4 validation: mp4_validation.py.
- Unit tests for the above systems and the 240-script bank.

The README is partly stale: it still describes a background music bed and a legacy pipeline narrative. The actual current generate.py path explicitly uses dialogue as the only audio stream. Documentation should be corrected separately without changing production behavior.

### Production verification

GitHub Actions Run #53000922430 on the audited baseline completed successfully. Its regression tests, render, MP4 validation, Facebook Reels publication, Facebook Page publication and artifact upload all concluded success. This is the production baseline to protect. API acceptance is not the same as independent public-visibility verification.

## 3. Nassaurus v24 audit

### Package integrity

- Archive contains 73 files: 24 Python scripts, 3 JavaScript files, 24 JSON files, one WAV fixture, documentation and references.
- ZIP integrity check passed.
- SHA-256 matches the v24 release audit record.
- scripts/release_audit.py --json: PASS, 31 checks.
- character_library.py validate: PASS (2 character profiles).
- asset_studio.py validate: PASS (2 profiles; 8 environment entries and 8 motion entries).
- prepare.py on assets/contoh_rian_ke_masjid.json: PASS (one character, three scenes, hybrid style).
- studio_check.py on prepared output: PASS, no errors or warnings; pre-render readiness only.

### Renderer preflight and actual render attempt

renderer_preflight.py returned DEPENDENCIES_MISSING:
- Node: available.
- npm: available.
- FFmpeg: available.
- Python Playwright: available.
- Local Three.js: missing.

A render-check attempt stopped with the explicit message to install three@0.160.0. No Nassaurus MP4 was produced in this audit. Chromium/Three.js end-to-end rendering, final audio output, real TTS, acoustic phoneme alignment, and model-specific GLB/GLTF rig/morph behavior remain unproven.

### Important capability boundaries

- Voice identity is metadata/configuration; it does not itself synthesize speech.
- Multi-voice tooling creates a voice/dialogue production manifest for an external TTS or recording workflow; it does not synthesize or align audio.
- Text-derived visemes are estimates, not acoustic phoneme recognition or forced alignment.
- The included four-second WAV is a silent fixture for validating an audio-file path, not a character voice recording.
- GLB/GLTF inspection/registration is not proof that arbitrary rigs, clips, morph targets or retargeting will work.
- Procedural actions, contacts and interactions have documented heuristics and supported subsets; they are not full motion capture or biomechanically accurate IK.

## 4. Compatibility matrix

| Nassaurus v24 module | PromptVideo counterpart | Compatibility / treatment |
|---|---|---|
| character_library.py | character_assets.py, character_composer.py | Adapter required; different character schema and IDs |
| asset_studio.py | build_character_assets.py, character_assets.py | Partial; current SVG assets are 2D and Bimo/Jaka-specific |
| action_director.py | acting_engine.py | Reuse concepts; map action/emotion vocabulary |
| animation_timeline.py | character_animation.py, timeline_engine.py | Partial; distinct timeline schemas and coordinate systems |
| motion_studio.py | character_rig.py, character_composer.py | Partial; 2D joint rig differs from 3D procedural motion |
| pose_studio.py | character_rig.py | Partial; pose mapping adapter required |
| hand_studio.py | SVG hand layers / rig | Partial; hand control schema differs |
| contact_studio.py | no complete equivalent | New capability; heuristic limits must be explicit |
| interaction_studio.py | acting_engine.py, timeline_engine.py | Partial; event mapping required |
| prop_studio.py | no complete equivalent | New capability in current production renderer |
| facial_animation.py | facial_animation.py, svg_renderer.py | Concepts reusable; map face controls and expression labels |
| lipsync_studio.py / voice_studio.py | phoneme_lipsync.py | Partial; both use estimated visemes, but different timing schemas |
| voice_identity_studio.py | Edge TTS voice environment settings | Adapter required; no automatic provider invocation from v24 |
| multi_voice_studio.py | make_dialogue() in generate.py | Partial; manifest must map to Edge TTS speaker segments |
| audio_sync_studio.py | tts_word_timing.py | Strong conceptual match; validate timing units and speaker IDs |
| camera_director.py / cinematic_director.py | scene_director.py | Partial; 3D camera values cannot be copied into 2D SVG camera values |
| engine.js / render.py | SVG/Pillow frame renderers | Incompatible runtimes; isolate as separate renderer |
| GLB/GLTF bridge | no equivalent in current renderer | Separate 3D path; optional and gated |
| FFmpeg output | FFmpeg output in generate.py | Reusable after renderer outputs numbered frames or a validated intermediate video |

## 5. Target architecture

Keep the current production path intact and introduce a separate orchestration boundary:

    generate.py
      -> pipeline_mode config (default: legacy)
      -> script_adapter (PromptVideo script -> neutral production brief)
      -> storyboard/scene manifest
      -> renderer adapter
           legacy    -> existing SVG/Pillow renderer
           nassaurus -> Nassaurus prepare/studio_check/render
           hybrid    -> Nassaurus visuals + existing Edge TTS/audio/MP4 validation
      -> common MP4 validation
      -> existing Facebook publisher (production workflow only)

Nassaurus should own creative scene description, character/world choices, action, expression, camera and visual composition. PromptVideo should continue owning script selection, daily slot/scheduler, Edge TTS unless a later tested voice provider is chosen, final media validation, artifact retention and Facebook publishing.

The first hybrid implementation should not attempt to merge two renderers at pixel level. It should let one renderer produce the visual track while the established PromptVideo audio and FFmpeg packaging contract remains in charge. Legacy remains the fallback and default.

## 6. Proposed files

### Add

- nassaurus/README.md — integration boundary and supported-feature truth table.
- nassaurus/config/pipeline.json — explicit mode selection; initial default is legacy.
- nassaurus/adapters/script_adapter.py — map one knowledge script to neutral production brief and Nassaurus schema.
- nassaurus/adapters/voice_adapter.py — map character/dialogue manifests to current Edge TTS voices and timing.
- nassaurus/adapters/renderer_adapter.py — invoke isolated Nassaurus renderer and validate expected frame/video outputs.
- nassaurus/core/schema.py — shared production brief/storyboard validation, if no existing neutral schema is suitable.
- tests/test_nassaurus_config.py.
- tests/test_nassaurus_script_adapter.py.
- tests/test_nassaurus_voice_adapter.py.
- tests/fixtures/nassaurus_single_character.json.
- tests/fixtures/nassaurus_two_character.json.
- tests/fixtures/nassaurus_narration_only.json.
- .github/workflows/nassaurus-preview.yml — manual, non-publishing renderer preview with dependency preflight and artifacts.
- docs/NASSAURUS_V24_INTEGRATION_AUDIT.md — this audit and integration plan.

### Change only after adapter tests pass

- generate.py — add a small mode dispatcher; do not rewrite script selection, dialogue creation, FFmpeg validation or publisher.
- requirements.txt — only if a measured, required Python dependency is missing.
- README.md — align documentation with the actual no-music production path and the new optional modes.
- .github/workflows/validate.yml — add isolated adapter checks if they remain fast and deterministic.

### Must not change in the integration stages

- data/knowledge_scripts.json contents or the 240-script rotation.
- Four production cron expressions.
- Facebook secrets, Page ID, token handling or upload protocol.
- Existing renderer fallback.
- Existing production workflow publication condition, until Nassaurus preview acceptance has been recorded.

## 7. Compatibility modes

- legacy: default and production-safe; current renderer and audio path only.
- nassaurus: experimental isolated Nassaurus render path; must fail closed if dependencies or output validation are missing.
- hybrid: Nassaurus visual path plus PromptVideo Edge TTS, subtitles/audio timing and FFmpeg packaging. This remains experimental until real MP4 acceptance.

The mode selector must never silently fall back from a requested Nassaurus render to legacy and then label the output as Nassaurus. Any fallback must be explicit in the render report. Scheduled production stays on legacy until all release gates pass.

## 8. Risks and constraints

1. Renderer dependency gap: GitHub Actions currently installs FFmpeg and Python requirements but does not install Three.js or prepare the Nassaurus browser renderer.
2. Runtime cost: full 3D rendering may exceed current 30-minute job timeout or reduce reliability of four daily jobs.
3. FPS mismatch: Nassaurus examples default to 30 FPS; PromptVideo production contract is 24 FPS. Adapter must normalize deliberately.
4. Audio mismatch: v24's sample WAV is silent and its voice tools do not invoke Edge TTS. Existing PromptVideo audio must remain authoritative initially.
5. Character mismatch: v24 sample character IDs (for example rian) and PromptVideo IDs (BIMO/JAKA) are different; never assume they can be interchanged.
6. Model licensing/size: GLB/GLTF assets may be large and need explicit provenance, licensing, and GitHub Actions storage decisions.
7. Quality is not covered by structural tests: visual composition, motion quality, face identity and lip-sync require real rendered samples and human review.
8. Facebook acceptance is downstream: do not publish experimental outputs until render and media validation are stable.
9. Documentation drift: README's background-music description does not match the current dialogue-only generator.

## 9. Test and release plan

### Stage 0 — audit (this commit)
- Record repository and package baseline, known capabilities, missing dependencies and release gates.
- No production code, workflow, script bank, secret or publisher changes.

### Stage 1 — isolated foundation
- Add config with default legacy and strict enum validation.
- Add neutral production brief and script adapter.
- Add schema/fixture tests for one character, two characters and narration-only.
- Verify all existing tests remain green.

### Stage 2 — voice and timing adapter
- Map character IDs and voice profiles to existing Edge TTS voices.
- Preserve actual Edge TTS WordBoundary timings.
- Test missing speaker, empty dialogue, timing and audio path behavior.
- No background music by default.

### Stage 3 — isolated renderer preflight
- Add a manual preview workflow only.
- Pin Three.js, Playwright/Chromium and other renderer dependencies.
- Run one-frame preview, then full 9:16 MP4 preview.
- Validate codec, dimensions, FPS, duration, A/V drift and playback.
- No Facebook publication.

### Stage 4 — three acceptance renders
- Single-character education scene.
- Two-character dialogue scene.
- Cinematic narration without characters.
- Inspect MP4s visually and audibly; record limitations and performance.

### Stage 5 — hybrid packaging
- Combine accepted Nassaurus visuals with PromptVideo dialogue/audio and common MP4 validation.
- Verify subtitle readability and sync.
- Legacy remains default.

### Stage 6 — controlled production canary
- Only after approval and all gates pass, run one manually triggered test without altering the daily scheduler.
- Compare render time, failures and output quality.
- Enable production mode only after explicit acceptance.

## 10. Rollback plan

- Keep each stage in its own commit.
- Keep pipeline mode defaulted to legacy.
- Keep the old renderer and publisher paths intact.
- If any adapter or experimental test fails, revert only the corresponding stage commit.
- Do not revert or rewrite the successful Facebook publisher fix commit dae65f53aac4c911d2a483a05bb30e7f79a37b65.
- Experimental preview workflow must not publish to Facebook.
- Production rollback is selecting legacy mode; no database migration or secret change is required.

## 11. Audit conclusion

PromptVideo has a solid 2D animated dialogue renderer and production automation. Nassaurus v24 has a broad creative/3D feature set and passing package validators, but its Three.js render-to-MP4 path remains unverified. The safe integration route is an isolated adapter and preview pipeline with legacy as the immutable default. No claim of production-ready Nassaurus rendering is justified until the three acceptance renders produce playable MP4s and pass technical plus human review.
