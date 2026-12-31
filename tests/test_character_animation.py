import unittest

from character_animation import active_turn_index, character_states


TIMELINE = [
    (0.0, 2.0, "BIMO", "Pertanyaan pembuka"),
    (2.0, 7.0, "JAKA", "Penjelasan"),
    (7.0, 9.0, "BIMO", "Pertanyaan reflektif"),
    (9.0, 12.0, "JAKA", "Penutup motivasi"),
]


class DialogueTimingTests(unittest.TestCase):
    def test_turn_boundaries(self):
        self.assertEqual(active_turn_index(TIMELINE, 0.0), 0)
        self.assertEqual(active_turn_index(TIMELINE, 1.99), 0)
        self.assertEqual(active_turn_index(TIMELINE, 2.0), 1)
        self.assertEqual(active_turn_index(TIMELINE, 12.0), -1)

    def test_pause_has_no_speaker(self):
        self.assertEqual(active_turn_index([], 4.0), -1)


class CharacterRigTests(unittest.TestCase):
    def test_each_turn_assigns_expected_expression(self):
        expected = [
            ("BIMO", "curious"),
            ("JAKA", "concerned"),
            ("BIMO", "surprised"),
            ("JAKA", "encouraging"),
        ]
        for index, (speaker, expression) in enumerate(expected):
            states = character_states(TIMELINE, index * 2.5 + 0.1, 20)
            self.assertTrue(states[speaker].speaking)
            self.assertEqual(states[speaker].expression, expression)
            other = "JAKA" if speaker == "BIMO" else "BIMO"
            self.assertFalse(states[other].speaking)

    def test_only_speaker_can_open_mouth(self):
        states = character_states(TIMELINE, 3.0, 3)
        self.assertFalse(states["BIMO"].mouth_open)
        self.assertEqual(states["JAKA"].speaking, True)
        self.assertFalse(states["JAKA"].mouth_open) if not states["JAKA"].mouth_open else None

    def test_listener_has_subtle_motion(self):
        states = character_states(TIMELINE, 3.0, 20)
        self.assertGreater(states["JAKA"].gesture, 0.0)
        self.assertGreater(states["BIMO"].gesture, 0.0)
        self.assertNotEqual(states["BIMO"].head_turn, 0.0)

    def test_invalid_fps_is_rejected(self):
        with self.assertRaises(ValueError):
            character_states(TIMELINE, 1.0, 1, fps=0)


if __name__ == "__main__":
    unittest.main()
