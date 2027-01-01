import unittest

from nassaurus.qa.gltf_accessor_acceptance import inspect_gltf_accessors


class GltfAccessorAcceptanceTests(unittest.TestCase):
    def test_valid_scalar_accessor(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 12}],
            "accessors": [{"bufferView": 0, "componentType": 5126,
                           "count": 3, "type": "SCALAR"}],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_valid_vec3_accessor_with_exact_bounds(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 36}],
            "accessors": [{"bufferView": 0, "componentType": 5126,
                           "count": 3, "type": "VEC3"}],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_rejects_accessor_past_buffer_view(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 20}],
            "accessors": [{"bufferView": 0, "byteOffset": 8,
                           "componentType": 5126, "count": 2, "type": "VEC3"}],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("exceeds bufferView" in e for e in report["errors"]))

    def test_rejects_unsupported_component_type(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 4}],
            "accessors": [{"bufferView": 0, "componentType": 9999,
                           "count": 1, "type": "SCALAR"}],
        })
        self.assertFalse(report["valid"])

    def test_rejects_invalid_type_and_count(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 4}],
            "accessors": [{"bufferView": 0, "componentType": 5126,
                           "count": 0, "type": "VEC5"}],
        })
        self.assertFalse(report["valid"])

    def test_checks_component_alignment(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteOffset": 1, "byteLength": 12}],
            "accessors": [{"bufferView": 0, "byteOffset": 1,
                           "componentType": 5126, "count": 1, "type": "SCALAR"}],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("aligned" in e for e in report["errors"]))

    def test_checks_byte_stride(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 64, "byteStride": 8}],
            "accessors": [{"bufferView": 0, "componentType": 5126,
                           "count": 3, "type": "VEC3"}],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("smaller than element size" in e for e in report["errors"]))

    def test_accepts_zero_initialized_accessor_without_buffer_view(self):
        report = inspect_gltf_accessors({
            "accessors": [{"componentType": 5126, "count": 4, "type": "VEC3"}],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_valid_sparse_accessor(self):
        report = inspect_gltf_accessors({
            "bufferViews": [
                {"buffer": 0, "byteLength": 8},
                {"buffer": 0, "byteLength": 32},
            ],
            "accessors": [{
                "componentType": 5126, "count": 4, "type": "VEC2",
                "sparse": {
                    "count": 2,
                    "indices": {"bufferView": 0, "componentType": 5121},
                    "values": {"bufferView": 1},
                },
            }],
        })
        self.assertTrue(report["valid"], report["errors"])

    def test_rejects_sparse_index_range_overflow(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 1}, {"buffer": 0, "byteLength": 32}],
            "accessors": [{
                "componentType": 5126, "count": 4, "type": "VEC2",
                "sparse": {
                    "count": 2,
                    "indices": {"bufferView": 0, "componentType": 5121},
                    "values": {"bufferView": 1},
                },
            }],
        })
        self.assertFalse(report["valid"])
        self.assertTrue(any("sparse.indices" in e and "exceeds" in e for e in report["errors"]))

    def test_rejects_sparse_count_over_accessor_count(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 16}],
            "accessors": [{
                "componentType": 5126, "count": 1, "type": "SCALAR",
                "sparse": {
                    "count": 2,
                    "indices": {"bufferView": 0, "componentType": 5121},
                    "values": {"bufferView": 0},
                },
            }],
        })
        self.assertFalse(report["valid"])

    def test_matrix_layout_includes_column_padding(self):
        report = inspect_gltf_accessors({
            "bufferViews": [{"buffer": 0, "byteLength": 24}],
            "accessors": [{"bufferView": 0, "componentType": 5121,
                           "count": 2, "type": "MAT3"}],
        })
        # MAT3 with byte components uses 12 bytes per matrix due 4-byte column alignment.
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["accessors"][0]["element_bytes"], 12)


if __name__ == "__main__":
    unittest.main()
