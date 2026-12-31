"""Inspect discovered real GLB/GLTF files with the Nassaurus structural validator."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nassaurus.core.gltf_inspector import GltfInspectionError, inspect_glb, inspect_gltf_document
from nassaurus.qa.gltf_resource_acceptance import inspect_gltf_resources
from nassaurus.qa.gltf_buffer_view_acceptance import inspect_gltf_buffer_views
from nassaurus.qa.gltf_accessor_acceptance import inspect_gltf_accessors


def inspect_character_models(root: str | Path) -> dict[str, Any]:
    base = Path(root).resolve()
    candidates = sorted(
        p for p in base.rglob("*")
        if p.is_file() and p.suffix.lower() in {".glb", ".gltf"}
        and any(token in str(p.parent).lower() for token in ("bimo", "jaka"))
    )
    results = []
    for path in candidates:
        relative = path.relative_to(base).as_posix()
        resources = None
        buffer_views = None
        accessors = None
        try:
            if path.suffix.lower() == ".glb":
                inspection = inspect_glb(path.read_bytes())
            else:
                document = json.loads(path.read_text(encoding="utf-8"))
                inspection = inspect_gltf_document(document)
                resources = inspect_gltf_resources(document, path)
                buffer_views = inspect_gltf_buffer_views(document)
                accessors = inspect_gltf_accessors(document)
                if not resources["valid"] or not buffer_views["valid"] or not accessors["valid"]:
                    inspection = {
                        **inspection,
                        "valid": False,
                        "errors": [*inspection.get("errors", []), *resources["errors"], *buffer_views["errors"], *accessors["errors"]],
                    }
            results.append({
                "path": relative,
                "format": path.suffix.lower().lstrip("."),
                "status": "STRUCTURE_VALID" if inspection["valid"] else "STRUCTURE_INVALID",
                "summary": inspection.get("summary", {}),
                "errors": inspection.get("errors", []),
                "warnings": inspection.get("warnings", []),
                "resource_audit": resources,
                "buffer_view_audit": buffer_views,
                "accessor_audit": accessors,
            })
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, GltfInspectionError) as exc:
            results.append({
                "path": relative,
                "format": path.suffix.lower().lstrip("."),
                "status": "STRUCTURE_INVALID",
                "summary": {},
                "errors": [str(exc)],
                "warnings": [],
                "resource_audit": resources,
                "buffer_view_audit": buffer_views,
            })
    return {
        "schema_version": 1,
        "models_found": len(results),
        "models": results,
        "all_structures_valid": bool(results) and all(
            item["status"] == "STRUCTURE_VALID" for item in results
        ),
        "production_character_validation": (
            "NO_MODEL_FILES" if not results else
            "STRUCTURE_VALID_ONLY" if all(item["status"] == "STRUCTURE_VALID" for item in results)
            else "INVALID_MODEL_FILES"
        ),
        "limitations": [
            "A valid JSON/container structure does not prove buffer payload integrity or browser playback.",
            "This stage does not perform bone, morph, clip, deformation, or visual-quality acceptance.",
            "Standalone glTF resource paths, bufferView ranges, and accessor layouts are checked; GLB payload/accessor ranges are not yet covered.",
        ],
    }
