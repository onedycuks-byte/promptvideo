import unittest

from nassaurus.core.keyframe_timeline import sample_timeline, validate_timeline


def fixture():
    return {
        "duration_seconds": 2.0,
        "tracks": [{
            "id": "head_turn",
            "target_type": "bone",
            "target": "head",
            "property": "rotation_y",
            "keyframes": [
                {"time": 0, "value": 0.0, "easing": "ease_in_out"},
                {"time": 1, "value": 1.0},
                {"time": 2, "value": 0.0},
            ],
        }, {
            "id": "mouth",
            "target_type": "morph",
            "target": "mouth_open",
            "property": "weight",
            "keyframes": [
                {"time": 0, "value": 0.0},
                {"time": 1, "value": 1.0},
            ],
        }],
    }


class KeyframeTimelineTests(unittest.TestCase):
    def test_valid_timeline(self):
        self.assertEqual(validate_timeline(fixture()), [])

    def test_linear_sampling(self):
        data = fixture()
        data["tracks"][0]["keyframes"][0]["easing"] = "linear"
        result = sample_timeline(data, 0.5)
        self.assertAlmostEqual(result["values"]["head_turn"]["value"], 0.5)

    def test_ease_in_out_midpoint(self):
        result = sample_timeline(fixture(), 0.5)
        self.assertAlmostEqual(result["values"]["head_turn"]["value"], 0.5)

    def test_vector_interpolation(self):
        data = fixture()
        data["tracks"][0]["keyframes"] = [
            {"time": 0, "value": [0, 0, 0]},
            {"time": 2, "value": [2, 4, 6]},
        ]
        value = sample_timeline(data, 1)["values"]["head_turn"]["value"]
        self.assertEqual(value, (1.0, 2.0, 3.0))

    def test_clamps_to_timeline_bounds(self):
        data = fixture()
        self.assertEqual(sample_timeline(data, -2)["time_seconds"], 0)
        self.assertEqual(sample_timeline(data, 9)["time_seconds"], 2)

    def test_rejects_duplicate_or_unsorted_times(self):
        data = fixture()
        data["tracks"][0]["keyframes"][1]["time"] = 0
        self.assertTrue(any("strictly increasing" in e for e in validate_timeline(data)))

    def test_rejects_keyframe_after_duration(self):
        data = fixture()
        data["tracks"][0]["keyframes"][-1]["time"] = 3
        self.assertTrue(any("exceeds timeline duration" in e for e in validate_timeline(data)))

    def test_rejects_invalid_value_and_easing(self):
        data = fixture()
        data["tracks"][0]["keyframes"][0]["value"] = {"x": 1}
        data["tracks"][0]["keyframes"][0]["easing"] = "bounce"
        errors = validate_timeline(data)
        self.assertTrue(any(".value" in e for e in errors))
        self.assertTrue(any(".easing" in e for e in errors))

    def test_rejects_incompatible_adjacent_shapes(self):
        data = fixture()
        data["tracks"][0]["keyframes"] = [
            {"time": 0, "value": 0.0},
            {"time": 2, "value": [1, 2, 3]},
        ]
        with self.assertRaises(ValueError):
            sample_timeline(data, 1)


if __name__ == "__main__":
    unittest.main()
