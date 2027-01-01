import unittest

from nassaurus.core.gesture_blender import (
    GestureBlendError,
    compile_gesture_blend_plan,
    sample_gesture_blend_plan,
    to_gesture_animation_manifest,
)


class GestureBlenderTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["hero", "partner"], "layers": [
            {"id": "walk", "actor_id": "hero", "clip_id": "Walk",
             "start": 0, "duration": 4, "mask": ["root", "legs"]},
            {"id": "wave", "actor_id": "hero", "clip_id": "Wave",
             "start": 1, "duration": 2, "mask": ["right_arm"],
             "priority": 4, "fade_in": 1, "fade_out": 0.5},
            {"id": "breath", "actor_id": "hero", "clip_id": "Breathing",
             "start": 1, "duration": 3, "mask": ["body"],
             "blend_mode": "additive", "weight": 0.35},
        ]}

    def test_compile_and_duration(self):
        result = compile_gesture_blend_plan(self.plan)
        self.assertEqual(result["duration"], 4.0)
        self.assertEqual(len(result["layers"]), 3)

    def test_disjoint_body_parts_can_overlap(self):
        sample = sample_gesture_blend_plan(compile_gesture_blend_plan(self.plan), 1.5, "hero")
        self.assertEqual({x["id"] for x in sample["layers"] if x["effective"]},
                         {"walk", "wave", "breath"})

    def test_priority_resolves_only_overlapping_parts(self):
        plan = {"actors": ["hero"], "layers": [
            {"id": "base", "actor_id": "hero", "clip_id": "Base",
             "start": 0, "duration": 3, "mask": ["body", "head"]},
            {"id": "head", "actor_id": "hero", "clip_id": "HeadTurn",
             "start": 1, "duration": 1, "mask": ["head"], "priority": 2},
        ]}
        sample = sample_gesture_blend_plan(compile_gesture_blend_plan(plan), 1.5)
        by_id = {x["id"]: x for x in sample["layers"]}
        self.assertEqual(by_id["base"]["effective_parts"], ["body"])
        self.assertEqual(by_id["head"]["effective_parts"], ["head"])

    def test_additive_layer_coexists(self):
        sample = sample_gesture_blend_plan(compile_gesture_blend_plan(self.plan), 2)
        breath = next(x for x in sample["layers"] if x["id"] == "breath")
        self.assertTrue(breath["effective"])
        self.assertAlmostEqual(breath["sampled_weight"], 0.35)

    def test_fade_in_envelope(self):
        sample = sample_gesture_blend_plan(compile_gesture_blend_plan(self.plan), 1.5)
        wave = next(x for x in sample["layers"] if x["id"] == "wave")
        self.assertAlmostEqual(wave["sampled_weight"], 0.5)

    def test_fade_out_envelope(self):
        sample = sample_gesture_blend_plan(compile_gesture_blend_plan(self.plan), 2.75)
        wave = next(x for x in sample["layers"] if x["id"] == "wave")
        self.assertAlmostEqual(wave["sampled_weight"], 0.5)

    def test_rejects_invalid_mask_fade_and_weight(self):
        for field, value in [("mask", ["wing"]), ("fade_in", 3), ("weight", 1.5)]:
            plan = {"actors": ["hero"], "layers": [
                {"id": "bad", "actor_id": "hero", "clip_id": "Pose",
                 "start": 0, "duration": 2, field: value}
            ]}
            with self.assertRaises(GestureBlendError):
                compile_gesture_blend_plan(plan)

    def test_rejects_unknown_actor_and_duplicate_ids(self):
        plan = {"actors": ["hero"], "layers": [
            {"id": "x", "actor_id": "other", "clip_id": "Pose",
             "start": 0, "duration": 1}
        ]}
        with self.assertRaises(GestureBlendError):
            compile_gesture_blend_plan(plan)
        plan["layers"][0]["actor_id"] = "hero"
        plan["layers"].append(dict(plan["layers"][0]))
        with self.assertRaises(GestureBlendError):
            compile_gesture_blend_plan(plan)

    def test_manifest(self):
        manifest = to_gesture_animation_manifest(compile_gesture_blend_plan(self.plan))
        self.assertEqual(manifest["schema"], "nassaurus.gesture-blend.v1")
        self.assertEqual(manifest["layers"][1]["clip_id"], "Wave")


if __name__ == "__main__":
    unittest.main()
