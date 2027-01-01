import unittest

from nassaurus.qa.gltf_buffer_view_acceptance import inspect_gltf_buffer_views


class GltfBufferViewAcceptanceTests(unittest.TestCase):
    def test_valid_view_at_buffer_start(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 16}],
            "bufferViews": [{"buffer": 0, "byteLength": 16}],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_valid_view_with_offset(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 20}],
            "bufferViews": [{"buffer": 0, "byteOffset": 4, "byteLength": 16}],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_rejects_range_past_buffer_end(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 10}],
            "bufferViews": [{"buffer": 0, "byteOffset": 8, "byteLength": 4}],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("exceeds" in error for error in report["errors"]))

    def test_rejects_unknown_buffer_index(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 10}],
            "bufferViews": [{"buffer": 1, "byteLength": 4}],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("existing buffer" in error for error in report["errors"]))

    def test_rejects_negative_offset(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 10}],
            "bufferViews": [{"buffer": 0, "byteOffset": -1, "byteLength": 4}],
        })
        self.assertFalse(report["valid"])

    def test_rejects_zero_length(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 10}],
            "bufferViews": [{"buffer": 0, "byteLength": 0}],
        })
        self.assertFalse(report["valid"])

    def test_validates_stride(self):
        valid = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 32}],
            "bufferViews": [{"buffer": 0, "byteLength": 32, "byteStride": 16}],
        })
        invalid = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 32}],
            "bufferViews": [{"buffer": 0, "byteLength": 32, "byteStride": 6}],
        })
        self.assertTrue(valid["valid"], valid["errors"])
        self.assertFalse(invalid["valid"])

    def test_rejects_invalid_target(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": 8}],
            "bufferViews": [{"buffer": 0, "byteLength": 8, "target": 123}],
        })
        self.assertFalse(report["valid"])

    def test_rejects_boolean_numeric_fields(self):
        report = inspect_gltf_buffer_views({
            "buffers": [{"byteLength": True}],
            "bufferViews": [{"buffer": 0, "byteLength": True}],
        })
        self.assertFalse(report["valid"])


if __name__ == "__main__":
    unittest.main()
