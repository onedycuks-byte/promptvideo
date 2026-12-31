import unittest

from nassaurus.core.asset_clip_compatibility import (
    CompatibilityError, validate_asset_clip_compatibility,
)


def manifest():
    return {
        "schema_version": 1, "character_id": "rian",
        "asset": {"format": "glb", "uri": "assets/rian.glb"},
        "coordinate_system": {"up_axis": "Y", "forward_axis": "Z"},
        "unit_scale_meters": 1.0,
        "rig": {
            "bones": [{"id": "root", "parent": None}, {"id": "head", "parent": "root"}],
            "required_bones": ["root", "head"], "morph_targets": ["mouth_open"],
        },
        "animation_clips": [{
            "id": "walk_clip", "duration_seconds": 2.0,
            "asset_uri": "assets/rian_walk.glb",
            "tracks": [{"target_type": "bone", "target": "head"}],
        }],
    }


def registry():
    return {"clips": [{
        "id": "rian_walk", "character_id": "rian", "action": "walk",
        "asset_ref": "assets/rian_walk.glb", "animation_clip_id": "walk_clip",
        "duration_seconds": 2.0, "loop": True,
    }]}


class AssetClipCompatibilityTests(unittest.TestCase):
    def test_valid_manifest_and_clip_binding(self):
        plan = {"actors": ["rian"], "duration": 2, "actions": [
            {"id": "walk-1", "actor_id": "rian", "action": "walk", "start": 0, "duration": 2}]}
        result = validate_asset_clip_compatibility([manifest()], registry(), plan)
        self.assertTrue(result["compatible"])
        self.assertTrue(result["acting_plan_bound"])
        self.assertEqual(result["bound_acting_plan"]["actions"][0]["clip_binding"]["id"], "rian_walk")

    def test_rejects_missing_character_manifest(self):
        data = {"clips": [{"id": "x", "character_id": "sita", "action": "walk", "asset_ref": "assets/sita.glb"}]}
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertFalse(result["compatible"])
        self.assertTrue(any("no rig manifest" in item for item in result["errors"]))

    def test_rejects_unknown_animation_clip_id(self):
        data = registry()
        data["clips"][0]["animation_clip_id"] = "missing"
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertTrue(any("animation_clip_id not found" in item for item in result["errors"]))

    def test_rejects_asset_mismatch(self):
        data = registry()
        data["clips"][0]["asset_ref"] = "assets/other.glb"
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertTrue(any("does not match" in item for item in result["errors"]))

    def test_rejects_duration_mismatch(self):
        data = registry()
        data["clips"][0]["duration_seconds"] = 3
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertTrue(any("duration_seconds disagrees" in item for item in result["errors"]))

    def test_warns_for_unlinked_separate_asset(self):
        data = registry()
        data["clips"][0].pop("animation_clip_id")
        data["clips"][0]["asset_ref"] = "assets/separate.glb"
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertTrue(result["compatible"])
        self.assertTrue(any("no animation_clip_id" in item for item in result["warnings"]))

    def test_wildcard_clip_is_reported_as_unverified(self):
        data = {"clips": [{"id": "shared", "character_id": "*", "action": "idle", "asset_ref": "clips/idle.glb"}]}
        result = validate_asset_clip_compatibility([manifest()], data)
        self.assertTrue(result["compatible"])
        self.assertTrue(any("wildcard clip" in item for item in result["warnings"]))

    def test_invalid_manifest_collection_rejected(self):
        with self.assertRaises(CompatibilityError):
            validate_asset_clip_compatibility([], registry())


if __name__ == "__main__":
    unittest.main()
