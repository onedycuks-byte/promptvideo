"""Audit real character assets without treating generated manifests as files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from character_assets import CHARACTER_ASSETS, asset_manifest


def audit_character_assets(root: str | Path) -> dict[str, Any]:
    """Report source-layer and 3D asset presence for configured Bimo/Jaka."""
    base = Path(root).resolve()
    characters: list[dict[str, Any]] = []
    for character_id in sorted(CHARACTER_ASSETS):
        manifest = asset_manifest(character_id)
        layer_results = []
        for layer in manifest["layers"]:
            relative = Path(layer["file"])
            safe = not relative.is_absolute() and ".." not in relative.parts
            path = (base / relative).resolve() if safe else base
            exists = safe and path.is_file() and base in path.parents
            layer_results.append({
                "key": layer["key"],
                "path": relative.as_posix(),
                "required": bool(layer["required"]),
                "exists": bool(exists),
            })
        folder = base / "assets" / "characters" / character_id.lower()
        model_files = sorted(
            p.relative_to(base).as_posix()
            for p in base.rglob("*")
            if p.is_file() and p.suffix.lower() in {".glb", ".gltf"}
            and character_id.lower() in str(p.parent).lower()
        )
        required_missing = [x["path"] for x in layer_results if x["required"] and not x["exists"]]
        characters.append({
            "character_id": character_id,
            "asset_kind_declared": "2d_svg_layers",
            "layer_count": len(layer_results),
            "required_layers_present": sum(1 for x in layer_results if x["required"] and x["exists"]),
            "required_layers_missing": required_missing,
            "model_files": model_files,
            "status": "READY_2D" if not required_missing else "MISSING_2D_ASSETS",
        })
    model_files = sorted(
        p.relative_to(base).as_posix()
        for p in base.rglob("*")
        if p.is_file() and p.suffix.lower() in {".glb", ".gltf"}
    )
    return {
        "schema_version": 1,
        "repository_root": ".",
        "characters": characters,
        "repository_3d_models": model_files,
        "production_3d_character_assets": "PRESENT" if model_files else "NOT_FOUND",
        "ready_for_real_character_3d_validation": bool(model_files),
        "limitations": [
            "The existing Bimo/Jaka manifest describes 2D SVG layers, not GLB/GLTF rigs.",
            "A generated or declared manifest is not proof that its asset files exist.",
            "No actual production character deformation or audio synchronization is tested here.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = audit_character_assets(args.root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"3D character assets: {report['production_3d_character_assets']}")
        for item in report["characters"]:
            print(f"{item['character_id']}: {item['status']} "
                  f"({item['required_layers_present']}/{item['layer_count']} required layers present)")
        print("Real 3D validation ready:",
              report["ready_for_real_character_3d_validation"])


if __name__ == "__main__":
    main()
