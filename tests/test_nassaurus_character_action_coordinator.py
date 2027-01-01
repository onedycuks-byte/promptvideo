import unittest

from nassaurus.core.character_goals import CharacterGoal, evaluate_character_goals
from nassaurus.core.character_goal_actions import GoalActionOption, plan_goal_driven_actions
from nassaurus.core.character_action_coordinator import (
    create_action_execution_state, transition_action_state, action_execution_manifest,
)


class CharacterActionCoordinatorTests(unittest.TestCase):
    def setUp(self):
        goals = evaluate_character_goals([
            CharacterGoal("help", "maya", "Help someone", priority=.9)
        ])
        self.plan = plan_goal_driven_actions(goals, [
            GoalActionOption("approach", "maya", "help", "approach"),
            GoalActionOption("assist", "maya", "help", "assist",
                             prerequisite_action_ids=("approach",)),
        ])
        self.state = create_action_execution_state(self.plan, at_time=1)

    def test_initial_eligible_and_prerequisite_blocked(self):
        actions = self.state["actions"]
        self.assertEqual(actions["approach"]["status"], "queued")
        self.assertEqual(actions["assist"]["status"], "blocked")
        self.assertTrue(actions["assist"]["statically_eligible"])

    def test_start_and_complete_first_action_unlocks_next(self):
        state = transition_action_state(self.state, "approach", "running", at_time=2)
        state = transition_action_state(state, "approach", "succeeded", at_time=3)
        self.assertEqual(state["actions"]["assist"]["status"], "queued")
        self.assertTrue(state["actions"]["assist"]["eligible"])
        state = transition_action_state(state, "assist", "running", at_time=4)
        self.assertEqual(state["actions"]["assist"]["status"], "running")

    def test_prerequisite_blocks_start(self):
        with self.assertRaises(ValueError):
            transition_action_state(self.state, "assist", "running", at_time=2)

    def test_failed_action_can_retry(self):
        state = transition_action_state(self.state, "approach", "running", at_time=2)
        state = transition_action_state(state, "approach", "failed", at_time=3, reason="temporary")
        self.assertEqual(state["actions"]["approach"]["failure_reason"], "temporary")
        state = transition_action_state(state, "approach", "queued", at_time=4)
        self.assertEqual(state["actions"]["approach"]["status"], "queued")

    def test_invalid_transition_rejected(self):
        with self.assertRaises(ValueError):
            transition_action_state(self.state, "approach", "succeeded", at_time=2)

    def test_terminal_action_cannot_restart(self):
        state = transition_action_state(self.state, "approach", "running", at_time=2)
        state = transition_action_state(state, "approach", "succeeded", at_time=3)
        with self.assertRaises(ValueError):
            transition_action_state(state, "approach", "running", at_time=4)

    def test_cancel_action(self):
        state = transition_action_state(self.state, "approach", "cancelled", at_time=2, reason="user_cancelled")
        self.assertEqual(state["actions"]["approach"]["status"], "cancelled")

    def test_actor_action_ids_must_be_globally_unique(self):
        goals = evaluate_character_goals([
            CharacterGoal("g1", "maya", "One"), CharacterGoal("g2", "rio", "Two")
        ])
        plan = plan_goal_driven_actions(goals, [
            GoalActionOption("same", "maya", "g1", "act"),
            GoalActionOption("same", "rio", "g2", "act"),
        ])
        with self.assertRaises(ValueError):
            create_action_execution_state(plan)

    def test_monotonic_timestamps(self):
        with self.assertRaises(ValueError):
            transition_action_state(self.state, "approach", "running", at_time=0)

    def test_manifest_summary_and_detachment(self):
        state = transition_action_state(self.state, "approach", "running", at_time=2)
        manifest = action_execution_manifest(state)
        manifest["actions"]["approach"]["status"] = "succeeded"
        self.assertEqual(state["actions"]["approach"]["status"], "running")
        self.assertEqual(manifest["summary"]["running"], 1)


if __name__ == "__main__":
    unittest.main()
