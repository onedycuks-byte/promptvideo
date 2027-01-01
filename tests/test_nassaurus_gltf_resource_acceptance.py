import tempfile
import unittest
from pathlib import Path

from nassaurus.qa.gltf_resource_acceptance import inspect_gltf_resources


class GltfResourceAcceptanceTests(unittest.TestCase):
    def test_existing_external_buffer_and_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "mesh.bin").write_bytes(b"buffer")
            (root / "texture.png").write_bytes(b"image")
            doc = {"buffers": [{"uri": "mesh.bin", "byteLength": 6}],
                   "images": [{"uri": "texture.png"}]}
            report = inspect_gltf_resources(doc, root / "actor.gltf")
            self.assertTrue(report["valid"], report["errors"])
            self.assertEqual(report["external_found"], 2)

    def test_external_buffer_byte_length_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "mesh.bin").write_bytes(b"12345")
            report = inspect_gltf_resources(
                {"buffers": [{"uri": "mesh.bin", "byteLength": 4}]},
                root / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("does not match byteLength" in e for e in report["errors"]))

    def test_missing_external_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"buffers": [{"uri": "missing.bin", "byteLength": 10}]},
                Path(tmp) / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("missing" in e for e in report["errors"]))

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"buffers": [{"uri": "../outside.bin", "byteLength": 1}]},
                Path(tmp) / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("escapes" in e for e in report["errors"]))

    def test_accepts_valid_embedded_data_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"buffers": [{"uri": "data:application/octet-stream;base64,YWJj",
                              "byteLength": 3}]},
                Path(tmp) / "actor.gltf")
            self.assertTrue(report["valid"], report["errors"])
            self.assertEqual(report["embedded_count"], 1)

    def test_rejects_embedded_buffer_byte_length_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"buffers": [{"uri": "data:application/octet-stream;base64,YWJj",
                              "byteLength": 4}]},
                Path(tmp) / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("does not match byteLength" in e for e in report["errors"]))

    def test_rejects_buffer_without_uri_in_standalone_gltf(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"buffers": [{"byteLength": 3}]}, Path(tmp) / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("has no URI" in e for e in report["errors"]))

    def test_rejects_remote_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"images": [{"uri": "https://example.com/texture.png"}]},
                Path(tmp) / "actor.gltf")
            self.assertFalse(report["valid"])
            self.assertTrue(any("relative path" in e for e in report["errors"]))

    def test_accepts_buffer_view_image_without_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = inspect_gltf_resources(
                {"images": [{"bufferView": 0, "mimeType": "image/png"}]},
                Path(tmp) / "actor.gltf")
            self.assertTrue(report["valid"], report["errors"])


if __name__ == "__main__":
    unittest.main()
