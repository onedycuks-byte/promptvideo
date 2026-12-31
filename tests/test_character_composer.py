import unittest

from character_composer import compose_character


class CharacterComposerTests(unittest.TestCase):
    def test_composes_all_parts_and_manifest_layers(self):
        result = compose_character("BIMO", "idle")
        self.assertEqual(result["character"], "BIMO")
        self.assertGreaterEqual(len(result["parts"]), 10)
        self.assertGreaterEqual(len(result["layers"]), 10)
        self.assertIn("matrix(", result["parts"]["head"]["transform"])

    def test_pose_changes_arm_transform(self):
        idle = compose_character("BIMO", "idle")
        explain = compose_character("BIMO", "explaining")
        self.assertNotEqual(
            idle["parts"]["left_upper_arm"]["transform"],
            explain["parts"]["left_upper_arm"]["transform"],
        )

    def test_parent_motion_is_inherited_by_child(self):
        idle = compose_character("JAKA", "idle")
        listening = compose_character("JAKA", "listening")
        self.assertNotEqual(
            idle["parts"]["head"]["transform"],
            listening["parts"]["head"]["transform"],
        )

    def test_primary_pose_blends_in_with_motion_intensity(self):
        idle = compose_character("BIMO", "idle", 0.6, motion_intensity=1.0)
        faded = compose_character("BIMO", "explaining", 0.6, motion_intensity=0.0)
        active = compose_character("BIMO", "explaining", 0.6, motion_intensity=1.0)
        self.assertEqual(
            faded["parts"]["left_upper_arm"]["transform"],
            idle["parts"]["left_upper_arm"]["transform"],
        )
        self.assertNotEqual(
            active["parts"]["left_upper_arm"]["transform"],
            faded["parts"]["left_upper_arm"]["transform"],
        )

    def test_expression_is_separate_from_pose(self):
        neutral = compose_character("BIMO", "idle", expression_name="neutral")
        happy = compose_character("BIMO", "idle", expression_name="happy")
        self.assertNotEqual(neutral["face"], happy["face"])
        self.assertEqual(neutral["parts"]["torso"], happy["parts"]["torso"])

    def test_motion_intensity_controls_secondary_motion(self):
        still = compose_character("BIMO", "idle", 0.5, motion_intensity=0.0)
        moving = compose_character("BIMO", "idle", 0.5, motion_intensity=1.0)
        self.assertNotEqual(
            still["parts"]["head"]["transform"],
            moving["parts"]["head"]["transform"],
        )
        self.assertEqual(still["motion_intensity"], 0.0)
        self.assertEqual(moving["motion_intensity"], 1.0)

    def test_named_gesture_changes_articulated_arm_and_leg_transforms(self):
        idle = compose_character("BIMO", "listening", 0.4, motion_intensity=1.0)
        gesture = compose_character(
            "BIMO", "listening", 0.4, motion_intensity=1.0,
            gesture="open_palm",
        )
        self.assertNotEqual(
            idle["parts"]["left_upper_arm"]["transform"],
            gesture["parts"]["left_upper_arm"]["transform"],
        )
        self.assertNotEqual(
            idle["parts"]["left_thigh"]["transform"],
            gesture["parts"]["left_thigh"]["transform"],
        )
        self.assertEqual(gesture["gesture"], "open_palm")

    def test_invalid_character_pose_and_expression_rejected(self):
        with self.assertRaises(KeyError):
            compose_character("OTHER")
        with self.assertRaises(KeyError):
            compose_character("BIMO", "flying")
        with self.assertRaises(KeyError):
            compose_character("BIMO", expression_name="confused")


if __name__ == "__main__":
    unittest.main()
