import unittest

from acting_engine import acting_at, build_acting_plan, classify_intent


DIALOGUE = (
    (0.0, 2.0, "BIMO", "Bagaimana memulainya?"),
    (2.0, 5.5, "JAKA", "Mulailah dari langkah kecil."),
    (5.5, 7.0, "BIMO", "Wah, serius?"),
    (7.0, 9.0, "JAKA", "Semangat, jangan menyerah!"),
)


class ActingEngineTests(unittest.TestCase):
    def test_classifies_indonesian_intents(self):
        self.assertEqual(classify_intent("Wkwk lucu sekali"), "laughing")
        self.assertEqual(classify_intent("Aku merasa sedih"), "sad")
        self.assertEqual(classify_intent("Wah, serius?"), "surprised")
        self.assertEqual(classify_intent("Semangat, kamu bisa!"), "encouraging")
        self.assertEqual(classify_intent("Jangan\n\tmenyerah, tetap berusaha!"), "encouraging")

    def test_builds_speaker_and_listener_performance(self):
        plan = build_acting_plan(DIALOGUE)
        self.assertEqual(len(plan), 4)
        first = plan[0]
        self.assertEqual(first["intent"], "questioning")
        self.assertEqual(first["states"]["BIMO"].gesture, "question_palm")
        self.assertEqual(first["states"]["JAKA"].gaze_target, "BIMO")
        self.assertFalse(first["states"]["JAKA"].speaking)

    def test_acting_intensity_eases_at_turn_edges(self):
        plan = build_acting_plan(DIALOGUE)
        at_start = acting_at(plan, 0.0)
        in_middle = acting_at(plan, 1.0)
        self.assertEqual(at_start["BIMO"].intensity, 0.0)
        self.assertGreater(in_middle["BIMO"].intensity, 0.5)
        self.assertLessEqual(in_middle["BIMO"].intensity, 1.0)

    def test_pause_returns_idle_states(self):
        states = acting_at(build_acting_plan(DIALOGUE), 9.5)
        self.assertEqual(states["BIMO"].gesture, "idle")
        self.assertFalse(states["JAKA"].speaking)

    def test_rejects_invalid_timeline_and_transition(self):
        with self.assertRaises(ValueError):
            build_acting_plan(((1, 0, "BIMO", "bad"),))
        with self.assertRaises(ValueError):
            acting_at((), 1.0, transition_seconds=-1)


if __name__ == "__main__":
    unittest.main()
