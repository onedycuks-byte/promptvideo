import unittest
from nassaurus.core.animation_runtime_binding import AnimationRuntimeBindingError, compile_runtime_bindings

def report():
    return {"valid": True, "clips": [
        {"animation_clip_id": "idle", "animation_index": 0, "duration_seconds": 2.0,
         "tracks": [{"node": 0, "path": "rotation"}], "valid": True},
        {"animation_clip_id": "walk", "animation_index": 1, "duration_seconds": 1.5,
         "tracks": [{"node": 1, "path": "translation"}], "valid": True}]}

def snapshot():
    return {"current_state": "walk", "transition_progress": 0.5, "layers": [
        {"state": "idle", "clip_id": "idle", "time_seconds": 0.3, "weight": 0.5, "role": "outgoing"},
        {"state": "walk", "clip_id": "walk", "time_seconds": 0.2, "weight": 0.5, "role": "incoming"}]}

class AnimationRuntimeBindingTests(unittest.TestCase):
    def test_compiles_state_layers_to_animation_indices(self):
        r = compile_runtime_bindings(report(), snapshot(), bone_mapping={"root": 0})
        self.assertTrue(r["valid"]); self.assertEqual([x["animation_index"] for x in r["commands"]], [0, 1])
    def test_preserves_transition_weights_and_time(self):
        r = compile_runtime_bindings(report(), snapshot())
        self.assertEqual(r["commands"][0]["weight"], 0.5); self.assertEqual(r["commands"][1]["time_seconds"], 0.2)
        self.assertEqual(r["transition_progress"], 0.5)
    def test_unknown_clip_fails_closed(self):
        d = snapshot(); d["layers"][1]["clip_id"] = "missing"
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings(report(), d)
    def test_invalid_compatibility_report_rejected(self):
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings({"valid": False, "clips": []}, snapshot())
    def test_empty_state_layers_rejected(self):
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings(report(), {"layers": []})
    def test_optional_explicit_layers_are_resolved(self):
        r = compile_runtime_bindings(report(), snapshot(), layers=[{"id": "upper", "clip_id": "walk", "weight": 0.7, "mask": ["arm.L"]}])
        self.assertEqual(r["layers"][0]["animation_index"], 1); self.assertEqual(r["layers"][0]["mask"], ["arm.L"])
    def test_unknown_explicit_layer_clip_rejected(self):
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings(report(), snapshot(), layers=[{"id": "bad", "clip_id": "absent"}])
    def test_invalid_mapping_rejected(self):
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings(report(), snapshot(), bone_mapping={"root": True})
    def test_duplicate_clip_ids_in_report_rejected(self):
        d = report(); d["clips"].append(dict(d["clips"][0]))
        with self.assertRaises(AnimationRuntimeBindingError): compile_runtime_bindings(d, snapshot())
    def test_zero_weight_commands_are_preserved(self):
        d = snapshot(); d["layers"][0]["weight"] = 0
        self.assertEqual(compile_runtime_bindings(report(), d)["commands"][0]["weight"], 0.0)


    def test_non_finite_state_weight_and_time_are_rejected(self):
        for field, value in (("weight", float("nan")), ("weight", float("inf")),
                             ("time_seconds", float("nan")), ("time_seconds", float("inf"))):
            with self.subTest(field=field, value=value):
                data = snapshot()
                data["layers"][0][field] = value
                with self.assertRaises(AnimationRuntimeBindingError):
                    compile_runtime_bindings(report(), data)

    def test_transition_progress_must_be_finite_and_bounded(self):
        for value in (float("nan"), float("inf"), -0.1, 1.1):
            with self.subTest(value=value):
                data = snapshot()
                data["transition_progress"] = value
                with self.assertRaisesRegex(AnimationRuntimeBindingError, "transition_progress"):
                    compile_runtime_bindings(report(), data)

    def test_explicit_layer_contract_is_validated(self):
        invalid_layers = [
            [{"id": "upper", "clip_id": "walk", "mode": "unknown"}],
            [{"id": "upper", "clip_id": "walk", "priority": True}],
            [{"id": "upper", "clip_id": "walk", "mask": ["arm.L", " "]}],
            [{"id": "upper", "clip_id": "walk", "weight": float("nan")}],
        ]
        for layers in invalid_layers:
            with self.subTest(layers=layers):
                with self.assertRaises(AnimationRuntimeBindingError):
                    compile_runtime_bindings(report(), snapshot(), layers=layers)

if __name__ == "__main__": unittest.main()
