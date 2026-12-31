"""Map Nassaurus dialogue manifests onto PromptVideo's existing Edge TTS setup.

This module resolves voice names and converts dialogue/timing data only. It does
not call Edge TTS, synthesize audio, or claim acoustic lip-sync.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Mapping
import json
import os


DEFAULT_MAPPING_PATH = Path(__file__).resolve().parents[1] / "config" / "voice_mapping.json"


class VoiceAdapterError(ValueError):
    """Raised when a voice or dialogue manifest cannot be mapped safely."""


def load_voice_mapping(path: str | Path = DEFAULT_MAPPING_PATH) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("provider") != "edge_tts":
        raise VoiceAdapterError("only the existing edge_tts provider is supported")
    if data.get("background_music") is not False:
        raise VoiceAdapterError("background music must remain disabled")
    characters = data.get("characters")
    if not isinstance(characters, dict) or not characters:
        raise VoiceAdapterError("voice mapping must contain characters")
    for character_id, item in characters.items():
        if not isinstance(item, dict) or not item.get("default_voice"):
            raise VoiceAdapterError(f"invalid voice mapping for {character_id}")
        if not item.get("promptvideo_speaker") or not item.get("voice_env"):
            raise VoiceAdapterError(f"incomplete voice mapping for {character_id}")
    return data


def resolve_voice(
    character_id: str,
    *,
    mapping: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> tuple[str, str]:
    """Return (PromptVideo speaker label, Edge TTS voice name)."""
    config = mapping or load_voice_mapping()
    env = os.environ if environ is None else environ
    item = config.get("characters", {}).get(str(character_id).upper())
    if item is None:
        raise VoiceAdapterError(f"unknown character voice mapping: {character_id}")
    voice = env.get(item["voice_env"])
    if not voice and item.get("fallback_env"):
        voice = env.get(item["fallback_env"])
    voice = voice or item["default_voice"]
    return item["promptvideo_speaker"], voice


def dialogue_manifest_to_turns(
    segments: list[dict[str, Any]],
    *,
    mapping: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> list[tuple[str, str, str]]:
    """Convert {character_id,text} segments to (speaker,text,voice) tuples."""
    if not isinstance(segments, list) or not segments:
        raise VoiceAdapterError("dialogue segments must be a non-empty list")
    turns = []
    for index, segment in enumerate(segments, start=1):
        if not isinstance(segment, dict):
            raise VoiceAdapterError(f"dialogue segment {index} must be an object")
        text = segment.get("text")
        character_id = segment.get("character_id")
        if not isinstance(text, str) or not text.strip():
            raise VoiceAdapterError(f"dialogue segment {index} has empty text")
        if not isinstance(character_id, str) or not character_id.strip():
            raise VoiceAdapterError(f"dialogue segment {index} has no character_id")
        speaker, voice = resolve_voice(character_id, mapping=mapping, environ=environ)
        turns.append((speaker, text.strip(), voice))
    return turns


def word_timing_to_viseme_events(
    word_timeline: list[dict[str, Any]],
    *,
    known_speakers: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Adapt real Edge TTS word boundaries to a neutral mouth-cue timeline.

    Cues are word-level activity windows, not phoneme recognition or true
    viseme classification. A downstream character rig may animate mouth-open
    during each cue, but must not label this as phoneme-accurate lip-sync.
    """
    if not isinstance(word_timeline, list):
        raise VoiceAdapterError("word_timeline must be a list")
    events = []
    for index, word in enumerate(word_timeline, start=1):
        if not isinstance(word, dict):
            raise VoiceAdapterError(f"word timing {index} must be an object")
        text = str(word.get("text", "")).strip()
        start, end = word.get("start"), word.get("end")
        speaker = str(word.get("speaker", "")).upper()
        if not text:
            continue
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            raise VoiceAdapterError(f"word timing {index} requires numeric start/end")
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise VoiceAdapterError(f"word timing {index} has invalid interval")
        if known_speakers is not None and speaker not in known_speakers:
            raise VoiceAdapterError(f"unknown speaker in word timing: {speaker}")
        events.append({
            "type": "word_activity",
            "start": float(start),
            "end": float(end),
            "speaker": speaker,
            "text": text,
            "source": "edge_tts_word_boundary",
            "viseme": None,
        })
    return sorted(events, key=lambda item: (item["start"], item["end"]))



def word_timing_to_lipsync_timeline(
    word_timeline: list[dict[str, Any]],
    *,
    known_speakers: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Convert Edge TTS word boundaries into Stage 6S runtime-ready viseme events.

    The returned event shape is directly consumable by
    createLipSyncRuntime(mesh, {timeline, mapping, speaker}). Viseme identity
    remains a grapheme-derived estimate; the timing windows are fitted within
    the measured Edge TTS word boundaries.
    """
    if not isinstance(word_timeline, (list, tuple)):
        raise VoiceAdapterError("word_timeline must be a list or tuple")
    from phoneme_lipsync import build_viseme_timeline_from_words

    normalized = []
    for index, word in enumerate(word_timeline, start=1):
        if not isinstance(word, dict):
            raise VoiceAdapterError(f"word timing {index} must be an object")
        speaker = str(word.get("speaker", "")).upper()
        if known_speakers is not None and speaker not in known_speakers:
            raise VoiceAdapterError(f"unknown speaker in word timing: {speaker}")
        normalized.append({**word, "speaker": speaker})
    try:
        cues = build_viseme_timeline_from_words(tuple(normalized))
    except (TypeError, ValueError) as exc:
        raise VoiceAdapterError(f"cannot build lip-sync timeline: {exc}") from exc
    return [
        {
            "symbol": cue["symbol"],
            "start": float(cue["start"]),
            "end": float(cue["end"]),
            "mouth_open": float(cue["mouth_open"]),
            "speaker": cue.get("speaker", ""),
            "word": cue.get("word", ""),
            "source": "edge_tts_word_boundary+grapheme_estimate",
        }
        for cue in cues
    ]


def build_voice_manifest(
    brief: dict[str, Any],
    *,
    mapping: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Build a serializable Edge TTS turn manifest from brief.dialogue."""
    dialogue = brief.get("dialogue")
    if not isinstance(dialogue, list) or not dialogue:
        raise VoiceAdapterError("production brief must contain a non-empty dialogue list")
    turns = dialogue_manifest_to_turns(dialogue, mapping=mapping, environ=environ)
    return {
        "provider": "edge_tts",
        "music": False,
        "turns": [
            {"speaker": speaker, "text": text, "voice": voice}
            for speaker, text, voice in turns
        ],
        "timing_source": "edge_tts_word_boundary",
        "lip_sync_accuracy": "word_activity_only",
    }
