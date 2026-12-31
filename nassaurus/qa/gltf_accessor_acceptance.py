"""Validate glTF accessor element layouts and sparse storage ranges."""
from __future__ import annotations

from typing import Any

_COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
_COMPONENT_COUNTS = {
    "SCALAR": (1, 1), "VEC2": (1, 2), "VEC3": (1, 3), "VEC4": (1, 4),
    "MAT2": (2, 2), "MAT3": (3, 3), "MAT4": (4, 4),
}


def _integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _element_layout(type_name: str, component_size: int) -> tuple[int, int] | None:
    """Return (element byte size, component count), including matrix column padding."""
    shape = _COMPONENT_COUNTS.get(type_name)
    if shape is None:
        return None
    columns, rows = shape
    if columns == 1:
        return component_size * rows, rows
    column_bytes = rows * component_size
    column_stride = (column_bytes + 3) // 4 * 4
    return columns * column_stride, columns * rows


def inspect_gltf_accessors(document: Any) -> dict[str, Any]:
    """Check accessor metadata and byte ranges against bufferView declarations.

    This does not read/decode binary values or validate sparse index ordering.
    """
    if not isinstance(document, dict):
        return {"valid": False, "errors": ["glTF document must be an object"], "accessors": []}
    errors: list[str] = []
    reports: list[dict[str, Any]] = []
    accessors = document.get("accessors", [])
    views = document.get("bufferViews", [])
    if not isinstance(accessors, list):
        return {"valid": False, "errors": ["accessors must be an array"], "accessors": []}
    if not isinstance(views, list):
        return {"valid": False, "errors": ["bufferViews must be an array"], "accessors": []}

    def check_view_range(view_index: Any, offset: Any, byte_count: int, label: str) -> None:
        if not _integer(view_index) or not 0 <= view_index < len(views):
            errors.append(f"{label} references an invalid bufferView")
            return
        view = views[view_index]
        if not isinstance(view, dict):
            errors.append(f"{label} bufferView must be an object")
            return
        view_length = view.get("byteLength")
        if not _integer(view_length) or view_length < 0:
            errors.append(f"{label} bufferView byteLength is invalid")
            return
        if not _integer(offset) or offset < 0:
            errors.append(f"{label} byteOffset must be a non-negative integer")
            return
        end = offset + byte_count
        if end > view_length:
            errors.append(f"{label} range [{offset}, {end}) exceeds bufferView byteLength {view_length}")

    for index, accessor in enumerate(accessors):
        label = f"accessors[{index}]"
        if not isinstance(accessor, dict):
            errors.append(f"{label} must be an object")
            continue
        component_type = accessor.get("componentType")
        if not _integer(component_type) or component_type not in _COMPONENT_BYTES:
            errors.append(f"{label}.componentType is unsupported")
            continue
        component_size = _COMPONENT_BYTES[component_type]
        type_name = accessor.get("type")
        layout = _element_layout(type_name, component_size) if isinstance(type_name, str) else None
        if layout is None:
            errors.append(f"{label}.type is unsupported")
            continue
        element_size, component_count = layout
        count = accessor.get("count")
        if not _integer(count) or count <= 0:
            errors.append(f"{label}.count must be a positive integer")
            continue
        offset = accessor.get("byteOffset", 0)
        if not _integer(offset) or offset < 0:
            errors.append(f"{label}.byteOffset must be a non-negative integer")
            continue
        if offset % component_size:
            errors.append(f"{label}.byteOffset is not aligned to component size {component_size}")
        normalized = accessor.get("normalized", False)
        if not isinstance(normalized, bool):
            errors.append(f"{label}.normalized must be boolean")
        if normalized and component_type in (5125, 5126):
            errors.append(f"{label}.normalized is not allowed for componentType {component_type}")

        view_index = accessor.get("bufferView")
        if view_index is not None:
            if not _integer(view_index) or not 0 <= view_index < len(views):
                errors.append(f"{label}.bufferView references an invalid bufferView")
            else:
                view = views[view_index]
                stride = view.get("byteStride") if isinstance(view, dict) else None
                effective_stride = element_size if stride is None else stride
                if not _integer(effective_stride) or effective_stride < element_size:
                    errors.append(f"{label} effective byteStride is smaller than element size")
                else:
                    if effective_stride % component_size:
                        errors.append(f"{label} effective byteStride is not component-aligned")
                    required = (count - 1) * effective_stride + element_size
                    check_view_range(view_index, offset, required, label)
                if isinstance(view, dict):
                    view_offset = view.get("byteOffset", 0)
                    if _integer(view_offset) and (view_offset + offset) % component_size:
                        errors.append(f"{label} absolute data offset is not component-aligned")
        elif "sparse" not in accessor:
            # A missing bufferView is legal: the accessor is initialized to zero.
            pass

        sparse = accessor.get("sparse")
        sparse_report = None
        if sparse is not None:
            if not isinstance(sparse, dict):
                errors.append(f"{label}.sparse must be an object")
            else:
                sparse_count = sparse.get("count")
                if not _integer(sparse_count) or sparse_count <= 0 or sparse_count > count:
                    errors.append(f"{label}.sparse.count must be positive and no greater than accessor count")
                indices = sparse.get("indices")
                values = sparse.get("values")
                if not isinstance(indices, dict):
                    errors.append(f"{label}.sparse.indices must be an object")
                else:
                    index_type = indices.get("componentType")
                    index_size = _COMPONENT_BYTES.get(index_type) if _integer(index_type) else None
                    if index_type not in (5121, 5123, 5125):
                        errors.append(f"{label}.sparse.indices.componentType must be unsigned byte, short, or int")
                    index_offset = indices.get("byteOffset", 0)
                    if index_size is not None and _integer(sparse_count) and sparse_count > 0:
                        if _integer(index_offset) and index_offset % index_size:
                            errors.append(f"{label}.sparse.indices.byteOffset is not component-aligned")
                        check_view_range(indices.get("bufferView"), index_offset,
                                         sparse_count * index_size, f"{label}.sparse.indices")
                if not isinstance(values, dict):
                    errors.append(f"{label}.sparse.values must be an object")
                else:
                    value_offset = values.get("byteOffset", 0)
                    if _integer(sparse_count) and sparse_count > 0:
                        if _integer(value_offset) and value_offset % component_size:
                            errors.append(f"{label}.sparse.values.byteOffset is not component-aligned")
                        check_view_range(values.get("bufferView"), value_offset,
                                         sparse_count * element_size, f"{label}.sparse.values")
                sparse_report = {"count": sparse_count}

        reports.append({
            "index": index, "component_type": component_type, "component_bytes": component_size,
            "type": type_name, "count": count, "element_bytes": element_size,
            "component_count": component_count, "buffer_view": view_index,
            "sparse": sparse_report,
        })
    return {"valid": not errors, "errors": errors, "accessors": reports,
            "accessor_count": len(reports)}
