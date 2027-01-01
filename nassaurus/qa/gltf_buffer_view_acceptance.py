"""Validate glTF bufferView ranges against declared buffer lengths."""
from __future__ import annotations

from typing import Any


def inspect_gltf_buffer_views(document: Any) -> dict[str, Any]:
    """Validate bufferView indices, offsets, lengths, and optional byteStride.

    Bounds are checked against buffers[*].byteLength. This is a metadata/range
    gate; it does not decode accessors or prove the underlying GLB BIN payload.
    """
    errors: list[str] = []
    views_report: list[dict[str, Any]] = []
    if not isinstance(document, dict):
        return {"valid": False, "errors": ["glTF document must be an object"], "buffer_views": []}
    buffers = document.get("buffers", [])
    views = document.get("bufferViews", [])
    if not isinstance(buffers, list):
        return {"valid": False, "errors": ["buffers must be an array"], "buffer_views": []}
    if not isinstance(views, list):
        return {"valid": False, "errors": ["bufferViews must be an array"], "buffer_views": []}

    lengths: list[int | None] = []
    for index, buffer in enumerate(buffers):
        if not isinstance(buffer, dict):
            errors.append(f"buffers[{index}] must be an object")
            lengths.append(None)
            continue
        length = buffer.get("byteLength")
        if isinstance(length, bool) or not isinstance(length, int) or length < 0:
            errors.append(f"buffers[{index}].byteLength must be a non-negative integer")
            lengths.append(None)
        else:
            lengths.append(length)

    for index, view in enumerate(views):
        label = f"bufferViews[{index}]"
        if not isinstance(view, dict):
            errors.append(f"{label} must be an object")
            continue
        buffer_index = view.get("buffer")
        if isinstance(buffer_index, bool) or not isinstance(buffer_index, int) or not 0 <= buffer_index < len(lengths):
            errors.append(f"{label}.buffer must reference an existing buffer")
            continue
        offset = view.get("byteOffset", 0)
        size = view.get("byteLength")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            errors.append(f"{label}.byteOffset must be a non-negative integer")
            continue
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            errors.append(f"{label}.byteLength must be a positive integer")
            continue
        stride = view.get("byteStride")
        if stride is not None and (
            isinstance(stride, bool) or not isinstance(stride, int)
            or stride < 4 or stride > 252 or stride % 4 != 0
        ):
            errors.append(f"{label}.byteStride must be a multiple of 4 from 4 through 252")
        target = view.get("target")
        if target is not None and target not in (34962, 34963):
            errors.append(f"{label}.target must be ARRAY_BUFFER (34962) or ELEMENT_ARRAY_BUFFER (34963)")
        buffer_length = lengths[buffer_index]
        end = offset + size
        if buffer_length is not None and end > buffer_length:
            errors.append(
                f"{label} range [{offset}, {end}) exceeds buffers[{buffer_index}].byteLength {buffer_length}"
            )
        views_report.append({
            "index": index, "buffer": buffer_index, "byte_offset": offset,
            "byte_length": size, "byte_end": end, "byte_stride": stride,
            "within_declared_buffer": buffer_length is not None and end <= buffer_length,
        })
    return {"valid": not errors, "errors": errors, "buffer_views": views_report,
            "buffer_view_count": len(views_report)}
