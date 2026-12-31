"""Tests for GLB BIN payload acceptance."""
import json
import struct
import unittest

from nassaurus.qa.glb_payload_acceptance import inspect_glb_payload


def make_glb(document, payload=None):
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * ((-len(encoded)) % 4)
    chunks = struct.pack("<I4s", len(encoded), b"JSON") + encoded
    if payload is not None:
        payload += b"\x00" * ((-len(payload)) % 4)
        chunks += struct.pack("<I4s", len(payload), b"BIN\x00") + payload
    total = 12 + len(chunks)
    return struct.pack("<4sII", b"glTF", 2, total) + chunks


class GlbPayloadAcceptanceTests(unittest.TestCase):
    def doc(self, length=4, **extra):
        buffer = {"byteLength": length}
        buffer.update(extra)
        return {"asset": {"version": "2.0"}, "buffers": [buffer]}

    def test_exact_bin_length(self):
        report = inspect_glb_payload(make_glb(self.doc(), b"abcd"))
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["padding_bytes"], 0)

    def test_one_to_three_padding_bytes_allowed(self):
        for padding in (1, 2, 3):
            with self.subTest(padding=padding):
                declared = 8 - padding
                report = inspect_glb_payload(make_glb(self.doc(declared), b"abcdefgh"))
                self.assertTrue(report["valid"], report["errors"])
                self.assertEqual(report["padding_bytes"], padding)

    def test_bin_shorter_than_declared_buffer_fails(self):
        report = inspect_glb_payload(make_glb(self.doc(8), b"abcd"))
        self.assertFalse(report["valid"])
        self.assertTrue(any("shorter" in error for error in report["errors"]))

    def test_more_than_three_padding_bytes_fails(self):
        report = inspect_glb_payload(make_glb(self.doc(4), b"abcdefgh"))
        self.assertFalse(report["valid"])
        self.assertTrue(any("padding" in error for error in report["errors"]))

    def test_missing_bin_for_nonempty_buffer_fails(self):
        report = inspect_glb_payload(make_glb(self.doc(4)))
        self.assertFalse(report["valid"])

    def test_uri_is_forbidden_for_glb_buffer(self):
        report = inspect_glb_payload(make_glb(self.doc(uri="data:application/octet-stream;base64,AAAA"), b"abcd"))
        self.assertFalse(report["valid"])
        self.assertTrue(any("uri" in error for error in report["errors"]))

    def test_bin_without_buffer_fails(self):
        report = inspect_glb_payload(make_glb({"asset": {"version": "2.0"}}, b"abcd"))
        self.assertFalse(report["valid"])

    def test_invalid_magic_and_truncated_header_fail(self):
        self.assertFalse(inspect_glb_payload(b"bad").get("valid"))
        raw = bytearray(make_glb(self.doc(), b"abcd"))
        raw[0:4] = b"nope"
        self.assertFalse(inspect_glb_payload(raw)["valid"])

    def test_malformed_json_fails(self):
        raw_json = b"{bad"
        raw_json += b" " * ((-len(raw_json)) % 4)
        chunk = struct.pack("<I4s", len(raw_json), b"JSON") + raw_json
        raw = struct.pack("<4sII", b"glTF", 2, 12 + len(chunk)) + chunk
        report = inspect_glb_payload(raw)
        self.assertFalse(report["valid"])
        self.assertTrue(any("JSON" in error for error in report["errors"]))


if __name__ == "__main__":
    unittest.main()
