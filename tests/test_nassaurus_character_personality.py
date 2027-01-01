import unittest

from nassaurus.core.character_personality import (
    BehaviorCandidate, PersonalityProfile, ResponseStyle,
    personality_manifest, score_behavior_candidates, validate_profiles,
)


class CharacterPersonalityTests(unittest.TestCase):
    def setUp(self):
        self.profile = PersonalityProfile(
            "hero", traits={"curiosity": 0.9, "caution": 0.2},
            tendencies={"explore": 0.7},
            response_style=ResponseStyle("warm", "concise", 0.6, 0.9),
            preferences=("helpful",), avoidances=("reckless",),
        )

    def test_profile_accepts_authored_values(self):
        self.assertEqual(self.profile.actor_id, "hero")
        self.assertEqual(self.profile.traits["curiosity"], 0.9)

    def test_rejects_out_of_range_trait(self):
        with self.assertRaises(ValueError):
            PersonalityProfile("x", traits={"curiosity": 1.1})

    def test_rejects_non_finite_trait(self):
        with self.assertRaises(ValueError):
            PersonalityProfile("x", traits={"curiosity": float("nan")})

    def test_rejects_duplicate_actor_ids(self):
        with self.assertRaises(ValueError):
            validate_profiles((self.profile, self.profile))

    def test_trait_and_tendency_scoring(self):
        candidates = (
            BehaviorCandidate("look", trait_weights={"curiosity": 1.0}),
            BehaviorCandidate("explore", tendency="explore"),
        )
        result = score_behavior_candidates(self.profile, candidates)
        self.assertEqual(result[0]["candidate_id"], "look")
        self.assertAlmostEqual(result[0]["score"], 0.9)

    def test_preference_bonus_and_avoidance_penalty(self):
        candidates = (
            BehaviorCandidate("help", context_tags=("helpful",)),
            BehaviorCandidate("risk", context_tags=("reckless",)),
        )
        result = score_behavior_candidates(
            self.profile, candidates, context_tags=("helpful", "reckless")
        )
        self.assertEqual(result[0]["candidate_id"], "help")
        self.assertEqual(result[0]["matched_preferences"], ("helpful",))
        self.assertEqual(result[1]["matched_avoidances"], ("reckless",))

    def test_ties_keep_authored_order(self):
        result = score_behavior_candidates(self.profile, (
            BehaviorCandidate("first"), BehaviorCandidate("second")
        ))
        self.assertEqual([item["candidate_id"] for item in result], ["first", "second"])

    def test_empty_candidates(self):
        self.assertEqual(score_behavior_candidates(self.profile, ()), ())

    def test_duplicate_candidate_ids_rejected(self):
        with self.assertRaises(ValueError):
            score_behavior_candidates(self.profile, (
                BehaviorCandidate("same"), BehaviorCandidate("same")
            ))

    def test_unknown_traits_contribute_zero(self):
        result = score_behavior_candidates(
            self.profile, (BehaviorCandidate("x", trait_weights={"unknown": 1.0}),)
        )
        self.assertEqual(result[0]["score"], 0.0)

    def test_manifest_is_detached(self):
        manifest = personality_manifest((self.profile,))
        manifest["profiles"][0]["traits"]["curiosity"] = 0.0
        self.assertEqual(self.profile.traits["curiosity"], 0.9)

    def test_manifest_schema_and_style(self):
        manifest = personality_manifest((self.profile,))
        self.assertEqual(manifest["schema"], "nassaurus.character_personality.v1")
        self.assertEqual(manifest["profiles"][0]["response_style"]["tone"], "warm")

    def test_scoring_is_deterministic(self):
        candidates = (BehaviorCandidate("a", base_score=1), BehaviorCandidate("b", base_score=2))
        self.assertEqual(
            score_behavior_candidates(self.profile, candidates),
            score_behavior_candidates(self.profile, candidates),
        )


if __name__ == "__main__":
    unittest.main()
