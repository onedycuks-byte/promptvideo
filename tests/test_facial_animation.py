import unittest

from facial_animation import build_facial_state


class FacialAnimationTests(unittest.TestCase):
    def test_face_state_is_deterministic(self):
        first = build_facial_state("BIMO", 1.25, "curious", True, "JAKA", 0.8, "Apa kabar?")
        second = build_facial_state("BIMO", 1.25, "curious", True, "JAKA", 0.8, "Apa kabar?")
        self.assertEqual(first, second)

    def test_blink_is_bounded_and_changes_eye_opening(self):
        values = [build_facial_state("BIMO", t)["eye_open"] for t in (3.47, 3.55, 3.62)]
        self.assertTrue(all(0.0 <= value <= 1.0 for value in values))
        self.assertLess(min(values), 1.0)

    def test_gaze_tracks_partner(self):
        state = build_facial_state("BIMO", 1.0, gaze_target="JAKA")
        self.assertGreater(state["gaze_x"], 0.5)
        self.assertGreater(state["head_turn"], 0.0)

    def test_speaker_mouth_moves_and_listener_mouth_stays_closed(self):
        speaker = build_facial_state("JAKA", 0.4, speaking=True, intensity=1.0)
        listener = build_facial_state("JAKA", 0.4, speaking=False)
        self.assertGreater(speaker["mouth_open"], 0.0)
        self.assertEqual(listener["mouth_open"], 0.0)

    def test_expression_changes_brows_and_mouth_shape(self):
        neutral = build_facial_state("BIMO", 1.0, "neutral", True)
        surprised = build_facial_state("BIMO", 1.0, "surprised", True)
        self.assertNotEqual(neutral["brow_raise"], surprised["brow_raise"])
        self.assertEqual(surprised["mouth_shape"], "wide")

    def test_viseme_override_controls_mouth_pose(self):
        override = {"mouth_shape": "round", "mouth_open": 0.42}
        state = build_facial_state("BIMO", 1.0, speaking=True, mouth_override=override)
        self.assertEqual(state["mouth_shape"], "round")
        self.assertAlmostEqual(state["mouth_open"], 0.42)

    def test_invalid_character_and_time_rejected(self):
        with self.assertRaises(KeyError):
            build_facial_state("OTHER", 0.0)
        with self.assertRaises(ValueError):
            build_facial_state("BIMO", -0.1)


if __name__ == "__main__":
    unittest.main()
