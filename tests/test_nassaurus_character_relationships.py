import unittest

from nassaurus.core.character_relationships import (
    RelationshipProfile, SocialBehaviorCandidate, find_relationship,
    relationship_manifest, score_social_candidates, validate_relationships,
)


class CharacterRelationshipsTests(unittest.TestCase):
    def setUp(self):
        self.relation = RelationshipProfile(
            "maya", "rio", familiarity=0.8, trust=0.7, affinity=0.9,
            respect=0.6, tension=0.2, relationship_label="close_friend",
            history_tags=("saved_each_other", "shared_journey"),
        )

    def test_authored_relationship_values(self):
        self.assertEqual(self.relation.relationship_label, "close_friend")
        self.assertEqual(self.relation.trust, 0.7)

    def test_reject_self_relationship(self):
        with self.assertRaises(ValueError):
            RelationshipProfile("maya", "maya")

    def test_reject_out_of_range_dimension(self):
        with self.assertRaises(ValueError):
            RelationshipProfile("maya", "rio", trust=1.2)

    def test_reject_non_finite_dimension(self):
        with self.assertRaises(ValueError):
            RelationshipProfile("maya", "rio", affinity=float("nan"))

    def test_directed_reverse_is_independent(self):
        reverse = RelationshipProfile("rio", "maya", trust=0.1)
        self.assertEqual(find_relationship((self.relation, reverse), "rio", "maya"), reverse)
        self.assertNotEqual(self.relation.trust, reverse.trust)

    def test_duplicate_directed_pair_rejected(self):
        with self.assertRaises(ValueError):
            validate_relationships((self.relation, self.relation))

    def test_lookup_missing_pair(self):
        self.assertIsNone(find_relationship((self.relation,), "rio", "maya"))

    def test_relationship_scoring(self):
        result = score_social_candidates(self.relation, (
            SocialBehaviorCandidate("greet", relationship_weights={"affinity": 1.0}),
            SocialBehaviorCandidate("distrust", relationship_weights={"tension": 1.0}),
        ))
        self.assertEqual(result[0]["candidate_id"], "greet")
        self.assertAlmostEqual(result[0]["score"], 0.9)

    def test_history_and_context_eligibility(self):
        result = score_social_candidates(self.relation, (
            SocialBehaviorCandidate("remember", required_history_tags=("shared_journey",)),
            SocialBehaviorCandidate("unknown", required_history_tags=("betrayal",)),
            SocialBehaviorCandidate("contextual", context_tags=("night",)),
        ), context_tags=("night",))
        eligibility = {item["candidate_id"]: item["eligible"] for item in result}
        self.assertTrue(eligibility["remember"])
        self.assertFalse(eligibility["unknown"])
        self.assertTrue(eligibility["contextual"])

    def test_ineligible_candidates_rank_after_eligible(self):
        result = score_social_candidates(self.relation, (
            SocialBehaviorCandidate("ineligible", base_score=100, context_tags=("storm",)),
            SocialBehaviorCandidate("eligible", base_score=0),
        ))
        self.assertEqual(result[0]["candidate_id"], "eligible")

    def test_ties_keep_authored_order(self):
        result = score_social_candidates(self.relation, (
            SocialBehaviorCandidate("first"), SocialBehaviorCandidate("second")
        ))
        self.assertEqual([x["candidate_id"] for x in result], ["first", "second"])

    def test_duplicate_candidate_ids_rejected(self):
        with self.assertRaises(ValueError):
            score_social_candidates(self.relation, (
                SocialBehaviorCandidate("same"), SocialBehaviorCandidate("same")
            ))

    def test_empty_candidates(self):
        self.assertEqual(score_social_candidates(self.relation, ()), ())

    def test_manifest_is_detached(self):
        manifest = relationship_manifest((self.relation,))
        manifest["relationships"][0]["history_tags"].append("mutated")
        self.assertNotIn("mutated", self.relation.history_tags)

    def test_manifest_preserves_direction(self):
        reverse = RelationshipProfile("rio", "maya", trust=0.2)
        manifest = relationship_manifest((self.relation, reverse))
        self.assertEqual(manifest["relationships"][1]["source_actor_id"], "rio")


if __name__ == "__main__":
    unittest.main()
