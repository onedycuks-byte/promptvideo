import unittest
from nassaurus.core.motion_orchestrator import (
    MotionOrchestratorError, compile_motion_plan, sample_motion_plan, to_animation_manifest,
)

class MotionOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["hero", "friend"],
            "scenes": [{"id": "s1", "duration": 8}, {"id": "s2", "start": 8, "duration": 5}],
            "tracks": [
                {"id": "walk", "kind": "animation", "scene_id": "s1", "actor_id": "hero",
                 "start": 0, "duration": 3, "clip_id": "Walk", "mask": ["root", "legs"]},
                {"id": "talk", "kind": "dialogue", "scene_id": "s1", "actor_id": "hero",
                 "start": 1, "duration": 2, "payload": {"utterance_id": "u1"}},
                {"id": "smile", "kind": "emotion", "scene_id": "s1", "actor_id": "hero",
                 "start": 1, "duration": 2, "priority": 3, "payload": {"emotion": "happy"}},
                {"id": "camera", "kind": "camera", "scene_id": "s2", "start": 0,
                 "duration": 4, "payload": {"shot_id": "wide"}}
            ]}

    def test_compile_global_times_and_track_types(self):
        result = compile_motion_plan(self.plan)
        self.assertEqual(result["duration"], 13)
        self.assertEqual(result["tracks"][0]["clip_id"], "Walk")
        self.assertEqual(result["tracks"][3]["global_start"], 8)

    def test_sample_active_tracks_priority_and_actor_filter(self):
        result = compile_motion_plan(self.plan)
        sample = sample_motion_plan(result, 1.5, "hero")
        self.assertEqual(sample["scene_id"], "s1")
        self.assertEqual(sample["active_tracks"][0]["id"], "smile")
        self.assertNotIn("camera", [x["id"] for x in sample["active_tracks"]])
        self.assertIn("camera", [x["id"] for x in sample_motion_plan(result, 8)["active_tracks"]])

    def test_detects_override_conflicts(self):
        bad = {**self.plan, "tracks": [
            {"id": "a", "kind": "animation", "scene_id": "s1", "actor_id": "hero",
             "start": 0, "duration": 3, "clip_id": "Walk", "mask": ["legs"]},
            {"id": "b", "kind": "acting", "scene_id": "s1", "actor_id": "hero",
             "start": 2, "duration": 2, "mask": ["legs"]}]}
        with self.assertRaises(MotionOrchestratorError):
            compile_motion_plan(bad)

    def test_allows_additive_and_disjoint_tracks(self):
        self.plan["tracks"].append({"id": "arm", "kind": "acting", "scene_id": "s1",
            "actor_id": "hero", "start": 1, "duration": 2, "mask": ["left_arm"]})
        self.plan["tracks"].append({"id": "fx", "kind": "emotion", "scene_id": "s1",
            "actor_id": "hero", "start": 1, "duration": 2, "blend_mode": "additive"})
        self.assertEqual(len(compile_motion_plan(self.plan)["tracks"]), 6)

    def test_rejects_bad_scene_actor_bounds_and_clip(self):
        for changes in [
            {"scene_id": "missing"}, {"actor_id": "ghost"}, {"start": 7, "duration": 2},
            {"clip_id": None}
        ]:
            track = {**self.plan["tracks"][0], **changes}
            with self.assertRaises(MotionOrchestratorError):
                compile_motion_plan({**self.plan, "tracks": [track]})

    def test_rejects_duplicate_ids_and_invalid_payload(self):
        duplicate = {**self.plan, "tracks": [self.plan["tracks"][0], self.plan["tracks"][0]]}
        with self.assertRaises(MotionOrchestratorError):
            compile_motion_plan(duplicate)
        invalid = {**self.plan, "tracks": [{**self.plan["tracks"][0], "payload": []}]}
        with self.assertRaises(MotionOrchestratorError):
            compile_motion_plan(invalid)

    def test_manifest_export(self):
        manifest = to_animation_manifest(compile_motion_plan(self.plan))
        self.assertEqual(manifest["schema"], "nassaurus.motion-plan.v1")
        self.assertEqual(manifest["tracks"][0]["clip_id"], "Walk")
        self.assertNotIn("render", manifest)

if __name__ == "__main__":
    unittest.main()
