import unittest

from nassaurus.core.character_emotion_evolution import (
    EmotionBaseline, EmotionEventRule, EmotionState, emotion_state_manifest,
    evolve_emotion_state, validate_emotion_rules,
)


class CharacterEmotionEvolutionTests(unittest.TestCase):
    def setUp(self):
        self.baseline = EmotionBaseline(
            "maya", values={"joy": 0.2, "trust": 0.4}, decay_per_second=0.1
        )
        self.state = EmotionState(
            "maya", 10, {"joy": 0.8, "trust": 0.8, "fear": 0.5}
        )

    def test_authored_state_values(self):
        self.assertEqual(self.state.values["joy"], 0.8)
        self.assertEqual(self.baseline.values["trust"], 0.4)

    def test_reject_actor_mismatch(self):
        with self.assertRaises(ValueError):
            evolve_emotion_state(self.state, EmotionBaseline("rio"))

    def test_reject_invalid_channel(self):
        with self.assertRaises(ValueError):
            EmotionState("maya", 1, {"envy": 0.5})

    def test_reject_out_of_range_value(self):
        with self.assertRaises(ValueError):
            EmotionBaseline("maya", values={"joy": 1.2})

    def test_reject_negative_timestamp(self):
        with self.assertRaises(ValueError):
            EmotionState("maya", -1, {})

    def test_reject_non_finite_decay(self):
        with self.assertRaises(ValueError):
            EmotionBaseline("maya", decay_per_second=float("nan"))

    def test_decay_moves_toward_baseline(self):
        result = evolve_emotion_state(self.state, self.baseline, timestamp=12)["state"]
        self.assertAlmostEqual(result.values["joy"], 0.68)
        self.assertAlmostEqual(result.values["trust"], 0.72)
        self.assertAlmostEqual(result.values["fear"], 0.4)

    def test_event_rule_changes_emotion(self):
        rule = EmotionEventRule("r1", "betrayal", {"trust": -0.5, "anger": 0.4})
        result = evolve_emotion_state(
            self.state, self.baseline, (rule,), {"name": "betrayal"}, 10
        )
        self.assertAlmostEqual(result["state"].values["trust"], 0.3)
        self.assertAlmostEqual(result["state"].values["anger"], 0.4)
        self.assertEqual(result["applied_rule_ids"], ["r1"])

    def test_targeted_rule_only_affects_matching_actor(self):
        rule = EmotionEventRule("r1", "praise", {"joy": 0.2}, target_actor_id="rio")
        result = evolve_emotion_state(
            self.state, self.baseline, (rule,), {"name": "praise"}, 10
        )
        self.assertEqual(result["applied_rule_ids"], [])

    def test_clamps_event_delta_to_unit_range(self):
        rule = EmotionEventRule("r1", "victory", {"joy": 0.8})
        result = evolve_emotion_state(
            self.state, self.baseline, (rule,), {"name": "victory"}, 10
        )
        self.assertEqual(result["state"].values["joy"], 1.0)

    def test_reject_backward_time(self):
        with self.assertRaises(ValueError):
            evolve_emotion_state(self.state, self.baseline, timestamp=9)

    def test_duplicate_rules_rejected(self):
        rule = EmotionEventRule("same", "event", {"joy": 0.1})
        with self.assertRaises(ValueError):
            validate_emotion_rules((rule, rule))

    def test_empty_event_does_not_apply_rules(self):
        rule = EmotionEventRule("r1", "event", {"joy": 0.2})
        result = evolve_emotion_state(self.state, self.baseline, (rule,), timestamp=10)
        self.assertEqual(result["applied_rule_ids"], [])

    def test_deterministic_replay(self):
        rule = EmotionEventRule("r1", "event", {"joy": -0.1})
        first = evolve_emotion_state(self.state, self.baseline, (rule,), {"name": "event"}, 12)
        second = evolve_emotion_state(self.state, self.baseline, (rule,), {"name": "event"}, 12)
        self.assertEqual(first["state"], second["state"])

    def test_manifest_is_detached(self):
        manifest = emotion_state_manifest(self.state, self.baseline)
        manifest["values"]["joy"] = 0.0
        self.assertEqual(self.state.values["joy"], 0.8)

    def test_manifest_schema(self):
        self.assertEqual(
            emotion_state_manifest(self.state, self.baseline)["schema"],
            "nassaurus.character_emotion_state.v1",
        )


if __name__ == "__main__":
    unittest.main()
