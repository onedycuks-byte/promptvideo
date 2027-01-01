import unittest

from nassaurus.core.character_performance_pipeline import (
    CharacterPerformancePipelineError, compile_character_performance,
    sample_character_performance, to_character_performance_manifest,
)


class CharacterPerformancePipelineTests(unittest.TestCase):
    def setUp(self):
        self.tracks = [
            {"id": "gesture-1", "actor_id": "hero", "channel": "hands", "source": "gesture_blender",
             "start": 1, "duration": 2, "priority": 2, "payload": {"clip": "wave"}},
            {"id": "voice-1", "actor_id": "hero", "channel": "voice", "source": "performance_sync",
             "start": 0, "duration": 4, "blend_mode": "layered"},
            {"id": "walk-1", "actor_id": "friend", "channel": "locomotion", "source": "movement",
             "start": 2, "duration": 1},
        ]

    def test_compile_unifies_and_sorts_tracks(self):
        plan = compile_character_performance(["hero", "friend"], self.tracks)
        self.assertEqual([t["id"] for t in plan["tracks"]], ["voice-1", "gesture-1", "walk-1"])
        self.assertEqual(plan["duration"], 4)

    def test_rejects_duplicate_actor_ids(self):
        with self.assertRaises(CharacterPerformancePipelineError):
            compile_character_performance(["hero", "hero"], [])

    def test_rejects_unknown_actor(self):
        bad = [{"id": "x", "actor_id": "ghost", "channel": "body", "source": "acting", "start": 0, "duration": 1}]
        with self.assertRaises(CharacterPerformancePipelineError):
            compile_character_performance(["hero"], bad)

    def test_rejects_duplicate_track_ids(self):
        with self.assertRaises(CharacterPerformancePipelineError):
            compile_character_performance(["hero"], [self.tracks[0], self.tracks[0]])

    def test_rejects_invalid_duration(self):
        bad = [{"id": "x", "actor_id": "hero", "channel": "body", "source": "acting", "start": 0, "duration": 0}]
        with self.assertRaises(CharacterPerformancePipelineError):
            compile_character_performance(["hero"], bad)

    def test_sample_reports_progress_and_remaining(self):
        plan = compile_character_performance(["hero", "friend"], self.tracks)
        item = sample_character_performance(plan, 2, "hero")["active_tracks"][1]
        self.assertEqual(item["id"], "gesture-1")
        self.assertEqual(item["progress"], 0.5)
        self.assertEqual(item["remaining"], 1)

    def test_end_is_exclusive(self):
        plan = compile_character_performance(["hero"], [self.tracks[0]])
        self.assertEqual(sample_character_performance(plan, 3)["active_tracks"], [])

    def test_markers_are_sorted_and_sampled(self):
        plan = compile_character_performance(["hero"], [], [
            {"id": "later", "time": 2}, {"id": "start", "time": 0, "kind": "beat"}])
        self.assertEqual([m["id"] for m in plan["markers"]], ["start", "later"])
        self.assertEqual(sample_character_performance(plan, 0)["markers"][0]["id"], "start")

    def test_manifest_is_detached(self):
        plan = compile_character_performance(["hero"], [self.tracks[0]])
        manifest = to_character_performance_manifest(plan)
        manifest["tracks"][0]["payload"]["clip"] = "changed"
        self.assertEqual(plan["tracks"][0]["payload"]["clip"], "wave")

    def test_channel_overlap_is_preserved(self):
        plan = compile_character_performance(["hero"], self.tracks[:2])
        active = sample_character_performance(plan, 1.5)["active_tracks"]
        self.assertEqual({t["channel"] for t in active}, {"hands", "voice"})


if __name__ == "__main__":
    unittest.main()
