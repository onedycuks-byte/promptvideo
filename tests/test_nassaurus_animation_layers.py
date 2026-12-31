import unittest

from nassaurus.core.animation_layers import blend_scalar, resolve_layers, validate_layers


def layers():
    return [
        {"id": "base", "clip_id": "idle", "weight": 1, "mode": "override", "priority": 0},
        {"id": "upper", "clip_id": "talk_hands", "weight": 0.5, "mode": "override", "priority": 2, "mask": ["spine", "arm.L", "arm.R"]},
        {"id": "face", "clip_id": "smile", "weight": 0.8, "mode": "additive", "priority": 3, "mask": ["mouth", "cheek"]},
    ]


class AnimationLayerTests(unittest.TestCase):
    def test_valid_layers(self):
        self.assertEqual(validate_layers(layers()), [])

    def test_priority_order_is_stable(self):
        result = resolve_layers(layers())
        self.assertEqual([x["id"] for x in result], ["base", "upper", "face"])

    def test_zero_weight_layer_is_omitted(self):
        data = layers()
        data[1]["weight"] = 0
        self.assertNotIn("upper", [x["id"] for x in resolve_layers(data)])

    def test_override_blend(self):
        value = blend_scalar(0.0, [
            {"weight": 0.5, "mode": "override", "target": "arm", "mask": (), "value": 1.0}
        ])
        self.assertEqual(value, 0.5)

    def test_additive_blend(self):
        value = blend_scalar(0.2, [
            {"weight": 0.5, "mode": "additive", "target": "mouth", "mask": ("mouth",), "value": 0.6}
        ])
        self.assertAlmostEqual(value, 0.5)

    def test_mask_excludes_unlisted_target(self):
        value = blend_scalar(0.1, [
            {"weight": 1, "mode": "override", "target": "leg", "mask": ("arm",), "value": 1.0}
        ])
        self.assertEqual(value, 0.1)

    def test_rejects_bad_weight_and_duplicate_id(self):
        data = layers()
        data[0]["weight"] = 1.5
        data[1]["id"] = "base"
        errors = validate_layers(data)
        self.assertTrue(any("weight" in e for e in errors))
        self.assertTrue(any("duplicate layer id" in e for e in errors))

    def test_rejects_invalid_mode_and_mask(self):
        data = layers()
        data[0]["mode"] = "multiply"
        data[1]["mask"] = ["arm", "arm"]
        errors = validate_layers(data)
        self.assertTrue(any("mode" in e for e in errors))
        self.assertTrue(any("duplicates" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
