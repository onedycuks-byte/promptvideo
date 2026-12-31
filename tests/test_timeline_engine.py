import unittest

from timeline_engine import frame_at, timeline_duration, validate_timeline


DIALOGUE = (
    (0.0, 2.0, "BIMO", "Bagaimana memulainya?"),
    (2.0, 5.5, "JAKA", "Mulailah dari langkah kecil."),
    (5.5, 7.0, "BIMO", "Jadi jangan menyerah?"),
    (7.0, 9.0, "JAKA", "Betul, teruslah mencoba."),
)


class TimelineEngineTests(unittest.TestCase):
    def test_validates_and_measures_dialogue(self):
        self.assertEqual(validate_timeline(DIALOGUE), ())
        self.assertEqual(timeline_duration(DIALOGUE), 9.0)

    def test_rejects_overlap_unknown_speaker_and_empty_text(self):
        invalid = (
            (0, 2, "BIMO", "Hai"),
            (1, 3, "OTHER", "Halo"),
            (3, 4, "JAKA", " "),
        )
        errors = validate_timeline(invalid)
        self.assertTrue(any("overlaps" in error for error in errors))
        self.assertTrue(any("unknown speaker" in error for error in errors))
        self.assertTrue(any("empty" in error for error in errors))

    def test_frame_composes_both_characters(self):
        frame = frame_at(DIALOGUE, 2.5)
        self.assertEqual(frame.frame_number, 30)
        self.assertEqual(set(frame.characters), {"BIMO", "JAKA"})
        self.assertTrue(frame.characters["JAKA"]["animation"].speaking)
        self.assertIn("head", frame.characters["BIMO"]["composition"]["parts"])
        self.assertEqual(frame.characters["JAKA"]["acting"].gesture, "hand_sweep")
        self.assertEqual(frame.characters["JAKA"]["composition"]["pose"], "explaining")
        self.assertAlmostEqual(
            frame.characters["JAKA"]["composition"]["motion_intensity"],
            frame.characters["JAKA"]["acting"].intensity,
        )
        self.assertIn("eye_open", frame.characters["JAKA"]["facial"])
        self.assertEqual(frame.characters["JAKA"]["composition"]["face"]["mouth_shape"], frame.characters["JAKA"]["facial"]["mouth_shape"])
        self.assertGreater(frame.characters["JAKA"]["facial"]["mouth_open"], 0.0)
        self.assertIsNotNone(frame.characters["JAKA"]["viseme"])
        self.assertEqual(frame.characters["JAKA"]["facial"]["mouth_shape"], frame.characters["JAKA"]["viseme"]["mouth_shape"])
        self.assertIsNone(frame.characters["BIMO"]["viseme"])

    def test_dialogue_gesture_is_applied_to_character_rig(self):
        frame = frame_at(DIALOGUE, 2.5)
        jaka = frame.characters["JAKA"]
        self.assertEqual(jaka["acting"].gesture, "hand_sweep")
        self.assertEqual(jaka["composition"]["gesture"], "hand_sweep")
        self.assertNotEqual(
            jaka["composition"]["parts"]["left_upper_arm"]["transform"],
            frame_at(DIALOGUE, 9.5).characters["JAKA"]["composition"]["parts"]["left_upper_arm"]["transform"],
        )

    def test_pause_keeps_both_characters_non_speaking(self):
        frame = frame_at(DIALOGUE, 9.5)
        self.assertFalse(frame.characters["BIMO"]["animation"].speaking)
        self.assertFalse(frame.characters["JAKA"]["animation"].speaking)
        self.assertEqual(frame.characters["BIMO"]["acting"].gesture, "idle")

    def test_invalid_fps_and_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            frame_at(DIALOGUE, 1, fps=0)
        with self.assertRaises(ValueError):
            frame_at(DIALOGUE, -1)


    def test_frame_uses_absolute_tts_word_timing_when_provided(self):
        words = (
            {"text": "Mulai", "start": 2.1, "end": 2.6, "speaker": "JAKA"},
            {"text": "kecil", "start": 3.0, "end": 3.5, "speaker": "JAKA"},
        )
        speaking = frame_at(DIALOGUE, 2.2, word_timeline=words)
        pause = frame_at(DIALOGUE, 2.8, word_timeline=words)
        self.assertEqual(speaking.characters["JAKA"]["viseme"]["word"], "Mulai")
        self.assertEqual(pause.characters["JAKA"]["viseme"]["mouth_shape"], "closed")
        self.assertEqual(pause.characters["JAKA"]["viseme"]["mouth_open"], 0.0)
        self.assertIsNone(speaking.characters["BIMO"]["viseme"])


if __name__ == "__main__":
    unittest.main()
