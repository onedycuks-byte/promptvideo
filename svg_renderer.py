"""Assemble layered character SVG assets using the pose composer.

This creates an SVG document only. It does not rasterize images or render video.
Run build_character_assets.py first to create the editable per-part SVG files.
"""
from pathlib import Path
from copy import deepcopy
from functools import lru_cache
from typing import Optional
from xml.etree import ElementTree as ET

from character_assets import asset_manifest
from character_composer import compose_character
from character_rig import blink_at


SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

# Asset layers are mapped to the closest articulated rig joint.
LAYER_PARTS = {
    "left_leg_back": "left_thigh",
    "right_leg_back": "right_thigh",
    "left_shin": "left_shin",
    "right_shin": "right_shin",
    "left_arm_back": "left_upper_arm",
    "right_arm_back": "right_upper_arm",
    "torso": "torso",
    "left_arm_front": "left_forearm",
    "right_arm_front": "right_forearm",
    "head_base": "head",
    "ears": "head",
    "eyes": "head",
    "eyebrows": "head",
    "mouth": "head",
    "hair": "head",
    "shirt_patch": "torso",
    "left_sandal": "left_shin",
    "right_sandal": "right_shin",
}


def _tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def _asset_file(asset_root: Path, character: str, layer: dict) -> Path:
    return asset_root / character.lower() / (layer["key"] + ".svg")


@lru_cache(maxsize=128)
def _load_svg_root(path_string: str):
    """Cache parsed immutable SVG source layers across adjacent video frames."""
    return ET.parse(path_string).getroot()


def render_svg(
    character_name: str,
    pose_name: str = "idle",
    time_seconds: float = 0.0,
    expression_name: str = "neutral",
    asset_root: Optional[Path] = None,
    motion_intensity: float = 1.0,
    facial_state: Optional[dict] = None,
) -> str:
    """Return a complete SVG character composition from generated layer files.

    asset_root points to the parent directory containing bimo/ and jaka/.
    Missing required layers raise FileNotFoundError; optional layers are skipped.
    """
    name = character_name.upper()
    composition = compose_character(name, pose_name, time_seconds, expression_name, motion_intensity, facial_state)
    manifest = asset_manifest(name)
    root_dir = Path(asset_root) if asset_root is not None else Path("assets/characters")

    width = composition["canvas"]["width"]
    height = composition["canvas"]["height"]
    root = ET.Element(_tag("svg"), {
        "width": str(width),
        "height": str(height),
        "viewBox": f"0 0 {width} {height}",
        "role": "img",
        "aria-label": f"{manifest['display_name']} character, {pose_name} pose, {expression_name} expression",
    })
    title = ET.SubElement(root, _tag("title"))
    title.text = f"{manifest['display_name']} - {pose_name} - {expression_name}"

    for layer in manifest["layers"]:
        path = _asset_file(root_dir, name, layer)
        if not path.is_file():
            if layer.get("required", True):
                raise FileNotFoundError(f"required character layer not found: {path}")
            continue

        if layer["key"] == "eyes":
            face = composition["face"]
            default_phase = 0.0 if name == "BIMO" else 1.1
            openness = float(face.get(
                "eye_open",
                blink_at(time_seconds, phase_offset=default_phase),
            ))
            openness = max(0.0, min(1.0, openness))
            source_root = _load_svg_root(str(path.resolve()))
            if source_root.tag != _tag("svg"):
                raise ValueError(f"asset is not an SVG document: {path}")
            part_name = LAYER_PARTS["eyes"]
            group = ET.SubElement(root, _tag("g"), {
                "id": "eyes",
                "data-z-index": str(layer["z_index"]),
                "data-rig-part": part_name,
                "data-eye-open": f"{openness:.3f}",
                "transform": composition["parts"][part_name]["transform"],
            })
            eye_group = ET.SubElement(group, _tag("g"), {
                "transform": f"translate(0 335) scale(1 {openness:.4f}) translate(0 -335)",
            })
            for child in list(source_root):
                eye_group.append(deepcopy(child))
            continue

        if layer["key"] == "mouth":
            face = composition["face"]
            mouth = ET.SubElement(root, _tag("g"), {
                "id": "mouth",
                "data-z-index": str(layer["z_index"]),
                "data-rig-part": "head",
                "transform": composition["parts"]["head"]["transform"],
                "data-mouth-shape": str(face.get("mouth_shape", "closed")),
                "data-mouth-open": f'{float(face.get("mouth_open", 0.0)):.3f}',
            })
            opening = max(0.0, min(1.0, float(face.get("mouth_open", 0.0))))
            shape = str(face.get("mouth_shape", "closed")).casefold()
            if shape == "closed" or opening <= 0.04:
                curve = "M455 405 Q500 440 545 405" if shape == "smile" else "M462 414 Q500 420 538 414"
                ET.SubElement(mouth, _tag("path"), {
                    "d": curve, "fill": "none", "stroke": "#783D39",
                    "stroke-width": "13", "stroke-linecap": "round",
                })
            else:
                # Preserve the actual viseme family in the artwork rather than
                # reducing every spoken sound to the same oval mouth.
                dimensions = {
                    "wide": (24 + 25 * opening, 5 + 24 * opening),
                    "open": (20 + 18 * opening, 8 + 27 * opening),
                    "round": (12 + 15 * opening, 14 + 24 * opening),
                    "teeth": (25 + 15 * opening, 5 + 12 * opening),
                    "smile": (24 + 14 * opening, 3 + 9 * opening),
                    "slightly_open": (22 + 12 * opening, 4 + 8 * opening),
                    "laugh": (28 + 18 * opening, 12 + 23 * opening),
                }
                rx, ry = dimensions.get(shape, dimensions["open"])
                ET.SubElement(mouth, _tag("ellipse"), {
                    "cx": "500", "cy": "410",
                    "rx": f"{rx:.2f}", "ry": f"{ry:.2f}",
                    "fill": "#692A2B", "stroke": "#372B26", "stroke-width": "9",
                })
                if shape in ("teeth", "laugh"):
                    ET.SubElement(mouth, _tag("path"), {
                        "d": f"M{500-rx+5:.2f} 405 Q500 {405-ry*.25:.2f} {500+rx-5:.2f} 405 L{500+rx-5:.2f} 412 Q500 412 {500-rx+5:.2f} 412 Z",
                        "fill": "#FFF8E8", "stroke": "none",
                    })
            continue

        source_root = _load_svg_root(str(path.resolve()))
        if source_root.tag != _tag("svg"):
            raise ValueError(f"asset is not an SVG document: {path}")

        part_name = LAYER_PARTS.get(layer["key"])
        if part_name is None or part_name not in composition["parts"]:
            raise ValueError(f"no rig mapping for asset layer: {layer['key']}")
        transform = composition["parts"][part_name]["transform"]
        group = ET.SubElement(root, _tag("g"), {
            "id": layer["key"],
            "data-z-index": str(layer["z_index"]),
            "data-rig-part": part_name,
            "transform": transform,
        })
        for child in list(source_root):
            group.append(deepcopy(child))

    return ET.tostring(root, encoding="unicode")
