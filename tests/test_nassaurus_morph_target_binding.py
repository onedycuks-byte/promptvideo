import unittest
from nassaurus.core.morph_target_binding import MorphBindingError, build_morph_target_binding

def manifest():
    return {"schema_version": 1, "character_id": "rian",
            "asset": {"format": "glb", "uri": "assets/rian.glb"},
            "coordinate_system": {"up_axis": "Y", "forward_axis": "Z"},
            "unit_scale_meters": 1,
            "rig": {"bones": [{"id": "root", "parent": None}],
                    "required_bones": ["root"],
                    "morph_targets": ["mouth_open", "smile"]},
            "animation_clips": []}

def gltf():
    return {"asset": {"version": "2.0"},
            "meshes": [{"extras": {"targetNames": ["mouth_open", "smile"]},
                        "primitives": [{"attributes": {"POSITION": 0},
                                        "targets": [{"POSITION": 1}, {"POSITION": 2}]}]}],
            "nodes": [{"name": "Root"}], "accessors": [{}, {}, {}],
            "scenes": [{"nodes": [0]}], "scene": 0}

class MorphBindingTests(unittest.TestCase):
    def test_resolves_named_targets(self):
        result = build_morph_target_binding(manifest(), gltf())
        self.assertTrue(result["valid"])
        self.assertEqual(result["mapping"], {"mouth_open": 0, "smile": 1})

    def test_explicit_index_override(self):
        result = build_morph_target_binding(manifest(), gltf(), {"mouth_open": 1})
        self.assertTrue(result["valid"])
        self.assertEqual(result["mapping"]["mouth_open"], 1)

    def test_rejects_missing_name(self):
        data = gltf()
        data["meshes"][0]["extras"]["targetNames"][0] = "jaw_drop"
        result = build_morph_target_binding(manifest(), data)
        self.assertFalse(result["valid"])
        self.assertTrue(any("mouth_open" in e for e in result["errors"]))

    def test_rejects_duplicate_ambiguous_index_across_meshes(self):
        data = gltf()
        data["meshes"].append({"extras": {"targetNames": ["smile", "mouth_open"]},
                               "primitives": [{"attributes": {"POSITION": 0},
                                               "targets": [{"POSITION": 1}, {"POSITION": 2}]}]})
        result = build_morph_target_binding(manifest(), data)
        self.assertFalse(result["valid"])
        self.assertTrue(any("resolves to 2 indices" in e for e in result["errors"]))

    def test_rejects_target_names_count_mismatch(self):
        data = gltf()
        data["meshes"][0]["extras"]["targetNames"] = ["mouth_open"]
        result = build_morph_target_binding(manifest(), data)
        self.assertFalse(result["valid"])

    def test_rejects_mesh_primitive_count_mismatch(self):
        data = gltf()
        data["meshes"][0]["primitives"].append({"attributes": {"POSITION": 0}, "targets": []})
        result = build_morph_target_binding(manifest(), data)
        self.assertFalse(result["valid"])

    def test_rejects_invalid_manifest(self):
        data = manifest()
        data["rig"]["morph_targets"] = ["", ""]
        with self.assertRaises(MorphBindingError):
            build_morph_target_binding(data, gltf())

    def test_rejects_explicit_index_outside_mesh_target_range(self):
        result = build_morph_target_binding(manifest(), gltf(), {"mouth_open": 4})
        self.assertFalse(result["valid"])
        self.assertTrue(any("outside one or more mesh target ranges" in e for e in result["errors"]))

    def test_allows_unresolved_optional_targets_when_not_required(self):
        data = gltf()
        data["meshes"][0]["extras"]["targetNames"] = ["smile", "blink"]
        result = build_morph_target_binding(manifest(), data, require_all=False)
        self.assertTrue(result["valid"])
        self.assertEqual(result["unresolved"], ["mouth_open"])

if __name__ == "__main__":
    unittest.main()
