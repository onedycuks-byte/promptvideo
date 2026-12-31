"""Validate GLB v2 BIN chunk association and declared buffer payload length."""
from __future__ import annotations

import json
import struct
from typing import Any


def inspect_glb_payload(data: bytes | bytearray | memoryview) -> dict[str, Any]:
    """Validate GLB JSON/BIN chunk association without decoding accessor values.

    GLB permits one URI-less buffer backed by the optional BIN chunk. The BIN
    chunk may contain at most three padding bytes beyond buffers[0].byteLength.
    """
    errors: list[str] = []
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return {"valid": False, "errors": ["GLB input must be bytes"], "bin_byte_length": None}
    raw = bytes(data)
    if len(raw) < 12:
        return {"valid": False, "errors": ["GLB header is truncated"], "bin_byte_length": None}
    magic, version, total_length = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF":
        errors.append("invalid GLB magic")
    if version != 2:
        errors.append("GLB version must be 2")
    if total_length != len(raw):
        errors.append("GLB declared length does not match input length")
    if errors:
        return {"valid": False, "errors": errors, "bin_byte_length": None}

    chunks: list[tuple[bytes, bytes]] = []
    offset = 12
    while offset < len(raw):
        if offset + 8 > len(raw):
            errors.append("GLB chunk header is truncated")
            break
        length, kind = struct.unpack_from("<I4s", raw, offset)
        offset += 8
        end = offset + length
        if length % 4:
            errors.append("GLB chunk length must be 4-byte aligned")
        if end > len(raw):
            errors.append("GLB chunk exceeds container length")
            break
        chunks.append((kind, raw[offset:end]))
        offset = end
    if offset != len(raw):
        errors.append("GLB chunks do not end at container boundary")
    if not chunks or chunks[0][0] != b"JSON":
        errors.append("GLB must begin with JSON chunk")
    if sum(kind == b"JSON" for kind, _ in chunks) != 1:
        errors.append("GLB must contain exactly one JSON chunk")
    if any(kind not in (b"JSON", b"BIN\\x00") for kind, _ in chunks):
        errors.append("GLB contains an unsupported chunk type")
    if len(chunks) > 2 or (len(chunks) == 2 and chunks[1][0] != b"BIN\\x00"):
        errors.append("GLB BIN chunk, when present, must follow JSON and be unique")

    document = None
    if chunks and chunks[0][0] == b"JSON":
        try:
            document = json.loads(chunks[0][1].decode("utf-8").rstrip(" \\t\\r\\n\\x00"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"GLB JSON chunk is invalid: {exc}")

    bin_payload = chunks[1][1] if len(chunks) > 1 and chunks[1][0] == b"BIN\\x00" else None
    bin_length = len(bin_payload) if bin_payload is not None else None
    if document is not None:
        if not isinstance(document, dict):
            errors.append("GLB JSON document must be an object")
        else:
            buffers = document.get("buffers", [])
            if not isinstance(buffers, list):
                errors.append("buffers must be an array")
            elif len(buffers) > 1:
                errors.append("GLB may contain at most one URI-less buffer")
            elif buffers:
                buffer = buffers[0]
                if not isinstance(buffer, dict):
                    errors.append("buffers[0] must be an object")
                else:
                    if "uri" in buffer:
                        errors.append("GLB buffers[0] must not define uri")
                    declared = buffer.get("byteLength")
                    if isinstance(declared, bool) or not isinstance(declared, int) or declared < 0:
                        errors.append("buffers[0].byteLength must be a non-negative integer")
                    elif declared == 0:
                        if bin_payload is not None and bin_length != 0:
                            errors.append("zero-length GLB buffer must not have a non-empty BIN chunk")
                    elif bin_payload is None:
                        errors.append("GLB buffer requires a BIN chunk")
                    elif bin_length < declared:
                        errors.append("GLB BIN chunk is shorter than buffers[0].byteLength")
                    elif bin_length - declared > 3:
                        errors.append("GLB BIN chunk has more than three padding bytes")
            elif bin_payload is not None:
                errors.append("GLB BIN chunk exists without buffers[0]")

    return {
        "valid": not errors,
        "errors": errors,
        "buffer_count": len(document.get("buffers", [])) if isinstance(document, dict) and isinstance(document.get("buffers", []), list) else None,
        "declared_byte_length": (
            document["buffers"][0].get("byteLength")
            if isinstance(document, dict) and isinstance(document.get("buffers"), list)
            and document["buffers"] and isinstance(document["buffers"][0], dict)
            else None
        ),
        "bin_byte_length": bin_length,
        "padding_bytes": (
            bin_length - document["buffers"][0]["byteLength"]
            if isinstance(document, dict) and isinstance(document.get("buffers"), list)
            and document["buffers"] and isinstance(document["buffers"][0], dict)
            and isinstance(document["buffers"][0].get("byteLength"), int)
            and bin_length is not None else None
        ),
        "document": document,
    }
