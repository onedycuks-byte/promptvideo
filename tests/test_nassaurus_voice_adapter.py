"""Stage 2 tests for voice mapping and Edge TTS timing adaptation."""
import json
import unittest
from pathlib import Path

from nassaurus.adapters.voice_adapter import (
    VoiceAdapterError,
    build_voice_manifest,
    dialogue_manifest_to_turns,
    load_voice_mapping,
    resolve_voice,
    word_timing_to_viseme_events,
)

ROOT = Path(__file__).resolve().parents[1]


class VoiceMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = load_voice_mapping(ROOT / "nassaurus/config/voice_mapping.json")

    def test_default_bimo_and_jaka_voice_mapping(self):
        self.assertEqual(resolve_voice("BIMO", mapping=self.mapping, environ={}),
                         ("BIMO", "id-ID-ArdiNeural"))
        self.assertEqual(resolve_voice("JAKA", mapping=self.mapping, environ={}),
                         ("JAKA", "id-ID-GadisNeural"))

    def test_environment_overrides_keep_existing_names(self):
        env = {"TTS_VOICE_BIMO": "id-ID-VoiceA", "TTS_VOICE": "id-ID-Generic",
               "TTS_VOICE_JAKA": "id-ID-VoiceB"}
        self.assertEqual(resolve_voice("BIMO", mapping=self.mapping, environ=env),
                         ("BIMO", "id-ID-VoiceA"))
        self.assertEqual(resolve_voice("JAKA", mapping=self.mapping, environ=env),
                         ("JAKA", "id-ID-VoiceB"))

    def test_jaka_uses_existing_generic_fallback_if_specific_missing(self):
        self.assertEqual(resolve_voice("JAKA", mapping=self.mapping,
                                       environ={"TTS_VOICE": "id-ID-Generic"}),
                         ("JAKA", "id-ID-Generic"))

    def test_unknown_character_is_rejected(self):
        with self.assertRaises(VoiceAdapterError):
            resolve_voice("UNKNOWN", mapping=self.mapping, environ={})

    def test_dialogue_segments_map_to_existing_tts_turn_shape(self):
        turns = dialogue_manifest_to_turns([
            {"character_id": "BIMO", "text": "Halo"},
            {"character_id": "JAKA", "text": "Apa kabar?"}
        ], mapping=self.mapping, environ={})
        self.assertEqual(turns, [
            ("BIMO", "Halo", "id-ID-ArdiNeural"),
            ("JAKA", "Apa kabar?", "id-ID-GadisNeural")
        ])

    def test_empty_dialogue_is_rejected(self):
        with self.assertRaises(VoiceAdapterError):
            dialogue_manifest_to_turns([], mapping=self.mapping, environ={})

    def test_build_voice_manifest_marks_word_activity_not_phoneme_lipsync(self):
        manifest = build_voice_manifest({
            "dialogue": [{"character_id": "BIMO", "text": "Belajar"}]
        }, mapping=self.mapping, environ={})
        self.assertEqual(manifest["provider"], "edge_tts")
        self.assertFalse(manifest["music"])
        self.assertEqual(manifest["lip_sync_accuracy"], "word_activity_only")

    def test_word_timing_converts_to_neutral_mouth_activity(self):
        events = word_timing_to_viseme_events([
            {"text": "Halo", "start": 0.2, "end": 0.5, "speaker": "BIMO"}
        ], known_speakers={"BIMO", "JAKA"})
        self.assertEqual(events[0]["type"], "word_activity")
        self.assertIsNone(events[0]["viseme"])
        self.assertEqual(events[0]["source"], "edge_tts_word_boundary")

    def test_invalid_word_interval_is_rejected(self):
        with self.assertRaises(VoiceAdapterError):
            word_timing_to_viseme_events([
                {"text": "Salah", "start": 1.0, "end": 0.5, "speaker": "BIMO"}
            ])


if __name__ == "__main__":
    unittest.main()
