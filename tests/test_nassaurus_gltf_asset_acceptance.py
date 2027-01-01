import json
import struct
import tempfile
import unittest
from pathlib import Path

from nassaurus.qa.gltf_asset_acceptance import inspect_character_models


def make_glb(document):
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    total = 12 + 8 + len(payload)
    return struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(payload), b"JSON") + payload


class GltfAssetAcceptanceTests(unittest.TestCase):
    def test_no_character_model_is_reported_explicitly(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_character_models(tmp)
        self.assertEqual(report["production_character_validation"], "NO_MODEL_FILES")
        self.assertFalse(report["all_structures_valid"])

    def test_valid_glb_is_structurally_inspected(self):
        document = {"asset": {"version": "2.0"}, "nodes": [], "scenes": []}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "assets" / "characters" / "bimo"
            folder.mkdir(parents=True)
            (folder / "bimo.glb").write_bytes(make_glb(document))
            report = inspect_character_models(tmp)
        self.assertEqual(report["models"][0]["status"], "STRUCTURE_VALID")
        self.assertEqual(report["models"][0]["summary"]["version"], "2.0")

    def test_invalid_glb_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "assets" / "characters" / "jaka"
            folder.mkdir(parents=True)
            (folder / "jaka.glb").write_bytes(b"invalid")
            report = inspect_character_models(tmp)
        self.assertEqual(report["models"][0]["status"], "STRUCTURE_INVALID")
        self.assertEqual(report["production_character_validation"], "INVALID_MODEL_FILES")

    def test_valid_gltf_json_is_inspected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "assets" / "characters" / "bimo"
            folder.mkdir(parents=True)
            (folder / "bimo.gltf").write_text(
                json.dumps({"asset": {"version": "2.0"}, "nodes": [], "scenes": []}),
                encoding="utf-8",
            )
            report = inspect_character_models(tmp)
        self.assertEqual(report["models"][0]["status"], "STRUCTURE_VALID")

    def test_malformed_gltf_json_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "assets" / "characters" / "bimo"
            folder.mkdir(parents=True)
            (folder / "broken.gltf").write_text("{broken", encoding="utf-8")
            report = inspect_character_models(tmp)
        self.assertEqual(report["models"][0]["status"], "STRUCTURE_INVALID")


if __name__ == "__main__":
    unittest.main()
