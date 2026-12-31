import unittest

from character_rig import (
    BIMO_RIG, JAKA_RIG, EXPRESSIONS, POSE_LIBRARY, pose_at, validate_rig,
)


class CharacterRigBlueprintTests(unittest.TestCase):
    def test_both_character_rigs_are_structurally_valid(self):
        self.assertEqual(validate_rig(BIMO_RIG), ())
        self.assertEqual(validate_rig(JAKA_RIG), ())
        self.assertNotEqual(BIMO_RIG.palette["shirt"], JAKA_RIG.palette["shirt"])

    def test_rig_contains_separate_limb_segments_and_face_parts(self):
        names = {part.name for part in BIMO_RIG.parts}
        self.assertTrue({"head", "left_upper_arm", "left_forearm",
                         "right_upper_arm", "right_forearm", "left_thigh",
                         "left_shin", "right_thigh", "right_shin",
                         "left_brow", "right_brow", "mouth"}.issubset(names))

    def test_pose_interpolation_is_repeatable_and_loops(self):
        clip = POSE_LIBRARY["walking"]
        self.assertEqual(pose_at(clip, 0.0), pose_at(clip, clip.duration))
        mid = pose_at(clip, 0.25)
        self.assertAlmostEqual(mid["left_thigh"], 0.0)
        self.assertAlmostEqual(mid["right_thigh"], 0.0)

    def test_pose_interpolation_handles_missing_joints(self):
        pose = pose_at(POSE_LIBRARY["listening"], 0.6)
        self.assertIn("head", pose)
        self.assertIn("left_upper_arm", pose)

    def test_expression_presets_cover_common_emotions(self):
        self.assertTrue({"neutral", "curious", "concerned", "surprised",
                         "encouraging", "sad", "happy"}.issubset(EXPRESSIONS))

    def test_invalid_pose_duration_is_rejected(self):
        from character_rig import PoseClip
        with self.assertRaises(ValueError):
            pose_at(PoseClip("broken", 0, ()), 0)


if __name__ == "__main__":
    unittest.main()
