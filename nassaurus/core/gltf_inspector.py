"""Structural glTF 2.0 / GLB inspection without a renderer dependency.

The inspector validates container structure and JSON-level references. It does
not decode accessor payloads, verify GPU upload, or prove animation playback.
"""
from __future__ import annotations

import json
import struct
from typing import Any

_GLB_MAGIC = b"glTF"
_JSON_CHUNK = b"JSON"
_BIN_CHUNK = b"BIN\x00"


class GltfInspectionError(ValueError):
    """Malformed GLB container or invalid glTF document."""


def _array(document: dict[str, Any], key: str, errors: list[str]) -> list[Any]:
    value = document.get(key, [])
    if not isinstance(value, list):
        errors.append(f"{key} must be an array")
        return []
    return value


def inspect_gltf_document(document: Any) -> dict[str, Any]:
    """Validate a parsed glTF 2.0 JSON document and summarize its structure."""
    if not isinstance(document, dict):
        raise GltfInspectionError("glTF document must be an object")
    errors: list[str] = []
    warnings: list[str] = []
    asset = document.get("asset")
    if not isinstance(asset, dict):
        errors.append("asset must be an object")
        asset = {}
    version = asset.get("version")
    if not isinstance(version, str) or not version.startswith("2."):
        errors.append("asset.version must identify glTF 2.x")

    nodes = _array(document, "nodes", errors)
    scenes = _array(document, "scenes", errors)
    skins = _array(document, "skins", errors)
    meshes = _array(document, "meshes", errors)
    animations = _array(document, "animations", errors)
    accessors = _array(document, "accessors", errors)
    buffers = _array(document, "buffers", errors)
    cameras = _array(document, "cameras", errors)

    def check_index(value: Any, collection: list[Any], label: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < len(collection):
            errors.append(f"{label} references an invalid index: {value}")

    for ni, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"nodes[{ni}] must be an object")
            continue
        children = node.get("children", [])
        if not isinstance(children, list):
            errors.append(f"nodes[{ni}].children must be an array")
        else:
            for child in children:
                check_index(child, nodes, f"nodes[{ni}].children")
        for field, collection in (("mesh", meshes), ("skin", skins), ("camera", cameras)):
            if field in node:
                check_index(node[field], collection, f"nodes[{ni}].{field}")

    for si, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            errors.append(f"scenes[{si}] must be an object")
            continue
        roots = scene.get("nodes", [])
        if not isinstance(roots, list):
            errors.append(f"scenes[{si}].nodes must be an array")
        else:
            for root in roots:
                check_index(root, nodes, f"scenes[{si}].nodes")
    default_scene = document.get("scene")
    if default_scene is not None:
        check_index(default_scene, scenes, "scene")

    for ski, skin in enumerate(skins):
        if not isinstance(skin, dict):
            errors.append(f"skins[{ski}] must be an object")
            continue
        joints = skin.get("joints")
        if not isinstance(joints, list) or not joints:
            errors.append(f"skins[{ski}].joints must be a non-empty array")
        else:
            for joint in joints:
                check_index(joint, nodes, f"skins[{ski}].joints")
        if "skeleton" in skin:
            check_index(skin["skeleton"], nodes, f"skins[{ski}].skeleton")
        if "inverseBindMatrices" in skin:
            check_index(skin["inverseBindMatrices"], accessors, f"skins[{ski}].inverseBindMatrices")

    morph_target_count = 0
    for mi, mesh in enumerate(meshes):
        if not isinstance(mesh, dict):
            errors.append(f"meshes[{mi}] must be an object")
            continue
        primitives = mesh.get("primitives")
        if not isinstance(primitives, list) or not primitives:
            errors.append(f"meshes[{mi}].primitives must be a non-empty array")
            continue
        for pi, primitive in enumerate(primitives):
            label = f"meshes[{mi}].primitives[{pi}]"
            if not isinstance(primitive, dict):
                errors.append(f"{label} must be an object")
                continue
            attributes = primitive.get("attributes", {})
            if not isinstance(attributes, dict):
                errors.append(f"{label}.attributes must be an object")
            else:
                for accessor_index in attributes.values():
                    check_index(accessor_index, accessors, f"{label}.attributes")
            if "indices" in primitive:
                check_index(primitive["indices"], accessors, f"{label}.indices")
            targets = primitive.get("targets", [])
            if not isinstance(targets, list):
                errors.append(f"{label}.targets must be an array")
            else:
                morph_target_count += len(targets)
                for target in targets:
                    if not isinstance(target, dict):
                        errors.append(f"{label}.targets entries must be objects")
                        continue
                    for accessor_index in target.values():
                        check_index(accessor_index, accessors, f"{label}.targets")

    animation_channel_count = 0
    for ai, animation in enumerate(animations):
        if not isinstance(animation, dict):
            errors.append(f"animations[{ai}] must be an object")
            continue
        samplers = animation.get("samplers", [])
        channels = animation.get("channels", [])
        if not isinstance(samplers, list) or not isinstance(channels, list):
            errors.append(f"animations[{ai}] samplers and channels must be arrays")
            continue
        for spi, sampler in enumerate(samplers):
            if not isinstance(sampler, dict):
                errors.append(f"animations[{ai}].samplers[{spi}] must be an object")
                continue
            for field in ("input", "output"):
                if field not in sampler:
                    errors.append(f"animations[{ai}].samplers[{spi}].{field} is required")
                else:
                    check_index(sampler[field], accessors, f"animations[{ai}].samplers[{spi}].{field}")
        animation_channel_count += len(channels)
        for ci, channel in enumerate(channels):
            label = f"animations[{ai}].channels[{ci}]"
            if not isinstance(channel, dict):
                errors.append(f"{label} must be an object")
                continue
            sampler_index = channel.get("sampler")
            check_index(sampler_index, samplers, f"{label}.sampler")
            target = channel.get("target")
            if not isinstance(target, dict):
                errors.append(f"{label}.target must be an object")
                continue
            if "node" in target:
                check_index(target["node"], nodes, f"{label}.target.node")
            if target.get("path") not in {"translation", "rotation", "scale", "weights"}:
                errors.append(f"{label}.target.path is invalid")

    for bi, buffer in enumerate(buffers):
        if not isinstance(buffer, dict):
            errors.append(f"buffers[{bi}] must be an object")
            continue
        byte_length = buffer.get("byteLength")
        if isinstance(byte_length, bool) or not isinstance(byte_length, int) or byte_length < 0:
            errors.append(f"buffers[{bi}].byteLength must be a non-negative integer")
        uri = buffer.get("uri")
        if uri is None and bi > 0:
            warnings.append(f"buffers[{bi}] has no URI; verify GLB chunk association")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "version": version,
            "nodes": len(nodes),
            "scenes": len(scenes),
            "skins": len(skins),
            "meshes": len(meshes),
            "morph_targets": morph_target_count,
            "animations": len(animations),
            "animation_channels": animation_channel_count,
            "accessors": len(accessors),
            "buffers": len(buffers),
        },
    }


