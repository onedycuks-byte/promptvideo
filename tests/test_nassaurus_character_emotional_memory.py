import unittest

from nassaurus.core.character_emotion_evolution import EmotionBaseline, EmotionState
from nassaurus.core.character_emotional_memory import (
    MemoryEmotionMapping, RelationshipEmotionProfile, apply_emotional_context,
    compile_emotional_context, emotional_context_manifest,
)
from nassaurus.core.character_memory import CharacterMemory
from nassaurus.core.character_personality import PersonalityProfile
from nassaurus.core.character_relationships import RelationshipProfile


class CharacterEmotionalMemoryTests(unittest.TestCase):
    def setUp(self):
        self.memory = CharacterMemory(
            "mem-1", "maya", "A trusted friend helped during a storm", 4,
            importance=0.8, participants=("rio",), tags=("rescue", "friendship"),
        )
        self.personality = PersonalityProfile("maya", traits={"sensitivity": 0.8})
        self.relationship = RelationshipProfile(
            "maya", "rio", familiarity=0.7, trust=0.9, affinity=0.8, tension=0.1
        )
        self.relationship_emotion = RelationshipEmotionProfile(
            "maya", "rio",
            {"trust": {"trust": 0.4}, "tension": {"fear": -0.2, "joy": 0.1}},
        )

    def test_memory_importance_scales_authored_emotion(self):
        context = compile_emotional_context(
            "maya", (self.memory,),
            (MemoryEmotionMapping("mem-1", "maya", {"joy": 0.5}),),
        )
        self.assertAlmostEqual(context["deltas"]["joy"], 0.4)

    def test_personality_scales_memory_influence(self):
        context = compile_emotional_context(
            "maya", (self.memory,),
            (MemoryEmotionMapping("mem-1", "maya", {"joy": 0.5}),),
            personality=self.personality, trait_sensitivity={"joy": "sensitivity"},
        )
        self.assertAlmostEqual(context["deltas"]["joy"], 0.52)
        self.assertAlmostEqual(context["personality_sensitivity"]["joy"], 1.3)

    def test_relationship_influence_uses_directed_profile(self):
        context = compile_emotional_context(
            "maya", relationship=self.relationship,
            relationship_emotion=self.relationship_emotion,
        )
        self.assertAlmostEqual(context["deltas"]["trust"], 0.36)
        self.assertAlmostEqual(context["deltas"]["fear"], -0.02)

    def test_combines_memory_personality_and_relationship(self):
        context = compile_emotional_context(
            "maya", (self.memory,),
            (MemoryEmotionMapping("mem-1", "maya", {"joy": 0.5}),),
            self.personality, self.relationship, self.relationship_emotion,
            {"joy": "sensitivity"},
        )
        self.assertAlmostEqual(context["deltas"]["joy"], 0.53)
        self.assertAlmostEqual(context["deltas"]["trust"], 0.36)

    def test_apply_context_to_state(self):
        context = compile_emotional_context(
            "maya", (self.memory,),
            (MemoryEmotionMapping("mem-1", "maya", {"joy": 0.5}),),
        )
        state = EmotionState("maya", 10, {"joy": 0.2})
        baseline = EmotionBaseline("maya", {"joy": 0.1}, decay_per_second=0)
        result = apply_emotional_context(state, baseline, context)
        self.assertAlmostEqual(result["state"].values["joy"], 0.6)
        self.assertEqual(result["memory_ids"], ["mem-1"])

    def test_apply_context_decays_before_influence(self):
        context = compile_emotional_context("maya")
        state = EmotionState("maya", 10, {"joy": 0.8})
        baseline = EmotionBaseline("maya", {"joy": 0.2}, decay_per_second=0.1)
        result = apply_emotional_context(state, baseline, context, timestamp=12)
        self.assertAlmostEqual(result["state"].values["joy"], 0.68)

    def test_reject_unknown_memory_reference(self):
        with self.assertRaises(ValueError):
            compile_emotional_context(
                "maya", (), (MemoryEmotionMapping("missing", "maya", {"joy": 0.2}),)
            )

    def test_reject_cross_actor_memory(self):
        other = CharacterMemory("mem-2", "rio", "Different experience", 2)
        with self.assertRaises(ValueError):
            compile_emotional_context(
                "maya", (other,), (MemoryEmotionMapping("mem-2", "maya", {"joy": 0.2}),)
            )

    def test_reject_wrong_personality_actor(self):
        with self.assertRaises(ValueError):
            compile_emotional_context("maya", personality=PersonalityProfile("rio"))

    def test_reject_relationship_direction_mismatch(self):
        reverse = RelationshipProfile("rio", "maya", trust=0.8)
        with self.assertRaises(ValueError):
            compile_emotional_context(
                "maya", relationship=reverse, relationship_emotion=self.relationship_emotion
            )

    def test_reject_relationship_without_mapping(self):
        with self.assertRaises(ValueError):
            compile_emotional_context("maya", relationship=self.relationship)

    def test_reject_mapping_without_relationship(self):
        with self.assertRaises(ValueError):
            compile_emotional_context("maya", relationship_emotion=self.relationship_emotion)

    def test_reject_duplicate_memory_mapping(self):
        mapping = MemoryEmotionMapping("mem-1", "maya", {"joy": 0.1})
        with self.assertRaises(ValueError):
            compile_emotional_context("maya", (self.memory,), (mapping, mapping))

    def test_reject_out_of_range_delta(self):
        with self.assertRaises(ValueError):
            MemoryEmotionMapping("mem-1", "maya", {"joy": 1.5})

    def test_clamps_aggregated_influence(self):
        memory = CharacterMemory("mem-2", "maya", "Big moment", 6, importance=1)
        context = compile_emotional_context(
            "maya", (memory,), (MemoryEmotionMapping("mem-2", "maya", {"joy": 1}),)
        )
        state = EmotionState("maya", 10, {"joy": 0.9})
        result = apply_emotional_context(
            state, EmotionBaseline("maya", decay_per_second=0), context
        )
        self.assertEqual(result["state"].values["joy"], 1.0)

    def test_manifest_is_detached(self):
        context = compile_emotional_context(
            "maya", (self.memory,),
            (MemoryEmotionMapping("mem-1", "maya", {"joy": 0.5}),),
        )
        manifest = emotional_context_manifest(context)
        manifest["deltas"]["joy"] = 0
        self.assertNotEqual(context["deltas"]["joy"], 0)

    def test_empty_context_is_neutral(self):
        context = compile_emotional_context("maya")
        self.assertTrue(all(value == 0 for value in context["deltas"].values()))

    def test_context_actor_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            apply_emotional_context(
                EmotionState("rio", 0, {}), EmotionBaseline("rio"), 
                compile_emotional_context("maya"),
            )


if __name__ == "__main__":
    unittest.main()
