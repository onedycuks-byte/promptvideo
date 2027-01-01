"""Map canonical Nassaurus rig bones to concrete glTF node indices."""
from __future__ import annotations
from typing import Any
from .gltf_inspector import inspect_gltf_document
from .rig_contract import validate_rig_manifest

class BoneMappingError(ValueError):
    """Invalid bone mapping request."""

def build_bone_mapping(manifest: Any, gltf_document: Any,
                       explicit_mapping: dict[str, int | str] | None = None,
                       *, require_all_bones: bool = True,
                       require_parent_match: bool = True) -> dict[str, Any]:
    """Resolve canonical bone IDs to glTF nodes and verify parent relationships."""
    manifest_errors = validate_rig_manifest(manifest)
    if manifest_errors:
        raise BoneMappingError("invalid rig manifest: " + "; ".join(manifest_errors))
    inspection = inspect_gltf_document(gltf_document)
    if not inspection["valid"]:
        raise BoneMappingError("invalid glTF document: " + "; ".join(inspection["errors"]))
    if explicit_mapping is None:
        explicit_mapping = {}
    if not isinstance(explicit_mapping, dict):
        raise BoneMappingError("explicit_mapping must be an object")

    nodes = gltf_document.get("nodes", [])
    skins = gltf_document.get("skins", [])
    bones = manifest["rig"].get("bones", [])
    required = set(manifest["rig"].get("required_bones", []))
    names: dict[str, list[int]] = {}
    for index, node in enumerate(nodes):
        name = node.get("name")
        if isinstance(name, str) and name:
            names.setdefault(name, []).append(index)

    mapping: dict[str, int] = {}
    errors: list[str] = []
    for bone in bones:
        bone_id = bone["id"]
        requested = explicit_mapping.get(bone_id, bone.get("node_name", bone_id))
        if isinstance(requested, bool):
            errors.append(f"{bone_id}: boolean is not a valid node index")
            continue
        if isinstance(requested, int):
            if not 0 <= requested < len(nodes):
                errors.append(f"{bone_id}: node index out of range: {requested}")
                continue
            node_index = requested
        elif isinstance(requested, str):
            matches = names.get(requested, [])
            if len(matches) != 1:
                errors.append(f"{bone_id}: node name {requested!r} has {len(matches)} matches; expected exactly one")
                continue
            node_index = matches[0]
        else:
            errors.append(f"{bone_id}: mapping must be a node index or node name")
            continue
        if node_index in mapping.values():
            other = next(key for key, value in mapping.items() if value == node_index)
            errors.append(f"{bone_id}: maps to node {node_index}, already mapped by {other}")
            continue
        mapping[bone_id] = node_index

    if require_all_bones:
        for bone_id in sorted(required - set(mapping)):
            errors.append(f"required bone is unmapped: {bone_id}")

    parent_by_node: dict[int, int] = {}
    for parent_index, node in enumerate(nodes):
        for child_index in node.get("children", []):
            if child_index in parent_by_node:
                errors.append(f"glTF node {child_index} has multiple parents")
            else:
                parent_by_node[child_index] = parent_index

    if require_parent_match:
        for bone in bones:
            bone_id = bone["id"]
            if bone_id not in mapping:
                continue
            parent_id = bone.get("parent")
            if parent_id is None or parent_id not in mapping:
                continue
            expected = mapping[parent_id]
            actual = parent_by_node.get(mapping[bone_id])
            if actual != expected:
                errors.append(f"{bone_id}: expected glTF parent node {expected}, found {actual}")

    joints = {joint for skin in skins for joint in skin.get("joints", [])}
    if skins:
        for bone_id in required & set(mapping):
            if mapping[bone_id] not in joints:
                errors.append(f"{bone_id}: mapped node {mapping[bone_id]} is not a joint in any glTF skin")

    return {
        "valid": not errors,
        "errors": errors,
        "mapping": {key: mapping[key] for key in sorted(mapping)},
        "unmapped_optional_bones": sorted(set(b["id"] for b in bones) - set(mapping) - required),
        "skin_joint_count": len(joints),
        "mapped_joint_count": len(set(mapping.values()) & joints),
    }
