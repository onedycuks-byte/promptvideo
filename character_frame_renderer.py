"""Full-frame SVG compositor for dialogue-driven Bimo/Jaka scenes.

Builds a deterministic 1080x1920-ready SVG frame from the character timeline,
shot plan, and caption data. Rasterization is an optional CairoSVG adapter.
"""
from pathlib import Path
import math
from xml.etree import ElementTree as ET

from scene_director import build_shot_plan, camera_at
from build_character_assets import build_character
from character_assets import asset_manifest
from svg_renderer import render_svg
from timeline_engine import frame_at, validate_timeline
from cartoon_effects import cartoon_effect_state, squash_stretch_at, camera_shake_at

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def _tag(name):
    return f"{{{NS}}}{name}"


def _add(parent, name, attrs=None, text=None):
    node = ET.SubElement(parent, _tag(name), attrs or {})
    node.text = text
    return node


def _wrap_words(text, max_chars):
    """Wrap text deterministically for SVG without dropping words."""
    words = str(text).split()
    lines = []
    current = ""
    for word in words:
        # Split unusually long tokens so they cannot overflow the canvas.
        chunks = [word[i:i + max_chars] for i in range(0, len(word), max_chars)]
        for chunk in chunks:
            candidate = f"{current} {chunk}".strip()
            if current and len(candidate) > max_chars:
                lines.append(current)
                current = chunk
            else:
                current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def _add_wrapped_text(parent, text, *, x, y, max_chars, max_lines,
                      font_size, line_height, fill, anchor="start"):
    """Add readable SVG text lines, preserving the complete source wording."""
    lines = _wrap_words(text, max_chars)
    # Keep every word: shrink only when an unusually long title needs extra lines.
    if len(lines) > max_lines:
        font_size = max(28, int(font_size * max_lines / len(lines)))
        line_height = int(font_size * 1.18)
    node = _add(parent, "text", {
        "x": str(x), "y": str(y), "text-anchor": anchor,
        "fill": fill, "font-size": str(font_size),
        "font-family": "DejaVu Sans", "font-weight": "bold",
    })
    for index, line in enumerate(lines):
        span = ET.SubElement(node, _tag("tspan"), {
            "x": str(x), "dy": "0" if index == 0 else str(line_height),
        })
        span.text = line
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
    _add_wrapped_text(
        root, title, x=72, y=205, max_chars=max(12, int((width - 144) / 39)),
        max_lines=2, font_size=64, line_height=76, fill="#FFFFFF",
    )

    _add(root, "ellipse", {
        "cx": str(width / 2), "cy": "1050", "rx": str(width * 0.43),
        "ry": "410", "fill": "#E2EBE4",
    })

    # Keep a stable two-shot stage. Close-ups translate the active character
    # to center and fully hide the off-screen partner instead of leaving a
    # distracting, partially cropped body at the frame edge.
    scale = min(0.76, 0.62 * camera["scale"])
    centers = {"BIMO": width * 0.32, "JAKA": width * 0.68}

    for name in ("BIMO", "JAKA"):
        pose_data = state.characters[name]
        pose = pose_data["composition"]["pose"]
        expression = pose_data["composition"]["expression"]
        character_svg = ET.fromstring(render_svg(
            name, pose, time_seconds, expression, root_dir,
            pose_data["composition"]["motion_intensity"], pose_data["facial"]
        ))
        visibility = camera.get("visibility", {}).get(name, 1.0 if camera["focus"] == "BOTH" or camera["focus"] == name else 0.0)
        effects = cartoon_effect_state(
            pose, expression, time_seconds,
            intensity=pose_data["composition"].get("motion_intensity", 1.0),
        )
        squash_x, squash_y = squash_stretch_at(
            time_seconds, pose,
            intensity=pose_data["composition"].get("motion_intensity", 1.0),
        )
        shake_x, shake_y = camera_shake_at(time_seconds - active[0], expression, pose_data["composition"].get("motion_intensity", 1.0)) if name == speaker else (0.0, 0.0)
        translate_x = centers[name] - 500 * scale + camera.get("x", 0.0) * width + shake_x
        translate_y = 650 + camera.get("y", 0.0) * height + 1000 * scale * (1.0 - squash_y) + shake_y
        wrapper = _add(root, "g", {
            "id": name.lower(),
            "opacity": f"{visibility:.3f}",
            "transform": f"translate({translate_x:.2f} {translate_y:.2f}) scale({scale * squash_x:.4f} {scale * squash_y:.4f})",
            "data-speaking": "true" if name == speaker else "false",
            "data-camera-visible": "true" if visibility >= 0.999 else "false",
            "data-viseme": (pose_data.get("viseme") or {}).get("symbol", "REST"),
            "data-mouth-shape": pose_data["facial"]["mouth_shape"],
            "data-mouth-open": f"{pose_data['facial']['mouth_open']:.3f}",
            "data-cartoon-squash-x": f"{squash_x:.4f}",
            "data-cartoon-squash-y": f"{squash_y:.4f}",
        })
        for child in list(character_svg):
            if child.tag != _tag("title"):
                wrapper.append(child)

    # Cartoon accents are drawn above the character layer and below captions.
    for name in ("BIMO", "JAKA"):
        pose_data = state.characters[name]
        pose = pose_data["composition"]["pose"]
        expression = pose_data["composition"]["expression"]
        effects = cartoon_effect_state(
            pose, expression, time_seconds,
            intensity=pose_data["composition"].get("motion_intensity", 1.0),
        )
        visibility = camera.get("visibility", {}).get(name, 1.0 if camera["focus"] == "BOTH" or camera["focus"] == name else 0.0)
        if visibility <= 0.05:
            continue
        cx = centers[name] + camera.get("x", 0.0) * width
        foot_y = 650 + camera.get("y", 0.0) * height + 920 * scale
        if effects["speed_lines"]:
            lines = _add(root, "g", {"id": f"{name.lower()}-speed-lines", "opacity": f"{visibility * effects['speed_strength']:.3f}", "fill": "none", "stroke": "#FFFFFF", "stroke-width": "13", "stroke-linecap": "round"})
            for offset in (-110, -55, 0):
                _add(lines, "path", {"d": f"M{cx - 210 + offset:.1f} {foot_y - 210 + offset * 0.12:.1f} l-72 24"})
        if effects["dust_puff"]:
            dust = _add(root, "g", {"id": f"{name.lower()}-dust-puff", "opacity": f"{visibility * effects['dust_strength']:.3f}", "fill": "#D6C8A8", "stroke": "#A99672", "stroke-width": "5"})
            for dx, dy, rx, ry in ((-70, 0, 34, 20), (-30, -18, 28, 22), (12, -4, 38, 24)):
                _add(dust, "ellipse", {"cx": f"{cx + dx:.1f}", "cy": f"{foot_y + dy:.1f}", "rx": str(rx), "ry": str(ry)})
        head_y = 650 + camera.get("y", 0.0) * height + 285 * scale
        if effects["sparkles"]:
            sparkles = _add(root, "g", {"id": f"{name.lower()}-sparkles", "opacity": f"{visibility * 0.85:.3f}", "fill": "#FFD45C", "stroke": "#A97728", "stroke-width": "4"})
            for dx, dy, radius in ((-145, -55, 15), (150, -5, 12), (112, 90, 9)):
                sx, sy = cx + dx * scale, head_y + dy * scale
                points = []
                for index in range(8):
                    angle = math.pi * 2 * index / 8
                    r = radius * (1.0 if index % 2 == 0 else 0.34) * scale
                    points.append(f"{sx + math.cos(angle) * r:.1f},{sy + math.sin(angle) * r:.1f}")
                _add(sparkles, "polygon", {"points": " ".join(points)})
        if effects["thought_bubble"]:
            thought = _add(root, "g", {"id": f"{name.lower()}-thought-bubble", "opacity": f"{visibility * 0.9:.3f}", "fill": "#FFFFFF", "stroke": "#62574E", "stroke-width": "5"})
            for dx, dy, radius in ((105, -95, 8), (130, -135, 13), (165, -185, 20)):
                _add(thought, "circle", {"cx": f"{cx + dx * scale:.1f}", "cy": f"{head_y + dy * scale:.1f}", "r": f"{radius * scale:.1f}"})
        if effects["sweat_drop"]:
            sx, sy = cx + 155 * scale, head_y - 55 * scale
            _add(root, "path", {"id": f"{name.lower()}-sweat-drop", "d": f"M{sx:.1f} {sy:.1f} C{sx-24*scale:.1f} {sy+30*scale:.1f} {sx-14*scale:.1f} {sy+48*scale:.1f} {sx:.1f} {sy+48*scale:.1f} C{sx+20*scale:.1f} {sy+48*scale:.1f} {sx+24*scale:.1f} {sy+28*scale:.1f} {sx:.1f} {sy:.1f} Z", "fill": "#7BD2F2", "stroke": "#326D88", "stroke-width": "4"})
        if effects["emphasis_lines"]:
            emphasis = _add(root, "g", {"id": f"{name.lower()}-emphasis-lines", "opacity": f"{visibility * 0.75:.3f}", "fill": "none", "stroke": "#F2B84B", "stroke-width": "7", "stroke-linecap": "round"})
            for index in range(3):
                y = head_y + (35 + index * 28) * scale
                _add(emphasis, "path", {"d": f"M{cx - 155*scale:.1f} {y:.1f} q{-34*scale:.1f} {-15*scale:.1f} {-62*scale:.1f} 0"})
        if effects["impact_burst"]:
            burst = _add(root, "g", {"id": f"{name.lower()}-impact-burst", "opacity": f"{visibility * effects['impact_strength']:.3f}", "fill": "#FFD45C", "stroke": "#E58B32", "stroke-width": "8", "stroke-linejoin": "round"})
            points = []
            for index in range(16):
                angle = math.pi * 2 * index / 16
                radius = 76 if index % 2 == 0 else 35
                points.append(f"{cx + math.cos(angle) * radius:.1f},{foot_y - 420 + math.sin(angle) * radius:.1f}")
            _add(burst, "polygon", {"points": " ".join(points)})

    _add(root, "rect", {
        "x": "58", "y": "1510", "width": str(width - 116), "height": "300",
        "rx": "38", "fill": "#FFFFFF", "stroke": "#246F5D", "stroke-width": "8",
    })
    _add_wrapped_text(
        root, caption, x=width / 2, y=1600,
        max_chars=max(12, int((width - 180) / 28)),
        max_lines=3, font_size=44, line_height=54,
        fill="#19352E", anchor="middle",
    )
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
    frame_count = int(math.ceil(duration * fps))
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
