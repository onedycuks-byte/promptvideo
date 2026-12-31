import unittest

from tts_word_timing import (
    TICKS_PER_SECOND,
    normalize_word_boundaries,
    ticks_to_seconds,
    word_at,
)


class TTSWordTimingTests(unittest.TestCase):
    def test_ticks_convert_to_seconds(self):
        self.assertAlmostEqual(ticks_to_seconds(15_000_000), 1.5)

    def test_word_boundaries_become_absolute_timeline(self):
        events = [
            {"type": "WordBoundary", "text": "Halo", "offset": 0, "duration": TICKS_PER_SECOND // 2},
            {"type": "WordBoundary", "text": "Bimo", "offset": TICKS_PER_SECOND, "duration": TICKS_PER_SECOND // 4},
        ]
        words = normalize_word_boundaries(events, 2.0, timeline_start=3.0, speaker="BIMO")
        self.assertEqual(words[0]["text"], "Halo")
        self.assertAlmostEqual(words[0]["start"], 3.0)
        self.assertAlmostEqual(words[0]["end"], 3.5)
        self.assertEqual(words[1]["speaker"], "BIMO")
        self.assertAlmostEqual(words[1]["start"], 4.0)

    def test_ignores_non_word_events_and_empty_text(self):
        events = [
            {"type": "audio", "data": b"ignored"},
            {"type": "WordBoundary", "text": " ", "offset": 0, "duration": 1},
        ]
        self.assertEqual(normalize_word_boundaries(events, 1.0), ())

    def test_clamps_boundaries_to_segment_end(self):
        events = [{"type": "WordBoundary", "text": "akhir", "offset": 9000000, "duration": 5000000}]
        words = normalize_word_boundaries(events, 1.0)
        self.assertAlmostEqual(words[0]["end"], 1.0)

    def test_duplicate_boundaries_are_deduplicated(self):
        event = {"type": "WordBoundary", "text": "ulang", "offset": 0, "duration": 1000000}
        self.assertEqual(len(normalize_word_boundaries([event, event], 1.0)), 1)

    def test_lookup_returns_active_word(self):
        words = normalize_word_boundaries([
            {"type": "WordBoundary", "text": "satu", "offset": 0, "duration": TICKS_PER_SECOND},
        ], 1.0)
        self.assertEqual(word_at(words, 0.4)["text"], "satu")
        self.assertIsNone(word_at(words, 1.0))

    def test_invalid_values_rejected(self):
        with self.assertRaises(ValueError):
            ticks_to_seconds(-1)
        with self.assertRaises(ValueError):
            normalize_word_boundaries([], -1.0)
        with self.assertRaises(ValueError):
            word_at([], float("nan"))


if __name__ == "__main__":
    unittest.main()
