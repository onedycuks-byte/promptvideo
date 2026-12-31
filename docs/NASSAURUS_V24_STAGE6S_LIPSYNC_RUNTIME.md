# Stage 6S — Absolute-Time Lip-Sync Morph Runtime

## Purpose

Connect the existing Edge TTS word-boundary and grapheme-derived viseme timeline to actual Three.js morph target influences. The new adapter consumes the existing normalized viseme events; it does not synthesize audio or claim acoustic phoneme recognition.

## Runtime contract

`nassaurus/renderer/lipsync_runtime_adapter.js` exposes `createLipSyncRuntime(mesh, { timeline, mapping, speaker })`. Each event uses absolute `start`/`end` seconds, a viseme `symbol`, normalized `mouth_open`, and optional `speaker`. The mapping resolves each viseme symbol to named glTF morph targets. Numeric values scale the event's mouth_open amount; descriptors such as `{ mode: "absolute", value: 1 }` set a target directly (useful for closed-lip poses such as MBP).

Calling `applyAt(timeSeconds)` deterministically clears previously controlled morphs, applies the active event, respects speaker filtering and word gaps, and returns the active symbol. `dispose()` resets controlled influences and closes the runtime.

## Validation

Seven Node.js tests cover vowel morph weights, consonant closure, gaps, speaker filtering, target reset, malformed data, and disposal. Run:

```bash
node --test tests/js/lipsync_runtime_adapter.test.js
```

## Limitations

The upstream viseme events remain grapheme-based estimates fitted to Edge TTS word-boundary intervals. This is not acoustic phoneme extraction, forced alignment, or a proof of natural lip-sync. A production facial GLB must expose compatible morph targets, and audio/video playback must use the same absolute timeline clock. No production TTS, FFmpeg, scheduler, publisher, or auto-post code is modified.
