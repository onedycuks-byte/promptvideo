"""Layered character asset manifest for the Bimo/Jaka cartoon duo.

This describes the transparent image layers a future asset pack must provide.
No image files are generated here; this keeps development independent of rendering.
"""
from dataclasses import dataclass
from typing import Dict, Tuple

CANVAS = (1000, 1000)


@dataclass(frozen=True)
class AssetLayer:
    key: str
    filename: str
    z_index: int
    pivot: Tuple[int, int]
    anchor: str
    required: bool = True


# Draw order is back-to-front. Pivots and anchors use the normalized 1000x1000 canvas.
COMMON_LAYERS = (
    AssetLayer("left_leg_back", "left_leg_back.svg", 10, (455, 650), "left_hip"),
    AssetLayer("right_leg_back", "right_leg_back.svg", 11, (545, 650), "right_hip"),
    AssetLayer("left_shin", "left_shin.svg", 12, (450, 755), "left_knee"),
    AssetLayer("right_shin", "right_shin.svg", 13, (550, 755), "right_knee"),
    AssetLayer("left_arm_back", "left_arm_back.svg", 20, (425, 440), "left_shoulder"),
    AssetLayer("right_arm_back", "right_arm_back.svg", 21, (575, 440), "right_shoulder"),
    AssetLayer("torso", "torso.svg", 30, (500, 510), "neck"),
    AssetLayer("left_arm_front", "left_arm_front.svg", 40, (425, 440), "left_shoulder"),
    AssetLayer("right_arm_front", "right_arm_front.svg", 41, (575, 440), "right_shoulder"),
    AssetLayer("head_base", "head_base.svg", 50, (500, 330), "neck"),
    AssetLayer("ears", "ears.svg", 51, (500, 350), "head_center"),
    AssetLayer("eyes", "eyes.svg", 60, (500, 340), "face_center"),
    AssetLayer("eyebrows", "eyebrows.svg", 61, (500, 300), "face_center"),
    AssetLayer("mouth", "mouth_neutral.svg", 62, (500, 390), "mouth_center"),
    AssetLayer("hair", "hair.svg", 70, (500, 250), "head_top"),
    AssetLayer("shirt_patch", "shirt_patch.svg", 80, (480, 590), "torso_center", False),
    AssetLayer("left_sandal", "left_sandal.svg", 90, (420, 850), "left_ankle"),
    AssetLayer("right_sandal", "right_sandal.svg", 91, (580, 850), "right_ankle"),
)


CHARACTER_ASSETS: Dict[str, dict] = {
    "BIMO": {
        "folder": "assets/characters/bimo",
        "display_name": "Bimo",
        "identity": "green shirt, dark shorts, messy dark hair",
        "palette": {"skin": "#E0A477", "shirt": "#497759", "shorts": "#5C4D3D", "hair": "#392B22"},
    },
    "JAKA": {
        "folder": "assets/characters/jaka",
        "display_name": "Jaka",
        "identity": "ochre shirt, charcoal shorts, messy dark hair",
        "palette": {"skin": "#E0A477", "shirt": "#BE8B41", "shorts": "#534C44", "hair": "#392B22"},
    },
}


def asset_manifest(character_name: str) -> dict:
    """Return a serializable manifest in stable back-to-front layer order."""
    key = character_name.upper()
    if key not in CHARACTER_ASSETS:
        raise KeyError(f"unknown character: {character_name}")
    character = CHARACTER_ASSETS[key]
    return {
        "name": key,
        "display_name": character["display_name"],
        "canvas": {"width": CANVAS[0], "height": CANVAS[1]},
        "folder": character["folder"],
        "identity": character["identity"],
        "palette": dict(character["palette"]),
        "layers": [
            {
                "key": layer.key,
                "file": f"{character['folder']}/{layer.filename}",
                "z_index": layer.z_index,
                "pivot": {"x": layer.pivot[0], "y": layer.pivot[1]},
                "anchor": layer.anchor,
                "required": layer.required,
            }
            for layer in sorted(COMMON_LAYERS, key=lambda item: item.z_index)
        ],
    }


def validate_manifest(manifest: dict) -> Tuple[str, ...]:
    """Check required fields, unique layer keys/order, and normalized pivots."""
    errors = []
    layers = manifest.get("layers", [])
    keys = [layer.get("key") for layer in layers]
    if len(keys) != len(set(keys)):
        errors.append("duplicate layer keys")
    z_values = [layer.get("z_index") for layer in layers]
    if z_values != sorted(z_values):
        errors.append("layers must be sorted back-to-front by z_index")
    for layer in layers:
        pivot = layer.get("pivot", {})
        if not (0 <= pivot.get("x", -1) <= CANVAS[0] and
                0 <= pivot.get("y", -1) <= CANVAS[1]):
            errors.append(f"{layer.get('key')}: pivot outside canvas")
        if not layer.get("file"):
            errors.append(f"{layer.get('key')}: missing asset file")
    if manifest.get("canvas") != {"width": CANVAS[0], "height": CANVAS[1]}:
        errors.append("unexpected canvas dimensions")
    return tuple(errors)
