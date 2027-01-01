import unittest

from nassaurus.core.character_goals import (
    CharacterGoal, GoalSignal, evaluate_character_goals, goal_motivation_manifest,
)
from nassaurus.core.character_personality import PersonalityProfile
from nassaurus.core.character_behavior_planner import BehaviorPlanCandidate, plan_character_behaviors


class CharacterGoalsTests(unittest.TestCase):
    def test_priority_progress_and_signal_motivation(self):
        goals = [
            CharacterGoal("help", "maya", "Help a friend", priority=.8, progress=.1),
            CharacterGoal("rest", "maya", "Find a place to rest", priority=.5),
        ]
        signals = [
            GoalSignal("chance", "rest", "maya", "opportunity", .7, 3),
            GoalSignal("risk", "help", "maya", "obstacle", .4, 4),
        ]
        result = evaluate_character_goals(goals, signals, at_time=3)
        ranked = result["goals_by_actor"]["maya"]
        self.assertEqual(ranked[0]["goal_id"], "rest")
        self.assertAlmostEqual(ranked[0]["motivation"], 1.0)
        self.assertAlmostEqual(ranked[1]["motivation"], .72)

    def test_future_signals_are_ignored(self):
        goal = CharacterGoal("g", "maya", "Reach the door", priority=.5)
        signal = GoalSignal("s", "g", "maya", "opportunity", .5, 10)
        result = evaluate_character_goals([goal], [signal], at_time=5)
        self.assertAlmostEqual(result["goals_by_actor"]["maya"][0]["motivation"], .5)

    def test_inactive_goals_have_zero_motivation(self):
        goals = [CharacterGoal("paused", "maya", "Paused", status="paused", priority=1),
                 CharacterGoal("blocked", "maya", "Blocked", status="blocked", priority=1)]
        result = evaluate_character_goals(goals)
        self.assertTrue(all(x["motivation"] == 0 for x in result["goals_by_actor"]["maya"]))

    def test_actor_isolation_and_long_term_goal(self):
        goals = [CharacterGoal("a", "maya", "Short", priority=.4),
                 CharacterGoal("b", "rio", "Long", goal_type="long_term", priority=.9)]
        result = evaluate_character_goals(goals)
        self.assertEqual(set(result["goals_by_actor"]), {"maya", "rio"})
        self.assertEqual(result["goals_by_actor"]["rio"][0]["goal_type"], "long_term")

    def test_signal_must_belong_to_actor_goal(self):
        with self.assertRaises(ValueError):
            evaluate_character_goals(
                [CharacterGoal("g", "maya", "Goal")],
                [GoalSignal("s", "g", "rio", "obstacle", .2)],
            )

    def test_duplicate_ids_rejected(self):
        goal = CharacterGoal("g", "maya", "Goal")
        with self.assertRaises(ValueError):
            evaluate_character_goals([goal, goal])

    def test_invalid_goal_and_signal_values_rejected(self):
        with self.assertRaises(ValueError):
            CharacterGoal("g", "maya", "Goal", priority=1.2)
        with self.assertRaises(ValueError):
            GoalSignal("s", "g", "maya", "unknown")

    def test_limit_after_ranking(self):
        goals = [CharacterGoal("low", "maya", "Low", priority=.1),
                 CharacterGoal("high", "maya", "High", priority=.9)]
        result = evaluate_character_goals(goals, limit_per_actor=1)
        self.assertEqual(result["goals_by_actor"]["maya"][0]["goal_id"], "high")

    def test_manifest_is_detached(self):
        result = evaluate_character_goals([CharacterGoal("g", "maya", "Goal", tags=("care",))])
        manifest = goal_motivation_manifest(result)
        manifest["goals_by_actor"]["maya"][0]["tags"].append("changed")
        self.assertEqual(result["goals_by_actor"]["maya"][0]["tags"], ["care"])

    def test_goal_motivation_influences_behavior_ranking(self):
        profile = PersonalityProfile("maya")
        candidates = [
            BehaviorPlanCandidate("idle", "wait", base_score=.4),
            BehaviorPlanCandidate("help", "interact", base_score=.1, goal_weights={"help": 1.0}),
        ]
        goals = evaluate_character_goals([
            CharacterGoal("help", "maya", "Help", priority=.9)
        ])
        motivations = {"maya": {
            item["goal_id"]: item["motivation"]
            for item in goals["goals_by_actor"]["maya"]
        }}
        result = plan_character_behaviors(
            [profile], {"maya": candidates}, goal_motivations_by_actor=motivations
        )
        self.assertEqual(result["plans"]["maya"][0]["candidate_id"], "help")
        self.assertAlmostEqual(result["plans"]["maya"][0]["score"], 1.0)

    def test_planner_without_goal_inputs_remains_compatible(self):
        result = plan_character_behaviors(
            [PersonalityProfile("maya")],
            {"maya": [BehaviorPlanCandidate("wait", "idle")]},
        )
        self.assertEqual(result["plans"]["maya"][0]["score"], 0.0)


if __name__ == "__main__":
    unittest.main()
