"""Stage 2 tests for voice mapping and Edge TTS timing adaptation."""
import json
import unittest
from pathlib import Path

from tts_word_timing import TICKS_PER_SECOND, normalize_word_boundaries

from nassaurus.adapters.voice_adapter import (
    VoiceAdapterError,
    build_voice_manifest,
    dialogue_manifest_to_turns,
    load_voice_mapping,
    resolve_voice,
    word_timing_to_viseme_events,
    word_timing_to_lipsync_timeline,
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

    def test_jaka_keeps_existing_default_if_specific_missing(self):
        self.assertEqual(resolve_voice("JAKA", mapping=self.mapping,
                                       environ={"TTS_VOICE": "id-ID-Generic"}),
                         ("JAKA", "id-ID-GadisNeural"))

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

    def test_edge_word_timing_builds_runtime_ready_viseme_events(self):
        events = word_timing_to_lipsync_timeline([
            {"text": "Bapa", "start": 2.0, "end": 2.8, "speaker": "BIMO"},
            {"text": "makan", "start": 3.0, "end": 3.7, "speaker": "JAKA"},
        ], known_speakers={"BIMO", "JAKA"})
        self.assertGreater(len(events), 5)
        self.assertEqual(events[0]["symbol"], "MBP")
        self.assertAlmostEqual(events[0]["start"], 2.0)
        self.assertAlmostEqual(events[-1]["end"], 3.7)
        self.assertEqual(events[0]["speaker"], "BIMO")
        self.assertEqual(events[-1]["speaker"], "JAKA")
        self.assertIn("mouth_open", events[0])
        self.assertEqual(events[0]["source"], "edge_tts_word_boundary+grapheme_estimate")

    def test_raw_edge_tts_boundaries_flow_into_runtime_viseme_contract(self):
        words = normalize_word_boundaries([
            {"type": "WordBoundary", "text": "Bimo", "offset": 2 * TICKS_PER_SECOND,
             "duration": TICKS_PER_SECOND // 2},
            {"type": "WordBoundary", "text": "makan", "offset": 3 * TICKS_PER_SECOND,
             "duration": TICKS_PER_SECOND // 2},
        ], segment_duration=4.0, speaker="BIMO")
        events = word_timing_to_lipsync_timeline(words, known_speakers={"BIMO"})
        self.assertGreater(len(events), 3)
        self.assertAlmostEqual(events[0]["start"], 2.0)
        self.assertAlmostEqual(events[-1]["end"], 3.5)
        self.assertTrue(all(item["speaker"] == "BIMO" for item in events))
        self.assertTrue(all({"symbol", "start", "end", "mouth_open"} <= set(item) for item in events))

    def test_runtime_timeline_preserves_real_word_gaps(self):
        events = word_timing_to_lipsync_timeline([
            {"text": "Halo", "start": 0.2, "end": 0.5, "speaker": "BIMO"},
            {"text": "Dunia", "start": 0.9, "end": 1.4, "speaker": "BIMO"},
        ])
        self.assertAlmostEqual(events[0]["start"], 0.2)
        self.assertAlmostEqual(events[-1]["end"], 1.4)
        self.assertTrue(all(item["end"] <= 0.5 or item["start"] >= 0.9 for item in events))

    def test_runtime_timeline_rejects_unknown_speaker_and_invalid_interval(self):
        with self.assertRaises(VoiceAdapterError):
            word_timing_to_lipsync_timeline([
                {"text": "Halo", "start": 0.0, "end": 0.4, "speaker": "UNKNOWN"}
            ], known_speakers={"BIMO", "JAKA"})
        with self.assertRaises(VoiceAdapterError):
            word_timing_to_lipsync_timeline([
                {"text": "Halo", "start": 0.5, "end": 0.4, "speaker": "BIMO"}
            ])

    def test_invalid_word_interval_is_rejected(self):
        with self.assertRaises(VoiceAdapterError):
            word_timing_to_viseme_events([
                {"text": "Salah", "start": 1.0, "end": 0.5, "speaker": "BIMO"}
            ])


if __name__ == "__main__":
    unittest.main()
