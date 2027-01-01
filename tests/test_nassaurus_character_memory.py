import unittest

from nassaurus.core.character_memory import (
    CharacterMemory, memory_manifest, retrieve_memories, validate_memories,
)


class CharacterMemoryTests(unittest.TestCase):
    def setUp(self):
        self.memories = (
            CharacterMemory("m1", "maya", "Rio helped Maya during the storm", 10,
                            importance=0.7, participants=("rio",), tags=("storm", "help")),
            CharacterMemory("m2", "maya", "Maya and Rio shared a journey", 20,
                            importance=0.9, participants=("rio",), tags=("journey", "trust")),
            CharacterMemory("m3", "maya", "Maya found a hidden key", 30,
                            importance=0.5, tags=("discovery",)),
            CharacterMemory("m4", "rio", "Rio remembers the journey", 25,
                            participants=("maya",), tags=("journey",)),
        )

    def test_authored_memory_fields(self):
        self.assertEqual(self.memories[0].actor_id, "maya")
        self.assertEqual(self.memories[0].summary, "Rio helped Maya during the storm")

    def test_reject_empty_identity(self):
        with self.assertRaises(ValueError):
            CharacterMemory("", "maya", "event", 1)

    def test_reject_negative_time(self):
        with self.assertRaises(ValueError):
            CharacterMemory("bad", "maya", "event", -1)

    def test_reject_non_finite_time(self):
        with self.assertRaises(ValueError):
            CharacterMemory("bad", "maya", "event", float("inf"))

    def test_reject_invalid_importance(self):
        with self.assertRaises(ValueError):
            CharacterMemory("bad", "maya", "event", 1, importance=1.5)

    def test_duplicate_memory_ids_rejected(self):
        with self.assertRaises(ValueError):
            validate_memories((self.memories[0], self.memories[0]))

    def test_actor_isolation(self):
        result = retrieve_memories(self.memories, "maya")
        self.assertEqual({item["actor_id"] for item in result}, {"maya"})
        self.assertEqual(len(result), 3)

    def test_tag_relevance_ranking(self):
        result = retrieve_memories(self.memories, "maya", query_tags=("journey",))
        self.assertEqual(result[0]["memory_id"], "m2")
        self.assertEqual(result[0]["tag_matches"], 1)

    def test_participant_filter(self):
        result = retrieve_memories(self.memories, "maya", participant_ids=("rio",))
        self.assertEqual({item["memory_id"] for item in result}, {"m1", "m2"})

    def test_combined_query_matches_either_dimension(self):
        result = retrieve_memories(
            self.memories, "maya", query_tags=("discovery",), participant_ids=("rio",)
        )
        self.assertEqual({item["memory_id"] for item in result}, {"m1", "m2", "m3"})

    def test_importance_then_recency_breaks_relevance_ties(self):
        result = retrieve_memories(self.memories, "maya", query_tags=("journey", "storm"))
        self.assertEqual(result[0]["memory_id"], "m2")

    def test_limit_and_zero_limit(self):
        self.assertEqual(len(retrieve_memories(self.memories, "maya", limit=1)), 1)
        self.assertEqual(retrieve_memories(self.memories, "maya", limit=0), ())

    def test_invalid_limit_rejected(self):
        with self.assertRaises(ValueError):
            retrieve_memories(self.memories, "maya", limit=-1)

    def test_empty_query_returns_actor_history(self):
        result = retrieve_memories(self.memories, "maya")
        self.assertEqual(len(result), 3)

    def test_no_match_returns_empty(self):
        self.assertEqual(retrieve_memories(self.memories, "maya", query_tags=("unknown",)), ())

    def test_deterministic_order(self):
        self.assertEqual(
            retrieve_memories(self.memories, "maya", query_tags=("journey", "storm")),
            retrieve_memories(self.memories, "maya", query_tags=("journey", "storm")),
        )

    def test_manifest_is_detached(self):
        manifest = memory_manifest(self.memories)
        manifest["memories"][0]["tags"].append("changed")
        self.assertNotIn("changed", self.memories[0].tags)

    def test_manifest_schema(self):
        self.assertEqual(memory_manifest(self.memories)["schema"], "nassaurus.character_memory.v1")


if __name__ == "__main__":
    unittest.main()
