import unittest
from nassaurus.core.bone_mapping import BoneMappingError, build_bone_mapping

def manifest():
    return {
        "schema_version": 1, "character_id": "rian",
        "asset": {"format": "glb", "uri": "assets/rian.glb"},
        "coordinate_system": {"up_axis": "Y", "forward_axis": "Z"},
        "unit_scale_meters": 1,
        "rig": {"bones": [
            {"id": "root", "parent": None, "node_name": "Root"},
            {"id": "spine", "parent": "root", "node_name": "Spine"},
            {"id": "head", "parent": "spine", "node_name": "Head"}],
            "required_bones": ["root", "spine", "head"], "morph_targets": []},
        "animation_clips": [],
    }

def gltf():
    return {
        "asset": {"version": "2.0"},
        "nodes": [{"name": "Root", "children": [1]}, {"name": "Spine", "children": [2]},
                  {"name": "Head"}, {"name": "BodyMesh", "mesh": 0, "skin": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{}], "skins": [{"joints": [0, 1, 2]}],
        "scenes": [{"nodes": [0, 3]}], "scene": 0,
    }

class BoneMappingTests(unittest.TestCase):
    def test_maps_names_and_checks_hierarchy(self):
        result = build_bone_mapping(manifest(), gltf())
        self.assertTrue(result["valid"])
        self.assertEqual(result["mapping"], {"head": 2, "root": 0, "spine": 1})
        self.assertEqual(result["mapped_joint_count"], 3)

    def test_explicit_index_mapping(self):
        data = manifest()
        data["rig"]["bones"][0]["node_name"] = "absent"
        self.assertTrue(build_bone_mapping(data, gltf(), {"root": 0})["valid"])

    def test_rejects_missing_required_bone(self):
        data = manifest()
        data["rig"]["bones"][2]["node_name"] = "Missing"
        result = build_bone_mapping(data, gltf())
        self.assertFalse(result["valid"])
        self.assertTrue(any("required bone is unmapped" in e for e in result["errors"]))

    def test_rejects_ambiguous_node_name(self):
        data = gltf()
        data["nodes"].append({"name": "Head"})
        result = build_bone_mapping(manifest(), data)
        self.assertTrue(any("has 2 matches" in e for e in result["errors"]))

    def test_rejects_duplicate_node_mapping(self):
        result = build_bone_mapping(manifest(), gltf(), {"root": 0, "spine": 0})
        self.assertTrue(any("already mapped" in e for e in result["errors"]))

    def test_rejects_parent_hierarchy_mismatch(self):
        data = gltf()
        data["nodes"][0]["children"] = [2]
        data["nodes"][1]["children"] = []
        result = build_bone_mapping(manifest(), data)
        self.assertTrue(any("expected glTF parent" in e for e in result["errors"]))

    def test_rejects_required_bone_outside_skin_joints(self):
        data = gltf()
        data["skins"][0]["joints"] = [0, 1]
        result = build_bone_mapping(manifest(), data)
        self.assertTrue(any("is not a joint" in e for e in result["errors"]))

    def test_rejects_invalid_gltf_before_mapping(self):
        data = gltf()
        data["nodes"][0]["children"] = [99]
        with self.assertRaises(BoneMappingError):
            build_bone_mapping(manifest(), data)

    def test_rejects_invalid_manifest(self):
        data = manifest()
        data["rig"]["bones"][0]["id"] = ""
        with self.assertRaises(BoneMappingError):
            build_bone_mapping(data, gltf())

    def test_rejects_boolean_as_index(self):
        result = build_bone_mapping(manifest(), gltf(), {"root": True})
        self.assertTrue(any("boolean is not a valid node index" in e for e in result["errors"]))

if __name__ == "__main__":
    unittest.main()
