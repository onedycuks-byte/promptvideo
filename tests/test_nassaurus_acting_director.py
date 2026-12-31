import unittest
from nassaurus.core.acting_director import ActingPlanError, active_actions, compile_acting_plan, to_animation_layers

class ActingDirectorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["rian", "ibu"], "actions": [
            {"id": "walk", "actor_id": "rian", "action": "walk", "start": 0, "duration": 2, "mask": ["root", "legs"], "priority": 1},
            {"id": "wave", "actor_id": "rian", "action": "wave", "start": 0.5, "duration": 1, "mask": ["right_arm"], "target": "ibu", "expression": "happy", "priority": 3},
            {"id": "talk", "actor_id": "ibu", "action": "talk", "start": 1, "duration": 2, "mask": ["voice"], "speech_cue": "Salam, Rian!", "blend_mode": "additive"}]}
    def test_compile_disjoint_overlapping_actions(self):
        result = compile_acting_plan(self.plan)
        self.assertEqual(result["duration"], 3)
        self.assertEqual([a["id"] for a in result["actions"]], ["walk", "wave", "talk"])
    def test_active_order_and_actor_filter(self):
        result = compile_acting_plan(self.plan)
        self.assertEqual([a["id"] for a in active_actions(result, 1, "rian")], ["wave", "walk"])
        self.assertEqual([a["id"] for a in active_actions(result, 1, "ibu")], ["talk"])
    def test_half_open_interval(self):
        self.assertEqual(active_actions(compile_acting_plan(self.plan), 2, "rian"), [])
    def test_conflicting_override_overlap_rejected(self):
        self.plan["actions"][1]["mask"] = ["legs"]
        with self.assertRaises(ActingPlanError): compile_acting_plan(self.plan)
    def test_additive_overlap_allowed(self):
        self.plan["actions"][1]["mask"] = ["legs"]
        self.plan["actions"][1]["blend_mode"] = "additive"
        self.assertEqual(len(compile_acting_plan(self.plan)["actions"]), 3)
    def test_invalid_duration_rejected(self):
        self.plan["actions"][0]["duration"] = 0
        with self.assertRaises(ActingPlanError): compile_acting_plan(self.plan)
    def test_unknown_action_and_actor_rejected(self):
        self.plan["actions"][0]["action"] = "teleport"
        with self.assertRaises(ActingPlanError): compile_acting_plan(self.plan)
        self.plan["actions"][0]["action"] = "walk"
        self.plan["actions"][0]["actor_id"] = "missing"
        with self.assertRaises(ActingPlanError): compile_acting_plan(self.plan)
    def test_layer_adapter(self):
        layers = to_animation_layers(compile_acting_plan(self.plan))
        self.assertEqual(layers[1]["clip_id"], "wave")
        self.assertEqual(layers[1]["mask"], ["right_arm"])

if __name__ == "__main__": unittest.main()
