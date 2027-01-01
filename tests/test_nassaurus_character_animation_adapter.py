import unittest

from nassaurus.core.character_animation_adapter import (
    CharacterAnimationAdapterError,
    bind_motion_plan,
    compile_character_animation_adapter,
    resolve_actor_character,
    resolve_character_clip,
)
from nassaurus.core.motion_orchestrator import compile_motion_plan


class CharacterAnimationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {
            "default_character_id": "legacy",
            "characters": [
                {"character_id": "legacy", "display_name": "Legacy Nassaurus",
                 "asset_uri": "characters/legacy.glb", "asset_status": "ready",
                 "joint_count": 24, "animation_clips": [
                     {"id": "idle", "name": "Idle", "duration_seconds": 2.0},
                     {"id": "walk", "name": "Walk", "duration_seconds": 1.0},
                 ]},
                {"character_id": "rocketbox", "display_name": "Rocketbox",
                 "asset_uri": "characters/rocketbox.glb", "asset_status": "ready",
                 "joint_count": 52, "animation_clips": [
                     {"id": "rb_idle", "name": "Idle", "duration_seconds": 3.0},
                     {"id": "rb_wave", "name": "Wave", "duration_seconds": 1.5},
                 ]},
            ],
        }

    def test_additive_assignments_preserve_default_and_all_characters(self):
        adapter = compile_character_animation_adapter(
            self.catalog, {"friend": "rocketbox"}
        )
        self.assertEqual(adapter["default_character_id"], "legacy")
        self.assertEqual(len(adapter["characters"]), 2)
        self.assertEqual(adapter["actor_assignments"]["friend"], "rocketbox")
        self.assertEqual(resolve_actor_character(adapter, "hero")["character_id"], "legacy")
        self.assertEqual(resolve_actor_character(adapter, "friend")["character_id"], "rocketbox")

    def test_scene_override_is_explicit_and_validated(self):
        adapter = compile_character_animation_adapter(self.catalog, {"hero": "legacy"})
        self.assertEqual(
            resolve_actor_character(adapter, "hero", "rocketbox")["character_id"],
            "rocketbox",
        )
        with self.assertRaises(CharacterAnimationAdapterError):
            resolve_actor_character(adapter, "hero", "missing")

    def test_clip_resolves_by_id_or_name(self):
        character = self.catalog["characters"][0]
        self.assertEqual(resolve_character_clip(character, "walk")["name"], "Walk")
        self.assertEqual(resolve_character_clip(character, "Walk")["id"], "walk")
        with self.assertRaises(CharacterAnimationAdapterError):
            resolve_character_clip(character, "Run")

    def test_binds_motion_plan_to_actor_specific_glb_clips(self):
        adapter = compile_character_animation_adapter(
            self.catalog, {"friend": "rocketbox"}
        )
        plan = compile_motion_plan({
            "actors": ["hero", "friend"],
            "scenes": [{"id": "s1", "duration": 5}],
            "tracks": [
                {"id": "hero-walk", "kind": "animation", "scene_id": "s1",
                 "actor_id": "hero", "start": 0, "duration": 2, "clip_id": "Walk"},
                {"id": "friend-wave", "kind": "animation", "scene_id": "s1",
                 "actor_id": "friend", "start": 2, "duration": 2, "clip_id": "rb_wave"},
            ],
        })
        bound = bind_motion_plan(adapter, plan)
        hero, friend = bound["tracks"]
        self.assertEqual(hero["character_binding"]["asset_uri"], "characters/legacy.glb")
        self.assertEqual(hero["character_binding"]["clip_name"], "Walk")
        self.assertEqual(friend["character_binding"]["character_id"], "rocketbox")
        self.assertEqual(friend["character_binding"]["clip_name"], "Wave")
        self.assertTrue(bound["character_bindings_complete"])

    def test_rejects_clip_missing_from_selected_character(self):
        adapter = compile_character_animation_adapter(
            self.catalog, {"hero": "rocketbox"}
        )
        plan = compile_motion_plan({
            "actors": ["hero"], "scenes": [{"id": "s1", "duration": 3}],
            "tracks": [{"id": "walk", "kind": "animation", "scene_id": "s1",
                        "actor_id": "hero", "start": 0, "duration": 2, "clip_id": "Walk"}],
        })
        with self.assertRaises(CharacterAnimationAdapterError):
            bind_motion_plan(adapter, plan)

    def test_rejects_unknown_assignment_and_unready_character(self):
        with self.assertRaises(CharacterAnimationAdapterError):
            compile_character_animation_adapter(self.catalog, {"hero": "ghost"})
        pending = {**self.catalog, "characters": [
            {**self.catalog["characters"][0], "asset_status": "pending_visual_review"}
        ]}
        adapter = compile_character_animation_adapter(pending)
        with self.assertRaises(CharacterAnimationAdapterError):
            resolve_actor_character(adapter, "hero")


if __name__ == "__main__":
    unittest.main()
