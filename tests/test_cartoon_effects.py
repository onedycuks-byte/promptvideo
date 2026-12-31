import unittest

from cartoon_effects import cartoon_effect_state, squash_stretch_at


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

    def test_negative_time_is_rejected(self):
        with self.assertRaises(ValueError):
            cartoon_effect_state("idle", "neutral", -0.1)
        with self.assertRaises(ValueError):
            squash_stretch_at(-0.1, "idle")


if __name__ == "__main__":
    unittest.main()
