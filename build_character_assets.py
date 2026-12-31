"""Build editable transparent SVG layers from the Bimo/Jaka asset manifest.

Run: python build_character_assets.py --character all
The generated SVG files are source assets; this script does not render video.
"""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

from character_assets import asset_manifest, validate_manifest


INK = "#372B26"
SKIN = "#E0A477"


def layer_markup(key: str, palette: dict) -> str:
    shirt, shorts, hair = palette["shirt"], palette["shorts"], palette["hair"]
    shapes = {
        "left_leg_back": f'<path d="M455 635 Q430 690 450 755 L490 755 Q485 690 485 675Z" fill="{shorts}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "right_leg_back": f'<path d="M545 635 Q570 690 550 755 L510 755 Q515 690 515 675Z" fill="{shorts}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "left_shin": f'<path d="M450 750 Q430 800 425 850 L465 858 Q480 810 490 750Z" fill="{shorts}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "right_shin": f'<path d="M550 750 Q570 800 575 850 L535 858 Q520 810 510 750Z" fill="{shorts}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "left_arm_back": f'<path d="M425 440 Q380 455 350 505 L375 530 Q410 495 455 475Z" fill="{SKIN}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "right_arm_back": f'<path d="M575 440 Q620 455 650 505 L625 530 Q590 495 545 475Z" fill="{SKIN}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "torso": f'<path d="M425 425 Q500 390 575 425 L615 650 Q500 690 385 650Z" fill="{shirt}" stroke="{INK}" stroke-width="18" stroke-linejoin="round"/>',
        "left_arm_front": f'<path d="M350 505 Q330 550 335 600" fill="none" stroke="{SKIN}" stroke-width="38" stroke-linecap="round"/><path d="M350 505 Q330 550 335 600" fill="none" stroke="{INK}" stroke-width="15" stroke-linecap="round"/><ellipse cx="333" cy="615" rx="25" ry="30" fill="{SKIN}" stroke="{INK}" stroke-width="12"/><path d="M315 603 L303 585 M328 600 L322 578 M342 601 L345 580" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>',
        "right_arm_front": f'<path d="M650 505 Q670 550 665 600" fill="none" stroke="{SKIN}" stroke-width="38" stroke-linecap="round"/><path d="M650 505 Q670 550 665 600" fill="none" stroke="{INK}" stroke-width="15" stroke-linecap="round"/><ellipse cx="667" cy="615" rx="25" ry="30" fill="{SKIN}" stroke="{INK}" stroke-width="12"/><path d="M685 603 L697 585 M672 600 L678 578 M658 601 L655 580" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>',
        "head_base": f'<ellipse cx="500" cy="330" rx="155" ry="165" fill="{SKIN}" stroke="{INK}" stroke-width="18"/>',
        "ears": f'<circle cx="348" cy="355" r="32" fill="{SKIN}" stroke="{INK}" stroke-width="12"/><circle cx="652" cy="355" r="32" fill="{SKIN}" stroke="{INK}" stroke-width="12"/>',
        "eyes": f'<ellipse cx="445" cy="335" rx="18" ry="25" fill="{INK}"/><ellipse cx="555" cy="335" rx="18" ry="25" fill="{INK}"/>',
        "eyebrows": f'<path d="M410 285 Q445 265 475 285 M525 285 Q555 265 590 285" fill="none" stroke="{INK}" stroke-width="14" stroke-linecap="round"/>',
        "mouth": f'<path d="M455 405 Q500 440 545 405" fill="none" stroke="#783D39" stroke-width="13" stroke-linecap="round"/>',
        "hair": f'<path d="M350 315 Q325 165 430 165 L450 125 L475 170 L520 115 L545 170 Q665 165 650 320 Q590 270 555 260 Q485 290 420 260Z" fill="{hair}" stroke="{INK}" stroke-width="15" stroke-linejoin="round"/>',
        "shirt_patch": f'<path d="M420 570 L475 555 L490 610 L435 625Z" fill="#D3BE8F" stroke="{INK}" stroke-width="8"/>',
        "left_sandal": f'<path d="M385 835 Q430 810 475 850 L470 885 Q420 900 380 875Z" fill="#8A5838" stroke="{INK}" stroke-width="12"/>',
        "right_sandal": f'<path d="M525 850 Q570 810 615 835 L620 875 Q580 900 530 885Z" fill="#8A5838" stroke="{INK}" stroke-width="12"/>',
    }
    return shapes[key]


def svg_document(key: str, palette: dict) -> str:
    markup = layer_markup(key, palette)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" '
        'viewBox="0 0 1000 1000">'
        f'<g id="{key}">{markup}</g></svg>'
    )


def build_character(character: str, output_root: Path) -> list[Path]:
    manifest = asset_manifest(character)
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    created = []
    for layer in manifest["layers"]:
        destination = output_root / character.lower() / (layer["key"] + ".svg")
        destination.parent.mkdir(parents=True, exist_ok=True)
        svg = svg_document(layer["key"], manifest["palette"])
        # Parse before writing to catch malformed vector markup.
        ET.fromstring(svg)
        destination.write_text(svg, encoding="utf-8")
        created.append(destination)
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Build transparent Bimo/Jaka SVG character layers")
    parser.add_argument("--character", choices=("bimo", "jaka", "all"), default="all")
    parser.add_argument("--output", default="assets/characters")
    args = parser.parse_args()
    names = ("BIMO", "JAKA") if args.character == "all" else (args.character.upper(),)
    root = Path(args.output)
    total = []
    for name in names:
        total.extend(build_character(name, root))
    print(f"Created {len(total)} SVG layers under {root}")


if __name__ == "__main__":
    main()
