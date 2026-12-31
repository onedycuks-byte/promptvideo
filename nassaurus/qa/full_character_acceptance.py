"""Unified fail-closed acceptance report for a real Nassaurus character asset.

This orchestrator combines existing metadata gates. It does not replace browser
playback, payload decoding, visual review, or real-audio lip-sync acceptance.
"""
from __future__ import annotations

from typing import Any

from nassaurus.core.rig_contract import validate_rig_manifest
from nassaurus.core.gltf_inspector import inspect_gltf_document
from nassaurus.core.bone_mapping import build_bone_mapping, BoneMappingError
from nassaurus.core.morph_target_binding import build_morph_target_binding, MorphBindingError
from nassaurus.core.animation_clip_compatibility import (
    validate_animation_clip_compatibility, AnimationClipCompatibilityError,
)
from nassaurus.core.asset_clip_compatibility import (
    validate_asset_clip_compatibility, CompatibilityError,
)


def evaluate_character_acceptance(
    manifest: Any,
    gltf_document: Any,
    registry_data: Any,
    *,
    explicit_bone_mapping: dict[str, int | str] | None = None,
    explicit_morph_mapping: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Run all available metadata gates and fail closed if any gate fails."""
    gates: dict[str, dict[str, Any]] = {}

    manifest_errors = validate_rig_manifest(manifest)
    gates["rig_manifest"] = {"passed": not manifest_errors, "errors": manifest_errors}
    if manifest_errors:
        return _report(manifest, gates)

    inspection = inspect_gltf_document(gltf_document)
    gates["gltf_structure"] = {
        "passed": bool(inspection.get("valid")),
        "errors": inspection.get("errors", []),
        "summary": inspection.get("summary", {}),
    }
    if not inspection.get("valid"):
        return _report(manifest, gates)

    try:
        bone = build_bone_mapping(manifest, gltf_document, explicit_bone_mapping)
        gates["bone_mapping"] = {"passed": bone["valid"], **bone}
    except (BoneMappingError, TypeError, AttributeError, KeyError) as exc:
        gates["bone_mapping"] = {"passed": False, "errors": [str(exc)]}

    try:
        morph = build_morph_target_binding(manifest, gltf_document, explicit_morph_mapping)
        gates["morph_binding"] = {"passed": morph["valid"], **morph}
    except (MorphBindingError, TypeError, AttributeError, KeyError) as exc:
        gates["morph_binding"] = {"passed": False, "errors": [str(exc)]}

    try:
        compatibility = validate_asset_clip_compatibility([manifest], registry_data)
        gates["asset_clip_registry"] = {
            "passed": compatibility["compatible"],
            "errors": compatibility["errors"],
            "warnings": compatibility["warnings"],
            "registry_clips_checked": compatibility["registry_clips_checked"],
        }
    except (CompatibilityError, TypeError, AttributeError, KeyError) as exc:
        gates["asset_clip_registry"] = {"passed": False, "errors": [str(exc)]}

    bone_map = gates.get("bone_mapping", {}).get("mapping") if gates.get("bone_mapping", {}).get("passed") else None
    morph_map = gates.get("morph_binding", {}).get("mapping") if gates.get("morph_binding", {}).get("passed") else None
    try:
        clips = validate_animation_clip_compatibility(
            gltf_document, registry_data,
            bone_mapping=bone_map,
            morph_mapping=morph_map,
        )
        gates["gltf_animation_clips"] = {
            "passed": clips["valid"],
            "errors": clips["errors"],
            "warnings": clips["warnings"],
            "matched_clip_count": clips["matched_clip_count"],
            "metadata_only": clips["metadata_only"],
        }
    except (AnimationClipCompatibilityError, TypeError, AttributeError, KeyError, IndexError) as exc:
        gates["gltf_animation_clips"] = {"passed": False, "errors": [str(exc)]}

    return _report(manifest, gates)


def _report(manifest: Any, gates: dict[str, dict[str, Any]]) -> dict[str, Any]:
    required = (
        "rig_manifest", "gltf_structure", "bone_mapping", "morph_binding",
        "asset_clip_registry", "gltf_animation_clips",
    )
    complete = all(name in gates for name in required)
    passed = complete and all(gates[name].get("passed") is True for name in required)
    return {
        "schema_version": 1,
        "character_id": manifest.get("character_id") if isinstance(manifest, dict) else None,
        "status": "METADATA_ACCEPTED" if passed else "REJECTED_OR_INCOMPLETE",
        "accepted": passed,
        "gates_complete": complete,
        "gates": gates,
        "limitations": [
            "Acceptance is metadata-level only; glTF buffer and accessor payloads are not decoded here.",
            "A successful report does not prove browser rendering, skin deformation, morph deformation, or visual quality.",
            "A successful report does not prove synchronization with real spoken audio.",
            "Production character assets must be evaluated individually; synthetic fixtures are test-only.",
        ],
    }
