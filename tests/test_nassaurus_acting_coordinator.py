import unittest

from nassaurus.core.acting_coordinator import (
    PerformancePlanError,
    compile_performance_plan,
    sample_performance_plan,
    to_performance_manifest,
)


class PerformanceCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "actors": ["hero", "friend"],
            "cues": [
                {"id": "walk", "actor_id": "hero", "type": "movement",
                 "start": 0, "duration": 4},
                {"id": "smile", "actor_id": "hero", "type": "emotion",
                 "start": 1, "duration": 2, "blend_mode": "additive"},
                {"id": "look-friend", "actor_id": "hero", "type": "gaze",
                 "start": 1, "duration": 3, "target_actor_id": "friend"},
            ],
        }

    def test_compiles_mixed_cue_types_and_channels(self):
        result = compile_performance_plan(self.plan)
        self.assertEqual(result["duration"], 4.0)
        self.assertEqual(
            [cue["channel"] for cue in result["cues"]],
            ["locomotion", "face", "gaze"],
        )

    def test_independent_channels_overlap(self):
        result = compile_performance_plan(self.plan)
        sample = sample_performance_plan(result, 1.5, "hero")
        self.assertEqual(len(sample["active_cues"]), 3)
        self.assertTrue(all(cue["effective"] for cue in sample["active_cues"]))

    def test_priority_resolves_same_channel_override(self):
        plan = {"actors": ["hero"], "cues": [
            {"id": "base", "actor_id": "hero", "type": "acting",
             "start": 0, "duration": 5, "priority": 1},
            {"id": "urgent", "actor_id": "hero", "type": "acting",
             "start": 1, "duration": 2, "priority": 8},
        ]}
        result = compile_performance_plan(plan)
        sample = sample_performance_plan(result, 1.5)
        effective = [c["id"] for c in sample["active_cues"] if c["effective"]]
        self.assertEqual(effective, ["urgent"])

    def test_latest_start_breaks_equal_priority_tie(self):
        plan = {"actors": ["hero"], "cues": [
            {"id": "early", "actor_id": "hero", "type": "gaze",
             "start": 0, "duration": 5},
            {"id": "late", "actor_id": "hero", "type": "gaze",
             "start": 2, "duration": 2},
        ]}
        result = compile_performance_plan(plan)
        sample = sample_performance_plan(result, 2.5)
        self.assertEqual(
            [c["id"] for c in sample["active_cues"] if c["effective"]], ["late"]
        )

    def test_additive_cues_remain_effective_alongside_override(self):
        plan = {"actors": ["hero"], "cues": [
            {"id": "body", "actor_id": "hero", "type": "acting",
             "start": 0, "duration": 3},
            {"id": "face", "actor_id": "hero", "type": "emotion",
             "channel": "body", "start": 0, "duration": 3,
             "blend_mode": "additive"},
        ]}
        sample = sample_performance_plan(compile_performance_plan(plan), 1)
        self.assertEqual(sum(c["effective"] for c in sample["active_cues"]), 2)

    def test_rejects_unknown_target_actor(self):
        plan = {"actors": ["hero"], "cues": [
            {"id": "gaze", "actor_id": "hero", "type": "gaze",
             "start": 0, "duration": 1, "target_actor_id": "missing"},
        ]}
        with self.assertRaises(PerformancePlanError):
            compile_performance_plan(plan)

    def test_rejects_invalid_time_and_duplicate_ids(self):
        with self.assertRaises(PerformancePlanError):
            compile_performance_plan({"actors": ["hero"], "cues": [
                {"id": "x", "actor_id": "hero", "type": "acting",
                 "start": -1, "duration": 1}
            ]})
        duplicate = {"actors": ["hero"], "cues": [
            {"id": "x", "actor_id": "hero", "type": "acting",
             "start": 0, "duration": 1},
            {"id": "x", "actor_id": "hero", "type": "gaze",
             "start": 1, "duration": 1},
        ]}
        with self.assertRaises(PerformancePlanError):
            compile_performance_plan(duplicate)

    def test_rejects_invalid_actor_filter(self):
        result = compile_performance_plan(self.plan)
        with self.assertRaises(PerformancePlanError):
            sample_performance_plan(result, 1, "missing")

    def test_manifest_is_renderer_neutral(self):
        manifest = to_performance_manifest(compile_performance_plan(self.plan))
        self.assertEqual(manifest["schema"], "nassaurus.performance-coordination.v1")
        self.assertEqual(len(manifest["tracks"]), 3)
        self.assertEqual(manifest["tracks"][2]["target_actor_id"], "friend")


if __name__ == "__main__":
    unittest.main()
