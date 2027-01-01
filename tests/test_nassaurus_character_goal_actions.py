import unittest

from nassaurus.core.character_goals import CharacterGoal, GoalSignal, evaluate_character_goals
from nassaurus.core.character_goal_actions import (
    GoalActionOption, plan_goal_driven_actions, goal_action_plan_manifest,
)


class GoalDrivenActionsTests(unittest.TestCase):
    def setUp(self):
        self.evaluation = evaluate_character_goals([
            CharacterGoal("assist", "maya", "Assist a friend", priority=.9, tags=("kindness",)),
            CharacterGoal("explore", "maya", "Explore", priority=.5),
            CharacterGoal("rest", "rio", "Rest", priority=.7),
        ])

    def test_motivated_goal_produces_eligible_action(self):
        result = plan_goal_driven_actions(self.evaluation, [
            GoalActionOption("a1", "maya", "assist", "approach", action_weight=.8,
                             metadata={"style": "gentle"}),
        ])
        action = result["plans"]["maya"][0]
        self.assertTrue(action["eligible"])
        self.assertEqual(action["action_type"], "approach")
        self.assertAlmostEqual(action["score"], .72)

    def test_context_tags_gate_action(self):
        option = GoalActionOption("a1", "maya", "assist", "help", required_context_tags=("nearby",))
        result = plan_goal_driven_actions(self.evaluation, [option])
        self.assertFalse(result["plans"]["maya"][0]["eligible"])
        self.assertIn("missing_context_tags:nearby", result["plans"]["maya"][0]["reasons"])

    def test_prerequisites_gate_action_until_completed(self):
        options = [
            GoalActionOption("first", "maya", "assist", "observe"),
            GoalActionOption("second", "maya", "assist", "help",
                             prerequisite_action_ids=("first",)),
        ]
        blocked = plan_goal_driven_actions(self.evaluation, options)
        self.assertFalse(blocked["plans"]["maya"][1]["eligible"])
        ready = plan_goal_driven_actions(self.evaluation, options, completed_action_ids=("first",))
        self.assertTrue(ready["plans"]["maya"][0]["eligible"])

    def test_goal_actor_isolation(self):
        options = [GoalActionOption("wrong", "rio", "assist", "help")]
        result = plan_goal_driven_actions(self.evaluation, options)
        action = result["plans"]["rio"][0]
        self.assertFalse(action["eligible"])
        self.assertIn("goal_not_found", action["reasons"])

    def test_obstacle_can_remove_motivation(self):
        evaluation = evaluate_character_goals(
            [CharacterGoal("g", "maya", "Goal", priority=.4)],
            [GoalSignal("obstacle", "g", "maya", "obstacle", .8)],
        )
        result = plan_goal_driven_actions(evaluation, [
            GoalActionOption("a", "maya", "g", "attempt"),
        ])
        self.assertFalse(result["plans"]["maya"][0]["eligible"])
        self.assertIn("goal_not_motivated", result["plans"]["maya"][0]["reasons"])

    def test_rank_eligible_before_ineligible_then_by_score(self):
        options = [
            GoalActionOption("blocked", "maya", "assist", "blocked", required_context_tags=("x",)),
            GoalActionOption("low", "maya", "assist", "low", action_weight=.2),
            GoalActionOption("high", "maya", "assist", "high", action_weight=1),
        ]
        result = plan_goal_driven_actions(self.evaluation, options)
        self.assertEqual([x["action_id"] for x in result["plans"]["maya"]],
                         ["high", "low", "blocked"])

    def test_actor_scoping_and_limit(self):
        options = [
            GoalActionOption("maya", "maya", "assist", "help"),
            GoalActionOption("rio", "rio", "rest", "sit"),
        ]
        result = plan_goal_driven_actions(self.evaluation, options, limit_per_actor=1)
        self.assertEqual(set(result["plans"]), {"maya", "rio"})
        self.assertEqual(result["action_count"], 2)

    def test_duplicate_and_invalid_inputs_rejected(self):
        option = GoalActionOption("a", "maya", "assist", "help")
        with self.assertRaises(ValueError):
            plan_goal_driven_actions(self.evaluation, [option, option])
        with self.assertRaises(ValueError):
            GoalActionOption("a", "maya", "assist", "help", action_weight=1.1)

    def test_unknown_prerequisite_rejected(self):
        with self.assertRaises(ValueError):
            plan_goal_driven_actions(self.evaluation, [
                GoalActionOption("a", "maya", "assist", "help",
                                 prerequisite_action_ids=("missing",))
            ])

    def test_manifest_is_detached(self):
        result = plan_goal_driven_actions(self.evaluation, [
            GoalActionOption("a", "maya", "assist", "help", metadata={"nested": {"x": 1}})
        ])
        manifest = goal_action_plan_manifest(result)
        manifest["plans"]["maya"][0]["metadata"]["nested"]["x"] = 9
        self.assertEqual(result["plans"]["maya"][0]["metadata"]["nested"]["x"], 1)


if __name__ == "__main__":
    unittest.main()
