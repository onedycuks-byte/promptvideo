# Nassaurus v24 integration — Stage 2 voice and timing adapter

Stage 2 adds a declarative mapping from Nassaurus character IDs to the voice labels already used by PromptVideo's Edge TTS pipeline.

## Mapping

- BIMO -> TTS_VOICE_BIMO -> TTS_VOICE fallback -> id-ID-ArdiNeural.
- JAKA -> TTS_VOICE_JAKA -> id-ID-GadisNeural.
- NARRATOR -> TTS_VOICE_NARRATOR -> TTS_VOICE fallback -> id-ID-ArdiNeural.

Environment variables are read at runtime and are not written to logs or serialized into the config. Voice names are provider identifiers, not credentials.

## Timing

PromptVideo's existing tts_word_timing.py converts Edge TTS WordBoundary ticks into seconds. The adapter can map those real word windows to neutral word-activity cues for a character rig.

These cues are NOT phoneme recognition, forced alignment, or phoneme-accurate visemes. The adapter sets viseme=null and labels the accuracy as word_activity_only. A downstream renderer may animate a generic mouth-open state during a word window, but must not claim phoneme-level lip-sync.

## Explicit non-goals

- No Edge TTS network calls are made by the adapter.
- No change to generate.py or make_dialogue().
- No audio mixing or background music.
- No renderer invocation.
- No scheduled production changes.
- PromptVideo remains the audio owner and production voice provider.

## Tests

Run:

```bash
python -m unittest tests.test_nassaurus_stage1 tests.test_nassaurus_voice_adapter -v
```

The tests validate configuration, character-to-voice mapping, dialogue manifest conversion, and word-timing adaptation only.
