import unittest

from nassaurus.core.character_goals import CharacterGoal, evaluate_character_goals
from nassaurus.core.character_goal_actions import GoalActionOption, plan_goal_driven_actions
from nassaurus.core.character_action_coordinator import create_action_execution_state
from nassaurus.core.character_action_executor_adapter import (
    ActionAdapterBinding, build_action_dispatch_manifest, action_dispatch_manifest_copy,
)


class CharacterActionExecutorAdapterTests(unittest.TestCase):
    def setUp(self):
        goals = evaluate_character_goals([
            CharacterGoal("help", "maya", "Help", priority=.9)
        ])
        plan = plan_goal_driven_actions(goals, [
            GoalActionOption("a1", "maya", "help", "approach",
                             metadata={"speed": "slow", "pose": {"arm": "reach"}}),
            GoalActionOption("a2", "maya", "help", "gesture",
                             prerequisite_action_ids=("a1",)),
        ])
        self.state = create_action_execution_state(plan, at_time=5)

    def test_queued_action_compiles_dispatch_envelope(self):
        manifest = build_action_dispatch_manifest(self.state, [
            ActionAdapterBinding("approach", "movement.v1", "locomotion", "approach_actor")
        ])
        self.assertEqual(manifest["dispatch_count"], 1)
        dispatch = manifest["dispatches"][0]
        self.assertEqual(dispatch["action_id"], "a1")
        self.assertEqual(dispatch["adapter_id"], "movement.v1")
        self.assertEqual(dispatch["payload"]["pose"]["arm"], "reach")
        self.assertEqual(dispatch["dispatch_id"], "a1:5.0")

    def test_unbound_action_is_reported_not_dispatched(self):
        manifest = build_action_dispatch_manifest(self.state, [])
        self.assertEqual(manifest["dispatches"], [])
        self.assertEqual(manifest["skipped"][0]["reason"], "adapter_not_bound")

    def test_blocked_action_never_dispatches(self):
        manifest = build_action_dispatch_manifest(self.state, [
            ActionAdapterBinding("gesture", "gesture.v1", "body", "perform_gesture")
        ], include_blocked=True)
        self.assertEqual(manifest["dispatches"], [])
        self.assertIn("action_blocked", [item["reason"] for item in manifest["skipped"]])

    def test_multiple_channels_can_be_bound(self):
        manifest = build_action_dispatch_manifest(self.state, [
            ActionAdapterBinding("approach", "move.v1", "locomotion", "move"),
            ActionAdapterBinding("gesture", "gesture.v1", "body", "wave"),
        ])
        self.assertEqual(manifest["dispatch_count"], 1)
        self.assertEqual(manifest["dispatches"][0]["channel"], "locomotion")

    def test_duplicate_action_type_binding_rejected(self):
        bindings = [
            ActionAdapterBinding("approach", "move.v1", "locomotion", "move"),
            ActionAdapterBinding("approach", "move.v2", "locomotion", "walk"),
        ]
        with self.assertRaises(ValueError):
            build_action_dispatch_manifest(self.state, bindings)

    def test_duplicate_adapter_id_rejected(self):
        bindings = [
            ActionAdapterBinding("approach", "same.v1", "locomotion", "move"),
            ActionAdapterBinding("gesture", "same.v1", "body", "wave"),
        ]
        with self.assertRaises(ValueError):
            build_action_dispatch_manifest(self.state, bindings)

    def test_invalid_binding_rejected(self):
        with self.assertRaises(ValueError):
            ActionAdapterBinding(" ", "adapter", "body", "wave")

    def test_manifest_and_payload_are_detached(self):
        manifest = build_action_dispatch_manifest(self.state, [
            ActionAdapterBinding("approach", "move.v1", "locomotion", "move",
                                 metadata={"nested": {"x": 1}})
        ])
        copied = action_dispatch_manifest_copy(manifest)
        copied["dispatches"][0]["payload"]["pose"]["arm"] = "changed"
        copied["dispatches"][0]["adapter_metadata"]["nested"]["x"] = 9
        self.assertEqual(manifest["dispatches"][0]["payload"]["pose"]["arm"], "reach")
        self.assertEqual(manifest["dispatches"][0]["adapter_metadata"]["nested"]["x"], 1)

    def test_build_does_not_mutate_lifecycle_state(self):
        before = self.state["actions"]["a1"]["status"]
        build_action_dispatch_manifest(self.state, [
            ActionAdapterBinding("approach", "move.v1", "locomotion", "move")
        ])
        self.assertEqual(self.state["actions"]["a1"]["status"], before)


if __name__ == "__main__":
    unittest.main()
