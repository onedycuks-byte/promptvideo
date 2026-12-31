# Nassaurus v24 — Stage 6U: Edge TTS Timing to Runtime Lip-Sync Bridge

## Purpose
Connect the existing PromptVideo Edge TTS word-boundary timeline and Indonesian grapheme-based viseme planner to the Stage 6S browser runtime event contract.

## Implementation
`nassaurus/adapters/voice_adapter.py` now exposes `word_timing_to_lipsync_timeline()`. It takes normalized Edge TTS word timing dictionaries and returns events with:
- `symbol`, `start`, `end`, `mouth_open`
- `speaker`, `word`, and explicit `source` provenance.

The output shape is directly consumable by the Stage 6S `createLipSyncRuntime(mesh, { timeline, mapping, speaker })` adapter. Each grapheme-derived cue is fitted inside its measured word interval; word gaps and speaker labels are preserved. Unknown speakers and invalid intervals fail closed.

## Validation
Three additional unit tests verify runtime event shape, timing bounds, preservation of gaps, speaker separation, and invalid input rejection. The existing full Python test discovery in `.github/workflows/validate.yml` runs these tests.

## Accuracy and limitations
Edge TTS word boundaries provide measured word timing, not phoneme timing. Viseme symbols are still estimated from Indonesian graphemes and spread within each word interval. This bridge is not acoustic phoneme recognition, forced alignment, or proof of perceptually accurate lip-sync. A production character GLB still needs a verified morph-target mapping and playback against the same audio clock.

No production TTS synthesis, audio mixing, FFmpeg render, scheduler, publisher, secrets, or Facebook auto-post behavior is changed.
