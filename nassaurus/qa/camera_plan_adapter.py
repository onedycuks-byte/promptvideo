"""Convert validated portrait camera plans into renderer-neutral directives.

This adapter deliberately does not reach into Nassaurus v24 internals. The
original engine bundle is distributed as an archive, and its live camera
objects are not exposed through a stable public API yet. A renderer-specific
bridge must consume these directives before they can affect rendered frames.
"""
from __future__ import annotations

from typing import Any

from nassaurus.qa.camera_plan import validate_camera_plan


def build_camera_directives(plan: Any) -> dict[str, Any]:
    """Return normalized framing directives for each shot in a valid plan."""
    errors = validate_camera_plan(plan)
    if errors:
        raise ValueError("invalid camera plan: " + "; ".join(errors))

    directives = []
    for shot in plan["shots"]:
        bounds = shot["subject_bounds"]
        anchor = shot["subject_anchor"]
        ratio = shot["character_height_ratio"]
        # Positive offsets mean the subject is right/down of canvas center.
        directives.append({
            "shot_id": shot["id"],
            "shot_size": shot["shot_size"],
            "camera_target": dict(shot["camera_target"]),
            "subject_anchor": dict(anchor),
            "normalized_subject_bounds": dict(bounds),
            "frame_offset": {
                "x": round(anchor["x"] - 0.5, 6),
                "y": round(anchor["y"] - 0.5, 6),
            },
            "target_character_height_ratio": round(
                (ratio["min"] + ratio["max"]) / 2, 6
            ),
            "character_height_ratio_tolerance": {
                "min": ratio["min"], "max": ratio["max"]
            },
            "transition": shot["transition"],
        })

    return {
        "version": 1,
        "coordinate_space": "normalized_top_left",
        "aspect_ratio": plan["aspect_ratio"],
        "safe_zone": dict(plan["safe_zone"]),
        "overlay_regions": [dict(x) for x in plan.get("overlay_regions", [])],
        "shots": directives,
        "renderer_binding": "pending_v24_camera_api",
    }