def inspect_glb(data: bytes) -> dict[str, Any]:
    """Parse the GLB container, extract its JSON chunk, then inspect the document."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise GltfInspectionError("GLB input must be bytes")
    raw = bytes(data)
    if len(raw) < 12:
        raise GltfInspectionError("GLB header is truncated")
    magic, version, declared_length = struct.unpack_from("<4sII", raw, 0)
    if magic != _GLB_MAGIC:
        raise GltfInspectionError("invalid GLB magic")
    if version != 2:
        raise GltfInspectionError(f"unsupported GLB version: {version}")
    if declared_length != len(raw):
        raise GltfInspectionError("GLB declared length does not match input length")

    offset = 12
    chunks: list[tuple[bytes, bytes]] = []
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise GltfInspectionError("GLB chunk header is truncated")
        chunk_length, chunk_type = struct.unpack_from("<I4s", raw, offset)
        offset += 8
        end = offset + chunk_length
        if end > len(raw):
            raise GltfInspectionError("GLB chunk exceeds container length")
        if chunk_length % 4:
            raise GltfInspectionError("GLB chunk length must be 4-byte aligned")
        chunks.append((chunk_type, raw[offset:end]))
        offset = end
    if not chunks or chunks[0][0] != _JSON_CHUNK:
        raise GltfInspectionError("GLB must begin with a JSON chunk")
    if any(kind not in {_JSON_CHUNK, _BIN_CHUNK} for kind, _ in chunks):
        raise GltfInspectionError("GLB contains an unknown chunk type")
    if sum(1 for kind, _ in chunks if kind == _JSON_CHUNK) != 1:
        raise GltfInspectionError("GLB must contain exactly one JSON chunk")
    try:
        document = json.loads(chunks[0][1].decode("utf-8").rstrip(" \t\r\n\x00"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GltfInspectionError(f"GLB JSON chunk is invalid: {exc}") from exc
    result = inspect_gltf_document(document)
    result["container"] = {
        "format": "glb",
        "version": version,
        "byte_length": declared_length,
        "chunks": [{"type": kind.decode("ascii", errors="replace"), "byte_length": len(payload)}
                   for kind, payload in chunks],
    }
    return result
