# Nassaurus v24 Stage 5 — visual QA and camera/framing improvements

## Why this stage exists

The first full-engine MP4 passed the technical render check (H.264, 1080x1920,
30 fps, 9 seconds, no audio). A manual review of representative frames at
approximately 1s, 4s, and 7s found visible composition issues:

- Characters are clipped by the left/right frame edges in more than one shot.
- Character scale and camera distance vary noticeably between shots.
- The shot sequence reads as separate compositions rather than a continuous
  scene; transitions and screen direction need deliberate treatment.
- The bottom subtitle panel is present, but its safe-area and visual balance
  need checking against the actual spoken line length.

These are visual-review findings, not automated measurements. Do not describe
the current render as production-ready.

## Stage 5A — technical quality gate

Add `nassaurus/qa/visual_quality_gate.py` as an offline gate for experimental
MP4s. It checks one H.264 video stream, target resolution and frame rate,
duration, audio policy, and complete FFmpeg decoding. It does not claim to
measure acting quality, lip-sync, framing, or story continuity.

Command:

```bash
python nassaurus/qa/visual_quality_gate.py artifacts/nassaurus-v24-full-engine.mp4
```

Silent renderer previews must not contain an audio stream. When a later
dialogue-mux stage is introduced, that stage must explicitly opt into audio
validation and separately verify AAC/sample rate/duration alignment.

## Stage 5B — camera and character framing

Implement changes in an adapter/fixture layer first; avoid editing the vendored
original engine until each behavior has a reproducible fixture.

1. Define portrait safe zones: keep faces and essential body parts inside the
   central 80% width; keep title/subtitle overlays clear of faces and hands.
2. Add per-shot framing metadata: shot size, subject anchor, headroom,
   look-room, camera target, and minimum/maximum character screen height.
3. Establish continuity rules: preserve screen direction, eye-line, relative
   scale, and character identity across adjacent shots unless a motivated cut
   is specified.
4. Add a two-character dialogue fixture with explicit speaker focus and
   reaction coverage; avoid placing a speaking character partially outside
   the frame.
5. Add a camera motion fixture with eased movement and a stable end pose.
6. Capture contact sheets at the start/middle/end of every scene for human
   review. Store those sheets as CI artifacts.

## Stage 5C — animation and performance

- Replace generic repeated movement with action-specific anticipation, main
  action, follow-through, and settle phases.
- Keep feet grounded during standing/walking; test for foot sliding and
  floating props.
- Add expression states (neutral, speaking, listening, happy, concerned) and
  ensure transitions are eased rather than switched abruptly.
- Verify mouth movement against the actual Edge TTS timing. The current
  silent renderer cannot prove lip-sync.
- Add a continuity test for character clothing, face, scale, and prop ownership
  across scene boundaries.

## Acceptance gates before Facebook automation

1. At least three representative scripts: one character, two characters, and
   action/prop interaction.
2. Automated stream/decode checks pass for every MP4.
3. No obvious clipping, black frames, broken geometry, floating props, or
   unexplained camera jumps in human review.
4. Dialogue is audible and aligned; no music/ambience bed is introduced.
5. Captions are readable on a phone and remain inside platform-safe margins.
6. The user reviews and approves the sample videos.
7. Only after those gates may a separate proposal connect the experimental
   renderer to the production pipeline. Existing legacy rendering and
   Facebook publishing remain unchanged until explicit approval.

## Scope protection

This stage must not modify the production scheduler, script bank, Facebook
credentials/Page ID/token handling, publishing endpoint, or default renderer.
