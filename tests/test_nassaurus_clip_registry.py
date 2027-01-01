import unittest
from nassaurus.core.clip_registry import ClipRegistryError, bind_acting_actions, compile_clip_registry, resolve_clip

class ClipRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = compile_clip_registry({"clips": [
            {"id": "rian_walk", "character_id": "rian", "action": "walk", "asset_ref": "characters/rian/walk.glb", "loop": True},
            {"id": "shared_idle", "character_id": "*", "action": "idle", "asset_ref": "clips/idle.glb", "loop": True},
            {"id": "rian_wave", "character_id": "rian", "action": "wave", "asset_ref": "characters/rian/wave.glb", "duration_seconds": 1.2}],
            "fallbacks": {"point": ["wave", "idle"], "react": ["idle"]}})
    def test_exact_character_clip_preferred(self):
        self.assertEqual(resolve_clip(self.registry, "rian", "walk")["id"], "rian_walk")
    def test_wildcard_clip_resolves_for_other_actor(self):
        self.assertEqual(resolve_clip(self.registry, "ibu", "idle")["id"], "shared_idle")
    def test_fallback_chain(self):
        result = resolve_clip(self.registry, "rian", "point")
        self.assertEqual(result["resolved_action"], "wave")
        self.assertTrue(result["used_fallback"])
    def test_missing_optional_returns_none(self):
        self.assertIsNone(resolve_clip(self.registry, "rian", "dance", required=False))
    def test_missing_required_raises(self):
        with self.assertRaises(ClipRegistryError): resolve_clip(self.registry, "rian", "dance")
    def test_duplicate_mapping_rejected(self):
        with self.assertRaises(ClipRegistryError):
            compile_clip_registry({"clips": [
                {"id": "a", "action": "walk", "asset_ref": "a.glb"},
                {"id": "b", "action": "walk", "asset_ref": "b.glb"}]})
    def test_invalid_duration_rejected(self):
        with self.assertRaises(ClipRegistryError):
            compile_clip_registry({"clips": [{"id": "a", "action": "walk", "asset_ref": "a.glb", "duration_seconds": 0}]})
    def test_bind_plan_preserves_timing_and_adds_clip(self):
        plan = {"actors": ["rian"], "duration": 2, "actions": [
            {"id": "a1", "actor_id": "rian", "action": "walk", "start": 0, "duration": 2}]}
        bound = bind_acting_actions(plan, self.registry)
        self.assertEqual(bound["actions"][0]["duration"], 2)
        self.assertEqual(bound["actions"][0]["clip_binding"]["id"], "rian_walk")
        self.assertTrue(bound["clip_bindings_complete"])

if __name__ == "__main__": unittest.main()
