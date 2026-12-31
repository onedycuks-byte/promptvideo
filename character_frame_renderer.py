"""Full-frame SVG compositor for dialogue-driven Bimo/Jaka scenes.

Builds a deterministic 1080x1920-ready SVG frame from the character timeline,
shot plan, and caption data. Rasterization is an optional CairoSVG adapter.
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from scene_director import build_shot_plan, camera_at
from build_character_assets import build_character
from character_assets import asset_manifest
from svg_renderer import render_svg
from timeline_engine import frame_at, validate_timeline

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def _tag(name):
    return f"{{{NS}}}{name}"


def _add(parent, name, attrs=None, text=None):
    node = ET.SubElement(parent, _tag(name), attrs or {})
    node.text = text
    return node


def build_frame_svg(
    timeline,
    time_seconds,
    title,
    caption,
    frame_number=0,
    width=1080,
    height=1920,
    word_timeline=None,
    asset_root=None,
):
    """Return one complete SVG frame; no audio or video encoding is performed."""
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("; ".join(errors))
    if width <= 0 or height <= 0:
        raise ValueError("frame dimensions must be positive")
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")

    root_dir = Path(asset_root) if asset_root is not None else Path("assets/characters")
    for character in ("BIMO", "JAKA"):
        manifest = asset_manifest(character)
        missing = any(
            not (root_dir / character.lower() / (layer["key"] + ".svg")).is_file()
            for layer in manifest["layers"] if layer.get("required", True)
        )
        if missing:
            build_character(character, root_dir)

    state = frame_at(timeline, time_seconds, fps=12, word_timeline=word_timeline)
    camera = camera_at(build_shot_plan(timeline), time_seconds)
    active = next(
        (turn for turn in timeline if turn[0] <= time_seconds < turn[1]),
        None,
    )
    speaker = active[2] if active else None

    root = ET.Element(_tag("svg"), {
        "width": str(width),
        "height": str(height),
        "viewBox": f"0 0 {width} {height}",
        "role": "img",
        "aria-label": f"{title} - frame {frame_number}",
    })
    _add(root, "rect", {"width": str(width), "height": str(height), "fill": "#F1F7F4"})
    _add(root, "rect", {"width": str(width), "height": "430", "fill": "#246F5D"})
    _add(root, "text", {
        "x": "72", "y": "90", "fill": "#FFFFFF", "font-size": "30",
        "font-family": "DejaVu Sans", "font-weight": "bold",
    }, "DUA SAHABAT • CERITA MOTIVASI")
    _add(root, "text", {
        "x": "72", "y": "205", "fill": "#FFFFFF", "font-size": "64",
        "font-family": "DejaVu Sans", "font-weight": "bold",
    }, title[:34])

    _add(root, "ellipse", {
        "cx": str(width / 2), "cy": "1050", "rx": str(width * 0.43),
        "ry": "410", "fill": "#E2EBE4",
    })

    # Shot scale is deliberately capped to keep both characters on-canvas.
    scale = min(0.72, 0.62 * camera["scale"])
    centers = {"BIMO": width * 0.32, "JAKA": width * 0.68}
    if camera["focus"] == "BIMO":
        centers = {"BIMO": width * 0.43, "JAKA": width * 0.88}
    elif camera["focus"] == "JAKA":
        centers = {"BIMO": width * 0.12, "JAKA": width * 0.57}

    for name in ("BIMO", "JAKA"):
        pose_data = state.characters[name]
        pose = pose_data["composition"]["pose"]
        expression = pose_data["composition"]["expression"]
        character_svg = ET.fromstring(render_svg(
            name, pose, time_seconds, expression, root_dir,
            pose_data["composition"]["motion_intensity"], pose_data["facial"]
        ))
        wrapper = _add(root, "g", {
            "id": name.lower(),
            "transform": f"translate({centers[name] - 500 * scale + camera.get('x', 0.0) * width:.2f} {650 + camera.get('y', 0.0) * height:.2f}) scale({scale:.4f})",
            "data-speaking": "true" if name == speaker else "false",
            "data-viseme": (pose_data.get("viseme") or {}).get("symbol", "REST"),
            "data-mouth-shape": pose_data["facial"]["mouth_shape"],
            "data-mouth-open": f"{pose_data['facial']['mouth_open']:.3f}",
        })
        for child in list(character_svg):
            if child.tag != _tag("title"):
                wrapper.append(child)

    _add(root, "rect", {
        "x": "58", "y": "1510", "width": str(width - 116), "height": "300",
        "rx": "38", "fill": "#FFFFFF", "stroke": "#246F5D", "stroke-width": "8",
    })
    _add(root, "text", {
        "x": str(width / 2), "y": "1670", "text-anchor": "middle",
        "fill": "#19352E", "font-size": "48", "font-family": "DejaVu Sans",
        "font-weight": "bold",
    }, caption[:48])
    _add(root, "text", {
        "x": "70", "y": "1860", "fill": "#4B5A55", "font-size": "26",
        "font-family": "DejaVu Sans",
    }, "Belajar • Bertumbuh • Berbuat baik")
    return ET.tostring(root, encoding="unicode")


def render_frame_png(svg_text, output_path, scale=1.0):
    """Rasterize SVG to PNG using optional CairoSVG; imports lazily."""
    try:
        import cairosvg
    except ImportError as exc:
        raise RuntimeError(
            "PNG rendering requires CairoSVG; install requirements.txt"
        ) from exc
    if scale <= 0:
        raise ValueError("scale must be positive")
    cairosvg.svg2png(
        bytestring=svg_text.encode("utf-8"),
        write_to=str(Path(output_path)),
        scale=scale,
    )
    return Path(output_path)



def render_svg_frame_sequence(
    timeline,
    title,
    captions,
    duration,
    output_dir,
    fps=12,
    width=1080,
    height=1920,
    word_timeline=None,
):
    """Render a complete numbered JPEG sequence for FFmpeg's MP4 encoder."""
    from PIL import Image

    if duration <= 0 or fps <= 0:
        raise ValueError("duration and fps must be positive")
    if not captions:
        raise ValueError("at least one caption is required")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    frame_count = int(__import__("math").ceil(duration * fps))
    scene_duration = duration / len(captions)

    for frame_number in range(frame_count):
        timestamp = frame_number / fps
        scene_index = min(len(captions) - 1, int(timestamp / scene_duration))
        svg_text = build_frame_svg(
            timeline=timeline,
            time_seconds=timestamp,
            title=title,
            caption=captions[scene_index],
            frame_number=frame_number,
            width=width,
            height=height,
            word_timeline=word_timeline,
        )
        png_path = output / f"frame_{frame_number:06d}.png"
        jpg_path = output / f"frame_{frame_number:06d}.jpg"
        render_frame_png(svg_text, png_path)
        with Image.open(png_path) as rendered:
            rendered.convert("RGB").save(jpg_path, quality=92, optimize=True)
        png_path.unlink(missing_ok=True)

    return frame_count
