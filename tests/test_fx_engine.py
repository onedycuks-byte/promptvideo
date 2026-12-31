import unittest
from fx_engine import effects_at, camera_shake_at

class HybridEffectsTests(unittest.TestCase):
    def test_walking_adds_dust_and_speed_lines(self):
        self.assertEqual(effects_at("walking", "neutral", 1.0), ("dust", "speed"))
    def test_surprise_adds_impact_lines(self):
        self.assertIn("impact", effects_at("reacting", "surprised", 1.0, 0.9))
    def test_happy_expression_adds_sparkles(self):
        self.assertIn("sparkle", effects_at("listening", "happy", 1.0, 0.8))
    def test_concerned_expression_adds_sweat(self):
        self.assertIn("sweat", effects_at("listening", "concerned", 1.0, 0.8))
    def test_camera_shake_is_deterministic_and_bounded(self):
        first = camera_shake_at(1.25, "surprised", 0.9)
        self.assertEqual(first, camera_shake_at(1.25, "surprised", 0.9))
        self.assertLessEqual(abs(first[0]), 2.0)
        self.assertEqual((0.0, 0.0), camera_shake_at(1.25, "neutral", 0.9))
    def test_negative_time_is_rejected(self):
        with self.assertRaises(ValueError):
            camera_shake_at(-0.1, "surprised", 0.8)

if __name__ == "__main__":
    unittest.main()
