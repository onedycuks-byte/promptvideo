import unittest

from nassaurus.core.rig_contract import validate_rig_manifest


def valid_manifest():
    return {
        "schema_version": 1,
        "character_id": "rian",
        "asset": {"format": "glb", "uri": "assets/characters/rian.glb"},
        "coordinate_system": {"up_axis": "Y", "forward_axis": "Z"},
        "unit_scale_meters": 1.0,
        "rig": {
            "bones": [
                {"id": "root", "parent": None},
                {"id": "hips", "parent": "root"},
                {"id": "head", "parent": "hips"},
            ],
            "required_bones": ["root", "hips", "head"],
            "morph_targets": ["mouth_open", "smile"],
        },
        "animation_clips": [{
            "id": "idle",
            "duration_seconds": 2.0,
            "source_fps": 30,
            "tracks": [
                {"target_type": "bone", "target": "head"},
                {"target_type": "morph", "target": "mouth_open"},
                {"target_type": "root", "target": "root"},
            ],
        }],
    }


class RigContractTests(unittest.TestCase):
    def test_valid_manifest(self):
        self.assertEqual(validate_rig_manifest(valid_manifest()), [])

    def test_rejects_unsafe_asset_path(self):
        data = valid_manifest()
        data["asset"]["uri"] = "../outside/rian.glb"
        self.assertTrue(any("safe repository-relative" in e for e in validate_rig_manifest(data)))

    def test_rejects_missing_parent_and_required_bone(self):
        data = valid_manifest()
        data["rig"]["bones"][1]["parent"] = "missing"
        data["rig"]["required_bones"].append("spine")
        errors = validate_rig_manifest(data)
        self.assertTrue(any("missing parent" in e for e in errors))
        self.assertTrue(any("required bone is missing" in e for e in errors))

    def test_rejects_hierarchy_cycle(self):
        data = valid_manifest()
        data["rig"]["bones"] = [
            {"id": "a", "parent": "b"},
            {"id": "b", "parent": "a"},
        ]
        data["rig"]["required_bones"] = []
        errors = validate_rig_manifest(data)
        self.assertTrue(any("cycle" in e for e in errors))

    def test_rejects_duplicate_morphs_and_clip_ids(self):
        data = valid_manifest()
        data["rig"]["morph_targets"].append("smile")
        data["animation_clips"].append({"id": "idle", "duration_seconds": 1})
        errors = validate_rig_manifest(data)
        self.assertTrue(any("morph_targets" in e for e in errors))
        self.assertTrue(any("duplicate animation clip id" in e for e in errors))

    def test_rejects_unknown_track_targets(self):
        data = valid_manifest()
        data["animation_clips"][0]["tracks"][0]["target"] = "unknown_bone"
        errors = validate_rig_manifest(data)
        self.assertTrue(any("references missing bone" in e for e in errors))

    def test_procedural_character_without_uri(self):
        data = valid_manifest()
        data["asset"] = {"format": "procedural"}
        self.assertEqual(validate_rig_manifest(data), [])

    def test_rejects_invalid_axes_and_scale(self):
        data = valid_manifest()
        data["coordinate_system"] = {"up_axis": "Y", "forward_axis": "Y"}
        data["unit_scale_meters"] = 0
        errors = validate_rig_manifest(data)
        self.assertTrue(any("must be different" in e for e in errors))
        self.assertTrue(any("positive number" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
