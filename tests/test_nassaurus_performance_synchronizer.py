import unittest

from nassaurus.core.performance_synchronizer import (
    PerformanceCue, PerformanceMarker, compile_performance_timeline,
    sample_performance_timeline, to_performance_timeline_manifest,
)


class PerformanceSynchronizerTests(unittest.TestCase):
    def test_compile_cross_channel_sync_group(self):
        plan = compile_performance_timeline(
            ["hero"],
            [PerformanceCue("gesture", "hero", "body", 1, 2, "speech-beat"),
             PerformanceCue("voice", "hero", "voice", 1.25, 1, "speech-beat")],
        )
        self.assertEqual(plan["sync_groups"][0]["anchor"], 1.0)
        self.assertEqual(plan["sync_groups"][0]["offsets"]["voice"], 0.25)

    def test_sample_active_cues(self):
        plan = compile_performance_timeline(["a"], [PerformanceCue("c", "a", "face", 2, 2)])
        result = sample_performance_timeline(plan, 3)
        self.assertEqual(result["active_cues"][0]["progress"], 0.5)

    def test_end_is_exclusive(self):
        plan = compile_performance_timeline(["a"], [PerformanceCue("c", "a", "face", 0, 1)])
        self.assertEqual(sample_performance_timeline(plan, 1)["active_cues"], [])

    def test_marker_sampling(self):
        plan = compile_performance_timeline(["a"], [], [PerformanceMarker("hit", 1, "impact")])
        self.assertEqual(sample_performance_timeline(plan, 1)["markers"][0]["id"], "hit")

    def test_unknown_actor_rejected(self):
        with self.assertRaises(ValueError):
            compile_performance_timeline(["a"], [PerformanceCue("c", "b", "body", 0, 1)])

    def test_duplicate_ids_rejected(self):
        cue = PerformanceCue("c", "a", "body", 0, 1)
        with self.assertRaises(ValueError):
            compile_performance_timeline(["a"], [cue, cue])

    def test_invalid_timing_rejected(self):
        with self.assertRaises(ValueError):
            compile_performance_timeline(["a"], [PerformanceCue("c", "a", "body", 0, 0)])

    def test_bad_sync_group_rejected(self):
        with self.assertRaises(ValueError):
            compile_performance_timeline(["a"], [PerformanceCue("c", "a", "body", 0, 1, "")])

    def test_manifest_detached(self):
        plan = compile_performance_timeline(["a"], [PerformanceCue("c", "a", "body", 0, 1)])
        manifest = to_performance_timeline_manifest(plan)
        manifest["actors"].append("b")
        self.assertEqual(plan["actors"], ["a"])


if __name__ == "__main__":
    unittest.main()
