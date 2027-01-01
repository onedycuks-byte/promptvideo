import unittest

from nassaurus.core.body_motion_intelligence import (
    PoseTransition, FootstepCue, compile_body_motion_plan,
    sample_body_motion_plan, to_body_motion_manifest,
)


class BodyMotionIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.transition = PoseTransition(
            "stand", "hero", 0, 2,
            {"torso": 0, "left_arm": (0, 0, 0)},
            {"torso": 1, "left_arm": (2, 4, 6)},
        )

    def test_compile_pose_and_footstep(self):
        plan = compile_body_motion_plan(["hero"], [self.transition],
                                        [FootstepCue("step", "hero", "left", 0, 1)])
        self.assertEqual(plan["schema"], "nassaurus.body_motion_plan.v1")
        self.assertEqual(len(plan["footsteps"]), 1)

    def test_smoothstep_midpoint(self):
        plan = compile_body_motion_plan(["hero"], [self.transition])
        sample = sample_body_motion_plan(plan, 1)
        self.assertAlmostEqual(sample["active_transitions"][0]["pose"]["torso"], 0.5)

    def test_linear_easing(self):
        item = PoseTransition("p", "hero", 0, 2, {"head": 0}, {"head": 1}, "linear")
        plan = compile_body_motion_plan(["hero"], [item])
        self.assertAlmostEqual(sample_body_motion_plan(plan, 1)["active_transitions"][0]["pose"]["head"], 0.5)

    def test_vector_interpolation(self):
        plan = compile_body_motion_plan(["hero"], [self.transition])
        pose = sample_body_motion_plan(plan, 1)["active_transitions"][0]["pose"]
        self.assertEqual(pose["left_arm"], (1.0, 2.0, 3.0))

    def test_unknown_actor_rejected(self):
        with self.assertRaises(ValueError):
            compile_body_motion_plan(["hero"], [PoseTransition("p", "other", 0, 1, {}, {})])

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            compile_body_motion_plan(["hero"], [self.transition, self.transition])

    def test_invalid_pose_parts_rejected(self):
        bad = PoseTransition("p", "hero", 0, 1, {"wing": 0}, {"wing": 1})
        with self.assertRaises(ValueError):
            compile_body_motion_plan(["hero"], [bad])

    def test_invalid_transition_timing_rejected(self):
        bad = PoseTransition("p", "hero", 0, 0, {}, {})
        with self.assertRaises(ValueError):
            compile_body_motion_plan(["hero"], [bad])

    def test_footstep_contact_window(self):
        plan = compile_body_motion_plan(["hero"], [], [FootstepCue("l", "hero", "left", 0, 1, 0.5)])
        self.assertTrue(sample_body_motion_plan(plan, 0.25)["active_footsteps"][0]["in_contact"])
        self.assertFalse(sample_body_motion_plan(plan, 0.75)["active_footsteps"][0]["in_contact"])

    def test_invalid_footstep_side_rejected(self):
        with self.assertRaises(ValueError):
            compile_body_motion_plan(["hero"], [], [FootstepCue("x", "hero", "center", 0, 1)])

    def test_manifest_is_detached(self):
        plan = compile_body_motion_plan(["hero"], [self.transition])
        manifest = to_body_motion_manifest(plan)
        manifest["actors"].append("other")
        self.assertEqual(plan["actors"], ["hero"])


if __name__ == "__main__":
    unittest.main()
