import unittest

from nassaurus.core.character_emotion_evolution import EmotionState
from nassaurus.core.character_personality import PersonalityProfile
from nassaurus.core.character_behavior_planner import (
    BehaviorPlanCandidate, behavior_plan_manifest, plan_character_behaviors,
)


class CharacterBehaviorPlannerTests(unittest.TestCase):
    def setUp(self):
        self.profile = PersonalityProfile(
            "maya", traits={"bravery": 0.8, "kindness": 0.6}
        )
        self.emotions = {"maya": EmotionState(
            "maya", 12, {"joy": 0.4, "fear": 0.2, "trust": 0.9}
        )}
        self.awareness = {"maya": {
            "nearby_actors": [{"actor_id": "rio", "distance": 2.0}],
            "nearby_objects": [{"id": "door", "distance": 1.0}],
        }}

    def test_scores_using_personality_and_emotion(self):
        candidates = [
            BehaviorPlanCandidate("comfort", "speak", base_score=0.2,
                                  trait_weights={"kindness": 0.5},
                                  emotion_weights={"trust": 0.5}),
            BehaviorPlanCandidate("retreat", "move", base_score=0.1,
                                  emotion_weights={"fear": 0.5}),
        ]
        result = plan_character_behaviors(
            [self.profile], {"maya": candidates}, self.emotions, self.awareness
        )
        self.assertEqual(result["plans"]["maya"][0]["candidate_id"], "comfort")
        self.assertAlmostEqual(result["plans"]["maya"][0]["score"], 0.95)

    def test_eligibility_requires_emotion_threshold(self):
        candidate = BehaviorPlanCandidate(
            "brave-action", "act", required_emotions={"fear": 0.5}
        )
        result = plan_character_behaviors(
            [self.profile], {"maya": [candidate]}, self.emotions, self.awareness
        )
        self.assertFalse(result["plans"]["maya"][0]["eligible"])
        self.assertEqual(result["plans"]["maya"][0]["reasons"], ["emotion_below:fear"])

    def test_context_tags_gate_candidate(self):
        candidate = BehaviorPlanCandidate(
            "rain-shelter", "move", required_context_tags=("rain",)
        )
        result = plan_character_behaviors([self.profile], {"maya": [candidate]})
        self.assertFalse(result["plans"]["maya"][0]["eligible"])
        self.assertIn("missing_context_tags:rain", result["plans"]["maya"][0]["reasons"])

    def test_awareness_gates_actor_and_object(self):
        candidate = BehaviorPlanCandidate(
            "talk-to-rio", "interact", target_actor_id="rio",
            required_nearby_actor=True, required_nearby_object=True,
        )
        result = plan_character_behaviors(
            [self.profile], {"maya": [candidate]}, awareness=self.awareness
        )
        self.assertTrue(result["plans"]["maya"][0]["eligible"])

    def test_target_must_be_nearby(self):
        candidate = BehaviorPlanCandidate("talk", "interact", target_actor_id="unknown")
        result = plan_character_behaviors(
            [self.profile], {"maya": [candidate]}, awareness=self.awareness
        )
        self.assertFalse(result["plans"]["maya"][0]["eligible"])
        self.assertIn("target_not_nearby", result["plans"]["maya"][0]["reasons"])

    def test_eligible_candidates_rank_before_ineligible(self):
        candidates = [
            BehaviorPlanCandidate("blocked-high", "act", base_score=99, required_context_tags=("night",)),
            BehaviorPlanCandidate("valid-low", "wait", base_score=-2),
        ]
        result = plan_character_behaviors([self.profile], {"maya": candidates})
        self.assertEqual(result["plans"]["maya"][0]["candidate_id"], "valid-low")
        self.assertTrue(result["plans"]["maya"][0]["eligible"])

    def test_stable_authored_order_breaks_ties(self):
        candidates = [
            BehaviorPlanCandidate("first", "wait", base_score=1),
            BehaviorPlanCandidate("second", "wait", base_score=1),
        ]
        result = plan_character_behaviors([self.profile], {"maya": candidates})
        self.assertEqual([item["candidate_id"] for item in result["plans"]["maya"]],
                         ["first", "second"])

    def test_limit_is_applied_after_ranking(self):
        candidates = [
            BehaviorPlanCandidate("low", "wait", base_score=0),
            BehaviorPlanCandidate("high", "act", base_score=3),
        ]
        result = plan_character_behaviors(
            [self.profile], {"maya": candidates}, limit_per_actor=1
        )
        self.assertEqual(result["plans"]["maya"][0]["candidate_id"], "high")

    def test_missing_emotion_defaults_to_zero(self):
        candidate = BehaviorPlanCandidate("happy", "smile", required_emotions={"joy": 0.1})
        result = plan_character_behaviors([self.profile], {"maya": [candidate]})
        self.assertFalse(result["plans"]["maya"][0]["eligible"])

    def test_actor_isolation(self):
        other = PersonalityProfile("rio")
        result = plan_character_behaviors(
            [self.profile, other],
            {"maya": [BehaviorPlanCandidate("a", "wait")],
             "rio": [BehaviorPlanCandidate("b", "idle")]},
        )
        self.assertEqual(result["actor_count"], 2)
        self.assertEqual(result["candidate_count"], 2)

    def test_duplicate_profiles_rejected(self):
        with self.assertRaises(ValueError):
            plan_character_behaviors([self.profile, self.profile], {})

    def test_duplicate_candidates_rejected(self):
        candidate = BehaviorPlanCandidate("same", "wait")
        with self.assertRaises(ValueError):
            plan_character_behaviors([self.profile], {"maya": [candidate, candidate]})

    def test_invalid_emotion_channel_rejected(self):
        with self.assertRaises(ValueError):
            BehaviorPlanCandidate("bad", "act", emotion_weights={"envy": 0.5})

    def test_invalid_limit_rejected(self):
        with self.assertRaises(ValueError):
            plan_character_behaviors([self.profile], {}, limit_per_actor=-1)

    def test_wrong_actor_emotion_state_rejected(self):
        with self.assertRaises(ValueError):
            plan_character_behaviors(
                [self.profile], {}, {"maya": EmotionState("rio", 0, {})}
            )

    def test_manifest_is_detached(self):
        plan = plan_character_behaviors(
            [self.profile], {"maya": [BehaviorPlanCandidate("wait", "idle", metadata={"mood": "calm"})]}
        )
        manifest = behavior_plan_manifest(plan)
        manifest["plans"]["maya"][0]["metadata"]["mood"] = "changed"
        self.assertEqual(plan["plans"]["maya"][0]["metadata"]["mood"], "calm")

    def test_empty_candidates_are_valid(self):
        result = plan_character_behaviors([self.profile], {})
        self.assertEqual(result["candidate_count"], 0)
        self.assertEqual(result["eligible_count"], 0)


if __name__ == "__main__":
    unittest.main()
