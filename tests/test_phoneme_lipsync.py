import unittest

from phoneme_lipsync import build_viseme_timeline, viseme_at, viseme_for_text_time


class PhonemeLipSyncTests(unittest.TestCase):
    def test_timeline_covers_dialogue_duration(self):
        timeline = build_viseme_timeline("Bimo makan nasi.", 2.4)
        self.assertGreater(len(timeline), 5)
        self.assertEqual(timeline[0]["start"], 0.0)
        self.assertAlmostEqual(timeline[-1]["end"], 2.4)

    def test_vowels_and_closed_consonants_have_distinct_shapes(self):
        timeline = build_viseme_timeline("a b i", 1.0)
        shapes = [item["mouth_shape"] for item in timeline]
        self.assertEqual(shapes, ["wide", "closed", "smile"])

    def test_lookup_changes_shape_over_time(self):
        timeline = build_viseme_timeline("ai", 1.0)
        first = viseme_at(timeline, 0.1)
        second = viseme_at(timeline, 0.8)
        self.assertNotEqual(first["symbol"], second["symbol"])

    def test_outside_dialogue_is_closed_rest(self):
        self.assertEqual(viseme_for_text_time("halo", 2.0, 1.0)["mouth_open"], 0.0)

    def test_empty_text_and_zero_duration_are_safe(self):
        self.assertEqual(build_viseme_timeline("   ", 1.0), ())
        self.assertEqual(build_viseme_timeline("halo", 0.0), ())

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            build_viseme_timeline("halo", -1.0)
        with self.assertRaises(TypeError):
            build_viseme_timeline(None, 1.0)


if __name__ == "__main__":
    unittest.main()
