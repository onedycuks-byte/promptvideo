import json
import struct
import unittest

from nassaurus.core.gltf_inspector import (
    GltfInspectionError, inspect_glb, inspect_gltf_document,
)


def document():
    return {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "Rian", "mesh": 0, "skin": 0}],
        "meshes": [{"primitives": [{
            "attributes": {"POSITION": 0}, "targets": [{"POSITION": 1}],
        }]}],
        "skins": [{"joints": [0], "inverseBindMatrices": 2}],
        "accessors": [{}, {}, {}],
        "animations": [{
            "samplers": [{"input": 0, "output": 1}],
            "channels": [{"sampler": 0, "target": {"node": 0, "path": "rotation"}}],
        }],
        "buffers": [{"byteLength": 16}],
    }


def make_glb(doc):
    payload = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    chunk = struct.pack("<I4s", len(payload), b"JSON") + payload
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunk)) + chunk


class GltfInspectorTests(unittest.TestCase):
    def test_valid_document_summary(self):
        result = inspect_gltf_document(document())
        self.assertTrue(result["valid"])
        self.assertEqual(result["summary"]["nodes"], 1)
        self.assertEqual(result["summary"]["morph_targets"], 1)
        self.assertEqual(result["summary"]["animation_channels"], 1)

    def test_rejects_wrong_gltf_version(self):
        data = document()
        data["asset"]["version"] = "1.0"
        self.assertFalse(inspect_gltf_document(data)["valid"])

    def test_rejects_invalid_node_mesh_reference(self):
        data = document()
        data["nodes"][0]["mesh"] = 99
        self.assertTrue(any("nodes[0].mesh" in e for e in inspect_gltf_document(data)["errors"]))

    def test_rejects_invalid_skin_joint(self):
        data = document()
        data["skins"][0]["joints"] = [7]
        self.assertTrue(any("skins[0].joints" in e for e in inspect_gltf_document(data)["errors"]))

    def test_rejects_invalid_animation_accessor(self):
        data = document()
        data["animations"][0]["samplers"][0]["output"] = 99
        self.assertTrue(any("samplers[0].output" in e for e in inspect_gltf_document(data)["errors"]))

    def test_rejects_invalid_animation_target_path(self):
        data = document()
        data["animations"][0]["channels"][0]["target"]["path"] = "visibility"
        self.assertTrue(any("target.path" in e for e in inspect_gltf_document(data)["errors"]))

    def test_inspects_glb_json_chunk(self):
        result = inspect_glb(make_glb(document()))
        self.assertTrue(result["valid"])
        self.assertEqual(result["container"]["format"], "glb")
        self.assertEqual(result["container"]["chunks"][0]["type"], "JSON")

    def test_rejects_bad_magic_and_length(self):
        good = make_glb(document())
        with self.assertRaises(GltfInspectionError):
            inspect_glb(b"BAD!" + good[4:])
        broken = bytearray(good)
        broken[8:12] = struct.pack("<I", len(good) + 4)
        with self.assertRaises(GltfInspectionError):
            inspect_glb(broken)

    def test_rejects_truncated_chunk(self):
        good = make_glb(document())
        with self.assertRaises(GltfInspectionError):
            inspect_glb(good[:-4])

    def test_rejects_non_object_document(self):
        with self.assertRaises(GltfInspectionError):
            inspect_gltf_document([])


if __name__ == "__main__":
    unittest.main()
