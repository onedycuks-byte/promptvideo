import unittest

from scene_director import build_shot_plan, camera_at, shot_at, validate_shot_plan


DIALOGUE = (
    (0.0, 2.0, "BIMO", "Bagaimana memulainya?"),
    (2.0, 5.5, "JAKA", "Mulailah dari langkah kecil."),
    (5.5, 7.0, "BIMO", "Jadi jangan menyerah?"),
    (7.0, 9.0, "JAKA", "Betul, teruslah mencoba."),
)


class SceneDirectorTests(unittest.TestCase):
    def test_builds_valid_shots_for_each_turn(self):
        shots = build_shot_plan(DIALOGUE)
        self.assertEqual(len(shots), len(DIALOGUE))
        self.assertEqual(validate_shot_plan(shots), ())
        self.assertEqual(shots[0].kind, "two_shot")
        self.assertEqual(shots[1].kind, "speaker_closeup")
        self.assertEqual(shots[2].kind, "reaction")
        self.assertEqual(shots[-1].focus, "BOTH")

    def test_shot_lookup_and_gaps(self):
        shots = build_shot_plan(DIALOGUE)
        self.assertEqual(shot_at(shots, 2.5).focus, "JAKA")
        self.assertIsNone(shot_at(shots, 9.5))

    def test_camera_returns_smooth_transition_values(self):
        shots = build_shot_plan(DIALOGUE)
        state = camera_at(shots, 4.9)
        self.assertGreaterEqual(state["scale"], 1.0)
        self.assertLessEqual(state["transition_progress"], 1.0)

    def test_closeup_camera_offsets_center_the_selected_character(self):
        bimo_dialogue = (
            (0.0, 1.0, "JAKA", "Pembuka"),
            (1.0, 2.0, "BIMO", "Giliran Bimo"),
            (2.0, 3.0, "JAKA", "Reaksi"),
            (3.0, 4.0, "BIMO", "Penutup"),
        )
        jaka_dialogue = (
            (0.0, 1.0, "BIMO", "Pembuka"),
            (1.0, 2.0, "JAKA", "Giliran Jaka"),
            (2.0, 3.0, "BIMO", "Reaksi"),
            (3.0, 4.0, "JAKA", "Penutup"),
        )
        bimo = camera_at(build_shot_plan(bimo_dialogue), 1.5)
        jaka = camera_at(build_shot_plan(jaka_dialogue), 1.5)
        self.assertGreater(bimo["x"], 0.0)
        self.assertLess(jaka["x"], 0.0)

    def test_camera_crossfades_character_visibility_during_shot_transition(self):
        state = camera_at(build_shot_plan(DIALOGUE), 1.9)
        self.assertGreater(state["visibility"]["BIMO"], 0.0)
        self.assertGreater(state["visibility"]["JAKA"], 0.0)
        self.assertLessEqual(state["visibility"]["BIMO"], 1.0)
        self.assertLessEqual(state["visibility"]["JAKA"], 1.0)

    def test_invalid_timeline_rejected(self):
        with self.assertRaises(ValueError):
            build_shot_plan(((2, 1, "BIMO", "bad"),))


if __name__ == "__main__":
    unittest.main()
