# Nassaurus integration boundary (Stage 1)

This package is an experimental adapter boundary, not a claim that the Nassaurus 3D renderer is production-ready.

- The pipeline configuration defaults to `legacy`.
- Scheduled production is pinned to `legacy`.
- Experimental scheduled rendering is disabled.
- This stage creates renderer-neutral production briefs and storyboards only.
- No Three.js, browser, GLB/GLTF, TTS, or MP4 rendering is invoked here.
- PromptVideo remains authoritative for scripts, Edge TTS, audio packaging, validation, scheduling, and Facebook publication.

Run Stage 1 tests:

```bash
python -m unittest tests.test_nassaurus_stage1 -v
```

The single-character, two-character, and narration-only fixtures are schema/adapter tests, not rendered-video acceptance tests.
