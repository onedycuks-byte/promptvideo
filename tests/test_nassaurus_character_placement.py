import math
import unittest
from nassaurus.core.character_placement import (
    CharacterPlacementError, compile_character_placement_plan,
    sample_character_placements, to_character_placement_manifest,
)

class CharacterPlacementTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["hero", "friend"],
            "scenes": [{"id": "s1", "duration": 6}, {"id": "s2", "start": 6, "duration": 4}],
            "tracks": [
                {"id": "hero_move", "scene_id": "s1", "actor_id": "hero", "keyframes": [
                    {"at": 0, "position": [0, 0, 0], "rotation": [0, 0, 0]},
                    {"at": 2, "position": [2, 0, 0], "rotation": [0, math.pi, 0]}]},
                {"id": "friend_place", "scene_id": "s1", "actor_id": "friend", "keyframes": [
                    {"at": 0, "position": [0, 0, 3], "look_at_actor_id": "hero"}]}
            ]}

    def test_compile_and_sample_interpolated_positions_and_rotations(self):
        compiled = compile_character_placement_plan(self.plan)
        sample = sample_character_placements(compiled, 1)
        hero = next(x for x in sample["placements"] if x["actor_id"] == "hero")
        self.assertEqual(hero["position"], [1.0, 0.0, 0.0])
        self.assertAlmostEqual(abs(hero["rotation"][1]), math.pi / 2)
        friend = next(x for x in sample["placements"] if x["actor_id"] == "friend")
        self.assertEqual(friend["look_at_actor_id"], "hero")

    def test_scene_local_time_maps_to_global_time(self):
        plan = {"actors": ["hero"], "scenes": [{"id": "s1", "duration": 2},
            {"id": "s2", "start": 4, "duration": 3}],
            "tracks": [{"id": "p", "scene_id": "s2", "actor_id": "hero",
                "keyframes": [{"at": 0, "position": [1, 0, 0]}]}]}
        compiled = compile_character_placement_plan(plan)
        self.assertEqual(sample_character_placements(compiled, 3)["placements"], [])
        self.assertEqual(sample_character_placements(compiled, 4)["placements"][0]["position"], [1.0, 0.0, 0.0])

    def test_rejects_unknown_actor_or_facing_target(self):
        for changes in [{"actor_id": "ghost"}, {"keyframes": [{"at": 0, "look_at_actor_id": "ghost"}]},
                        {"keyframes": [{"at": 0, "look_at_actor_id": "friend"}]}]:
            bad_track = {**self.plan["tracks"][1], **changes}
            with self.assertRaises(CharacterPlacementError):
                compile_character_placement_plan({**self.plan, "tracks": [bad_track]})

    def test_rejects_non_finite_coordinates_and_unsorted_keyframes(self):
        for frames in [
            [{"at": 0, "position": [0, float("nan"), 0]}],
            [{"at": 2, "position": [0, 0, 0]}, {"at": 1, "position": [1, 0, 0]}],
            [{"at": 7, "position": [0, 0, 0]}],
        ]:
            with self.assertRaises(CharacterPlacementError):
                compile_character_placement_plan({**self.plan, "tracks": [
                    {**self.plan["tracks"][0], "keyframes": frames}]})

    def test_manifest_is_renderer_neutral(self):
        manifest = to_character_placement_manifest(compile_character_placement_plan(self.plan))
        self.assertEqual(manifest["schema"], "nassaurus.character-placement.v1")
        self.assertNotIn("render", manifest)

if __name__ == "__main__":
    unittest.main()
