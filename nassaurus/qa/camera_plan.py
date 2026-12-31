"""Validate camera/framing plans for experimental portrait Nassaurus renders.

Coordinates are normalized to [0, 1], with origin at the top-left.
This module validates planning metadata only; it does not control the v24
Three.js camera until a renderer adapter explicitly consumes the plan.
"""
from __future__ import annotations

from typing import Any


SHOT_SIZES = {"extreme_close_up", "close_up", "medium_close_up", "medium",
              "medium_wide", "wide", "extreme_wide"}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _rect(value: Any, name: str, errors: list[str]) -> tuple[float, float, float, float] | None:
    if not isinstance(value, dict):
        errors.append(f"{name} must be an object")
        return None
    keys = ("x", "y", "width", "height")
    if any(not _number(value.get(k)) for k in keys):
        errors.append(f"{name} requires numeric x, y, width, height")
        return None
    x, y, w, h = (float(value[k]) for k in keys)
    if w <= 0 or h <= 0:
        errors.append(f"{name} width and height must be positive")
        return None
    if x < 0 or y < 0 or x + w > 1 or y + h > 1:
        errors.append(f"{name} must stay inside normalized canvas [0,1]")
        return None
    return x, y, w, h


def _inside(inner: tuple[float, float, float, float],
            outer: tuple[float, float, float, float]) -> bool:
    ix, iy, iw, ih = inner
    ox, oy, ow, oh = outer
    return ix >= ox and iy >= oy and ix + iw <= ox + ow and iy + ih <= oy + oh


def _overlap(a: tuple[float, float, float, float],
             b: tuple[float, float, float, float]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def validate_camera_plan(plan: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(plan, dict):
        return ["camera plan must be an object"]
    if plan.get("version") != 1:
        errors.append("camera plan version must be 1")
    if plan.get("aspect_ratio") != "9:16":
        errors.append('aspect_ratio must be "9:16"')

    safe = _rect(plan.get("safe_zone"), "safe_zone", errors)
    overlays = plan.get("overlay_regions", [])
    if not isinstance(overlays, list):
        errors.append("overlay_regions must be a list")
        overlays = []
    overlay_rects = []
    for index, overlay in enumerate(overlays):
        rect = _rect(overlay, f"overlay_regions[{index}]", errors)
        if rect:
            overlay_rects.append(rect)

    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        errors.append("shots must be a non-empty list")
        return errors

    seen: set[str] = set()
    for index, shot in enumerate(shots):
        label = f"shots[{index}]"
        if not isinstance(shot, dict):
            errors.append(f"{label} must be an object")
            continue
        shot_id = shot.get("id")
        if not isinstance(shot_id, str) or not shot_id.strip():
            errors.append(f"{label}.id must be a non-empty string")
        elif shot_id in seen:
            errors.append(f"duplicate shot id: {shot_id}")
        else:
            seen.add(shot_id)

        if shot.get("shot_size") not in SHOT_SIZES:
            errors.append(f"{label}.shot_size is not supported")
        anchor = shot.get("subject_anchor")
        if not isinstance(anchor, dict) or any(
            not _number(anchor.get(k)) or not 0 <= anchor[k] <= 1
            for k in ("x", "y")
        ):
            errors.append(f"{label}.subject_anchor x/y must be normalized 0..1")

        bounds = _rect(shot.get("subject_bounds"), f"{label}.subject_bounds", errors)
        if bounds and safe and not _inside(bounds, safe):
            errors.append(f"{label}.subject_bounds must remain inside safe_zone")
        if bounds:
            for oi, overlay in enumerate(overlay_rects):
                if _overlap(bounds, overlay):
                    errors.append(f"{label}.subject_bounds overlaps overlay_regions[{oi}]")

        ratio = shot.get("character_height_ratio")
        if (not isinstance(ratio, dict)
            or not _number(ratio.get("min"))
            or not _number(ratio.get("max"))
            or not 0 < ratio["min"] <= ratio["max"] <= 1):
            errors.append(f"{label}.character_height_ratio must satisfy 0 < min <= max <= 1")

        target = shot.get("camera_target")
        if not isinstance(target, dict) or any(
            not _number(target.get(k)) for k in ("x", "y", "z")
        ):
            errors.append(f"{label}.camera_target requires numeric x, y, z")

        if shot.get("transition") not in {"cut", "dissolve", "ease"}:
            errors.append(f"{label}.transition must be cut, dissolve, or ease")

    return errors
