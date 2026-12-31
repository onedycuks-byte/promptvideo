import math
import unittest

from cartoon_effects import cartoon_effect_state, squash_stretch_at, camera_shake_at


class CartoonEffectsTests(unittest.TestCase):
    def test_walking_has_subtle_squash_and_stretch(self):
        compressed = squash_stretch_at(0.25, "walking", 1.0)
        neutral = squash_stretch_at(0.0, "idle", 0.0)
        self.assertGreater(compressed[0], 1.0)
        self.assertLess(compressed[1], 1.0)
        self.assertEqual(neutral, (1.0, 1.0))

    def test_idle_breathing_is_subtle_and_deterministic(self):
        first = squash_stretch_at(0.4, "idle", 0.7)
        self.assertEqual(first, squash_stretch_at(0.4, "idle", 0.7))
        self.assertLess(abs(first[0] - 1.0), 0.02)
        self.assertLess(abs(first[1] - 1.0), 0.02)

    def test_walking_emits_speed_lines_and_periodic_dust(self):
        state = cartoon_effect_state("walking", "neutral", 0.1)
        self.assertTrue(state["speed_lines"])
        self.assertTrue(state["dust_puff"])
        self.assertGreater(state["speed_strength"], 0.0)

    def test_surprised_expression_emits_short_impact_burst(self):
        self.assertTrue(cartoon_effect_state("idle", "surprised", 0.1)["impact_burst"])
        self.assertFalse(cartoon_effect_state("idle", "surprised", 0.8)["impact_burst"])

    def test_intensity_can_disable_secondary_effects(self):
        state = cartoon_effect_state("walking", "surprised", 0.1, intensity=0.0)
        self.assertFalse(state["speed_lines"])
        self.assertFalse(state["dust_puff"])
        self.assertFalse(state["impact_burst"])

    def test_hybrid_accents_follow_emotion(self):
        happy = cartoon_effect_state("listening", "happy", 0.2, 0.8)
        thinking = cartoon_effect_state("thinking", "curious", 0.2, 0.8)
        concerned = cartoon_effect_state("listening", "concerned", 0.2, 0.8)
        explaining = cartoon_effect_state("explaining", "concerned", 0.2, 0.8)
        self.assertTrue(happy["sparkles"])
        self.assertTrue(thinking["thought_bubble"])
        self.assertTrue(concerned["sweat_drop"])
        self.assertTrue(explaining["emphasis_lines"])

    def test_camera_shake_is_small_deterministic_and_only_for_surprise(self):
        first = camera_shake_at(0.1, "surprised", 0.9)
        self.assertEqual(first, camera_shake_at(0.1, "surprised", 0.9))
        self.assertLessEqual(abs(first[0]), 2.0)
        self.assertEqual((0.0, 0.0), camera_shake_at(0.1, "neutral", 0.9))

    def test_camera_shake_decays_once_instead_of_restarting(self):
        early = camera_shake_at(0.05, "surprised", 1.0)
        late = camera_shake_at(0.35, "surprised", 1.0)
        self.assertLess(math.hypot(*late), math.hypot(*early))

    def test_negative_time_is_rejected(self):
        with self.assertRaises(ValueError):
            cartoon_effect_state("idle", "neutral", -0.1)
        with self.assertRaises(ValueError):
            squash_stretch_at(-0.1, "idle")
        with self.assertRaises(ValueError):
            camera_shake_at(-0.1, "surprised", 1.0)


if __name__ == "__main__":
    unittest.main()
