"""Validate and resolve canonical morph targets against glTF mesh metadata."""
from __future__ import annotations
from typing import Any
from .gltf_inspector import inspect_gltf_document
from .rig_contract import validate_rig_manifest

class MorphBindingError(ValueError):
    """Invalid morph target binding inputs."""

def build_morph_target_binding(manifest: Any, gltf_document: Any,
                               explicit_mapping: dict[str, int] | None = None,
                               *, require_all: bool = True) -> dict[str, Any]:
    """Map manifest morph names to glTF target indices using mesh extras.targetNames.

    Names are resolved across all meshes. A name that maps to different indices
    on different meshes is rejected because one global binding would be unsafe.
    """
    errors = validate_rig_manifest(manifest)
    if errors:
        raise MorphBindingError("invalid rig manifest: " + "; ".join(errors))
    inspection = inspect_gltf_document(gltf_document)
    if not inspection["valid"]:
        raise MorphBindingError("invalid glTF document: " + "; ".join(inspection["errors"]))
    if explicit_mapping is None:
        explicit_mapping = {}
    if not isinstance(explicit_mapping, dict):
        raise MorphBindingError("explicit_mapping must be an object")

    declared = set(manifest["rig"].get("morph_targets", []))
    names_to_indices: dict[str, set[int]] = {}
    unnamed_meshes: list[int] = []
    for mesh_index, mesh in enumerate(gltf_document.get("meshes", [])):
        primitives = mesh.get("primitives", [])
        counts = {len(primitive.get("targets", [])) for primitive in primitives}
        if len(counts) > 1:
            return {"valid": False, "errors": [f"mesh {mesh_index} primitives have inconsistent morph target counts"],
                    "mapping": {}, "unresolved": sorted(declared)}
        count = next(iter(counts), 0)
        extras = mesh.get("extras", {})
        target_names = extras.get("targetNames") if isinstance(extras, dict) else None
        if target_names is None:
            if count:
                unnamed_meshes.append(mesh_index)
            continue
        if not isinstance(target_names, list) or len(target_names) != count:
            errors.append(f"mesh {mesh_index} extras.targetNames length must match morph target count")
            continue
        for index, name in enumerate(target_names):
            if isinstance(name, str) and name:
                names_to_indices.setdefault(name, set()).add(index)

    mapping: dict[str, int] = {}
    for name in sorted(declared):
        requested = explicit_mapping.get(name, name)
        if isinstance(requested, bool) or not isinstance(requested, (str, int)):
            errors.append(f"{name}: explicit mapping must be a name or integer index")
            continue
        if isinstance(requested, int):
            candidates = {requested}
        else:
            candidates = names_to_indices.get(requested, set())
        if len(candidates) != 1:
            if require_all or len(candidates) > 1:
                errors.append(f"{name}: morph target {requested!r} resolves to {len(candidates)} indices")
            continue
        index = next(iter(candidates))
        if index < 0:
            errors.append(f"{name}: morph target index must be non-negative")
            continue
        available_counts = {
            len(primitive.get("targets", []))
            for mesh in gltf_document.get("meshes", [])
            for primitive in mesh.get("primitives", [])
            if primitive.get("targets")
        }
        if available_counts and any(index >= count for count in available_counts):
            errors.append(f"{name}: morph target index {index} is outside one or more mesh target ranges")
            continue
        mapping[name] = index

    unresolved = sorted(declared - set(mapping))
    if require_all:
        errors.extend(f"required morph target is unresolved: {name}" for name in unresolved)
    if unnamed_meshes and declared:
        errors.append("some meshes contain morph targets without extras.targetNames: " +
                      ", ".join(str(index) for index in unnamed_meshes))
    return {"valid": not errors, "errors": errors,
            "mapping": {key: mapping[key] for key in sorted(mapping)},
            "unresolved": unresolved, "unnamed_meshes": unnamed_meshes}
