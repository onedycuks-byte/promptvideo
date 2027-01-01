import unittest
from nassaurus.core.camera_director import (
    CameraDirectorError, compile_camera_plan, sample_camera_plan, to_camera_cues,
)

class CameraDirectorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["hero", "friend"], "props": ["map"],
            "scenes": [{"id": "s1", "duration": 10}, {"id": "s2", "duration": 6}],
            "shots": [
                {"id": "wide", "scene_id": "s1", "start": 0, "duration": 3,
                 "shot_type": "establishing", "framing": "group", "movement": "pan",
                 "movement_params": {"degrees": 35}},
                {"id": "close", "scene_id": "s1", "start": 3, "duration": 4,
                 "shot_type": "close_up", "subject_actor_id": "hero",
                 "angle": "low", "movement": "dolly", "focal_length_mm": 50},
                {"id": "insert", "scene_id": "s2", "start": 0, "duration": 2,
                 "shot_type": "insert", "target_id": "map"}
            ]}

    def test_compile_and_authored_order(self):
        result = compile_camera_plan(self.plan)
        self.assertEqual([s["id"] for s in result["shots"]], ["wide", "close", "insert"])
        self.assertEqual(result["shots"][1]["end"], 7)

    def test_sample_active_camera_and_easing(self):
        result = compile_camera_plan(self.plan)
        shot = sample_camera_plan(result, "s1", 1.5)
        self.assertEqual(shot["id"], "wide")
        self.assertAlmostEqual(shot["eased_progress"], .5)
        self.assertEqual(sample_camera_plan(result, "s1", 8), None)

    def test_unknown_scene_actor_and_target_rejected(self):
        for field, value in [("scene_id", "missing"), ("subject_actor_id", "ghost"), ("target_id", "sword")]:
            bad = {**self.plan, "shots": [{**self.plan["shots"][0], field: value}]}
            with self.assertRaises(CameraDirectorError):
                compile_camera_plan(bad)

    def test_rejects_overlap_and_out_of_bounds(self):
        bad = {**self.plan, "shots": [self.plan["shots"][0],
            {**self.plan["shots"][1], "start": 2}]}
        with self.assertRaises(CameraDirectorError):
            compile_camera_plan(bad)
        bad = {**self.plan, "shots": [{**self.plan["shots"][0], "duration": 11}]}
        with self.assertRaises(CameraDirectorError):
            compile_camera_plan(bad)

    def test_rejects_invalid_values(self):
        for field, value in [("shot_type", "random"), ("framing", "random"),
                             ("angle", "random"), ("movement", "random"),
                             ("easing", "random"), ("focal_length_mm", 0),
                             ("movement_params", [])]:
            bad = {**self.plan, "shots": [{**self.plan["shots"][0], field: value}]}
            with self.assertRaises(CameraDirectorError):
                compile_camera_plan(bad)

    def test_export_camera_cues(self):
        cues = to_camera_cues(compile_camera_plan(self.plan))
        self.assertEqual(cues[1]["movement"], "dolly")
        self.assertEqual(cues[2]["target_id"], "map")
        self.assertNotIn("render", cues[0])

if __name__ == "__main__":
    unittest.main()
