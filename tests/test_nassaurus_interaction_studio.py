import unittest

from nassaurus.core.interaction_studio import (
    InteractionPlanError, active_interactions, compile_interaction_plan, to_acting_cues,
)


def fixture():
    return {
        "actors": ["bimo", "jaka"], "props": ["box"],
        "interactions": [
            {"id": "greet", "actor_id": "bimo", "target_type": "actor",
             "target_id": "jaka", "type": "handshake", "start": 1, "duration": 2,
             "contact": "grip", "distance": 0.4, "priority": 3},
            {"id": "look_box", "actor_id": "jaka", "target_type": "prop",
             "target_id": "box", "type": "look_at", "start": 0, "duration": 1},
        ],
    }


class InteractionStudioTests(unittest.TestCase):
    def test_compile_and_stable_order(self):
        result = compile_interaction_plan(fixture())
        self.assertEqual([x["id"] for x in result["interactions"]], ["look_box", "greet"])
        self.assertEqual(result["duration"], 3.0)

    def test_actor_target_is_visible_to_both_participants(self):
        result = compile_interaction_plan(fixture())
        self.assertEqual([x["id"] for x in active_interactions(result, 1.5, "jaka")], ["greet"])

    def test_half_open_interval(self):
        result = compile_interaction_plan(fixture())
        self.assertEqual(active_interactions(result, 3.0), [])

    def test_export_to_acting_cues(self):
        result = compile_interaction_plan(fixture())
        cue = to_acting_cues(result)[1]
        self.assertEqual(cue["action"], "handshake")
        self.assertEqual(cue["params"]["contact"], "grip")

    def test_rejects_unknown_actor_and_target(self):
        data = fixture()
        data["interactions"][0]["actor_id"] = "unknown"
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)

    def test_rejects_self_interaction(self):
        data = fixture()
        data["interactions"][0]["target_id"] = "bimo"
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)

    def test_rejects_prop_handshake(self):
        data = fixture()
        data["interactions"][0].update(target_type="prop", target_id="box")
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)

    def test_rejects_invalid_time_and_contact(self):
        data = fixture()
        data["interactions"][0]["duration"] = 0
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)
        data = fixture()
        data["interactions"][0]["contact"] = "teleport"
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)

    def test_rejects_duplicate_ids(self):
        data = fixture()
        data["interactions"][1]["id"] = "greet"
        with self.assertRaises(InteractionPlanError):
            compile_interaction_plan(data)


if __name__ == "__main__":
    unittest.main()
