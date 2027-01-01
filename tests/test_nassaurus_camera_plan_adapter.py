import copy
import json
import unittest
from pathlib import Path

from nassaurus.qa.camera_plan_adapter import build_camera_directives


class CameraPlanAdapterTests(unittest.TestCase):
    def fixture(self):
        path = Path(__file__).parents[1] / "nassaurus/qa/fixtures/portrait_camera_plan.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_converts_each_shot(self):
        result = build_camera_directives(self.fixture())
        self.assertEqual(len(result["shots"]), 2)
        self.assertEqual(result["shots"][0]["shot_id"], "rian-intro")

    def test_computes_centered_frame_offset(self):
        result = build_camera_directives(self.fixture())
        self.assertEqual(result["shots"][0]["frame_offset"], {"x": 0.0, "y": -0.02})

    def test_uses_midpoint_of_character_height_range(self):
        result = build_camera_directives(self.fixture())
        self.assertEqual(result["shots"][0]["target_character_height_ratio"], 0.57)

    def test_rejects_invalid_plan(self):
        plan = self.fixture()
        plan["shots"][0]["character_height_ratio"] = {"min": 0.9, "max": 0.2}
        with self.assertRaises(ValueError):
            build_camera_directives(plan)

    def test_does_not_mutate_input(self):
        plan = self.fixture()
        before = copy.deepcopy(plan)
        build_camera_directives(plan)
        self.assertEqual(plan, before)


if __name__ == "__main__":
    unittest.main()
