import unittest

from nassaurus.qa.full_character_acceptance import evaluate_character_acceptance


def manifest():
    return {
        "schema_version": 1, "character_id": "fixture_actor",
        "asset": {"format": "glb", "uri": "assets/characters/fixture_actor/actor.glb"},
        "coordinate_system": {"up_axis": "Y", "forward_axis": "Z"},
        "unit_scale_meters": 1,
        "rig": {
            "bones": [{"id": "root", "parent": None, "node_name": "Root"}],
            "required_bones": ["root"],
            "morph_targets": ["mouth_open"],
        },
        "animation_clips": [{"id": "Idle", "duration_seconds": 1.0}],
    }


def gltf():
    return {
        "asset": {"version": "2.0"},
        "nodes": [{"name": "Root", "mesh": 0, "skin": 0}],
        "meshes": [{
            "extras": {"targetNames": ["mouth_open"]},
            "primitives": [{"attributes": {"POSITION": 0},
                            "targets": [{"POSITION": 1}]}],
        }],
        "skins": [{"joints": [0]}],
        "accessors": [
            {"type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"type": "SCALAR"},
        ],
        "animations": [{
            "name": "Idle",
            "samplers": [{"input": 0, "output": 1, "interpolation": "LINEAR"}],
            "channels": [{"sampler": 0, "target": {"node": 0, "path": "weights"}}],
        }],
        "scenes": [{"nodes": [0]}], "scene": 0,
    }


def registry():
    return {"clips": [{
        "id": "fixture_idle", "character_id": "fixture_actor", "action": "idle",
        "asset_ref": "assets/characters/fixture_actor/actor.glb",
        "duration_seconds": 1.0, "animation_clip_id": "Idle",
    }]}


class FullCharacterAcceptanceTests(unittest.TestCase):
    def test_complete_metadata_fixture_passes_all_gates(self):
        report = evaluate_character_acceptance(manifest(), gltf(), registry())
        self.assertTrue(report["accepted"], report["gates"])
        self.assertEqual(report["status"], "METADATA_ACCEPTED")
        self.assertTrue(all(gate["passed"] for gate in report["gates"].values()))

    def test_missing_required_bone_fails_closed(self):
        data = manifest()
        data["rig"]["bones"][0]["node_name"] = "NotPresent"
        report = evaluate_character_acceptance(data, gltf(), registry())
        self.assertFalse(report["accepted"])
        self.assertFalse(report["gates"]["bone_mapping"]["passed"])

    def test_missing_morph_target_fails_closed(self):
        data = gltf()
        data["meshes"][0]["extras"]["targetNames"] = ["different_name"]
        report = evaluate_character_acceptance(manifest(), data, registry())
        self.assertFalse(report["accepted"])
        self.assertFalse(report["gates"]["morph_binding"]["passed"])

    def test_unresolved_animation_clip_fails_closed(self):
        data = gltf()
        data["animations"][0]["name"] = "Other"
        report = evaluate_character_acceptance(manifest(), data, registry())
        self.assertFalse(report["accepted"])
        self.assertFalse(report["gates"]["gltf_animation_clips"]["passed"])

    def test_invalid_structure_stops_downstream_acceptance(self):
        data = gltf()
        data["nodes"][0]["children"] = [99]
        report = evaluate_character_acceptance(manifest(), data, registry())
        self.assertFalse(report["accepted"])
        self.assertFalse(report["gates"]["gltf_structure"]["passed"])
        self.assertNotIn("bone_mapping", report["gates"])

    def test_invalid_manifest_fails_closed(self):
        data = manifest()
        data["character_id"] = ""
        report = evaluate_character_acceptance(data, gltf(), registry())
        self.assertFalse(report["accepted"])
        self.assertFalse(report["gates"]["rig_manifest"]["passed"])


if __name__ == "__main__":
    unittest.main()
