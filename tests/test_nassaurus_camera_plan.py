import unittest

from nassaurus.qa.camera_plan import validate_camera_plan


class CameraPlanTests(unittest.TestCase):
    def valid_plan(self):
        return {
            "version": 1, "aspect_ratio": "9:16",
            "safe_zone": {"x": .1, "y": .08, "width": .8, "height": .78},
            "overlay_regions": [{"x": .08, "y": .84, "width": .84, "height": .12}],
            "shots": [{
                "id": "shot-a", "shot_size": "medium",
                "subject_anchor": {"x": .5, "y": .5},
                "subject_bounds": {"x": .3, "y": .15, "width": .4, "height": .6},
                "character_height_ratio": {"min": .5, "max": .7},
                "camera_target": {"x": 0, "y": 1.2, "z": 0},
                "transition": "cut",
            }],
        }

    def test_accepts_valid_portrait_plan(self):
        self.assertEqual(validate_camera_plan(self.valid_plan()), [])

    def test_rejects_subject_outside_safe_zone(self):
        p = self.valid_plan()
        p["shots"][0]["subject_bounds"]["x"] = .02
        self.assertTrue(any("inside safe_zone" in e for e in validate_camera_plan(p)))

    def test_rejects_overlap_with_caption_region(self):
        p = self.valid_plan()
        p["shots"][0]["subject_bounds"] = {
            "x": .2, "y": .82, "width": .5, "height": .1
        }
        self.assertTrue(any("overlaps overlay" in e for e in validate_camera_plan(p)))

    def test_rejects_invalid_character_scale(self):
        p = self.valid_plan()
        p["shots"][0]["character_height_ratio"] = {"min": .8, "max": .4}
        self.assertTrue(any("character_height_ratio" in e for e in validate_camera_plan(p)))

    def test_rejects_duplicate_shot_ids(self):
        p = self.valid_plan()
        p["shots"].append(dict(p["shots"][0]))
        self.assertTrue(any("duplicate shot id" in e for e in validate_camera_plan(p)))

    def test_rejects_missing_camera_target(self):
        p = self.valid_plan()
        del p["shots"][0]["camera_target"]
        self.assertTrue(any("camera_target" in e for e in validate_camera_plan(p)))


if __name__ == "__main__":
    unittest.main()
