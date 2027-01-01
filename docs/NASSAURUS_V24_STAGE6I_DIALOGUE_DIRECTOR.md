# Nassaurus Studio v17 — Dialogue & Lip-Sync Director

## Purpose
Renderer-neutral dialogue timing, speaker turns, silence gaps, voice metadata,
and viseme cue planning. It does not synthesize audio or infer phonemes.

## Features
- Timed utterances with actor/speaker, text, language and delivery.
- Speaker overlap validation; different speakers may overlap intentionally.
- Sampling of active speaker and silence intervals.
- Optional authored viseme segments with bounds/order validation.
- Voice cue export and lip-sync cue export.
- Coarse fallback mouth cue when no authored visemes exist.

## Limits
No TTS, audio file generation, phoneme recognition, automatic viseme extraction,
or real jaw/facial animation. The fallback cue is only a coarse speech-active
signal. The added GLB has no jaw joint or facial morph targets, so these cues
need a compatible facial rig and renderer adapter to become visible.

## API
- compile_dialogue_plan(plan)
- sample_dialogue(compiled, time_seconds)
- to_lipsync_cues(compiled, fallback_viseme="etc")
- to_voice_cues(compiled)

## Test
python -m unittest tests.test_nassaurus_dialogue_director -v
