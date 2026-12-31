"""Compose hierarchical character-part transforms from rig and pose data.

This module computes SVG transforms only. It does not create images or videos.
"""
import math
from typing import Dict, Tuple

from character_rig import (
    BIMO_RIG, JAKA_RIG, POSE_LIBRARY, EXPRESSIONS, pose_at, refine_pose, apply_gesture, validate_rig,
)
from character_assets import asset_manifest


RIGS = {"BIMO": BIMO_RIG, "JAKA": JAKA_RIG}


def _multiply(a: Tuple[float, ...], b: Tuple[float, ...]) -> Tuple[float, ...]:
    """Multiply two 2D affine matrices represented as (a,b,c,d,e,f)."""
    a1, b1, c1, d1, e1, f1 = a
    a2, b2, c2, d2, e2, f2 = b
    return (
        a1*a2 + c1*b2, b1*a2 + d1*b2,
        a1*c2 + c1*d2, b1*c2 + d1*d2,
        a1*e2 + c1*f2 + e1, b1*e2 + d1*f2 + f1,
    )


def _translate(x: float, y: float) -> Tuple[float, ...]:
    return (1.0, 0.0, 0.0, 1.0, x, y)


def _rotation(degrees: float) -> Tuple[float, ...]:
    radians = math.radians(degrees)
    cosine, sine = math.cos(radians), math.sin(radians)
    return (cosine, sine, -sine, cosine, 0.0, 0.0)


def _part_matrix(pivot: Tuple[float, float], degrees: float) -> Tuple[float, ...]:
    x, y = pivot
    return _multiply(_multiply(_translate(x, y), _rotation(degrees)), _translate(-x, -y))


def _matrix_string(matrix: Tuple[float, ...]) -> str:
    return "matrix(" + " ".join(f"{value:.5f}" for value in matrix) + ")"


def _blend_pose(base: Dict[str, float], target: Dict[str, float], amount: float) -> Dict[str, float]:
    """Blend joint angles using the shortest rotation path."""
    strength = max(0.0, min(1.0, float(amount)))
    result = {}
    for joint in set(base) | set(target):
        start = float(base.get(joint, 0.0))
        end = float(target.get(joint, 0.0))
        delta = (end - start + 180.0) % 360.0 - 180.0
        result[joint] = start + delta * strength
    return result


def compose_character(character_name: str, pose_name: str = "idle",
                      time_seconds: float = 0.0,
                      expression_name: str = "neutral",
                      motion_intensity: float = 1.0,
                      facial_state: dict | None = None,
                      gesture: str = "idle") -> dict:
    """Return ordered asset layers and hierarchical SVG transforms."""
    name = character_name.upper()
    if name not in RIGS:
        raise KeyError(f"unknown character: {character_name}")
    if pose_name not in POSE_LIBRARY:
        raise KeyError(f"unknown pose: {pose_name}")
    if expression_name not in EXPRESSIONS:
        raise KeyError(f"unknown expression: {expression_name}")

    rig = RIGS[name]
    errors = validate_rig(rig)
    if errors:
        raise ValueError("; ".join(errors))

    strength = max(0.0, min(1.0, float(motion_intensity)))
    # Blend the main pose from a neutral idle stance. Previously only
    # secondary motion and gestures respected intensity, so a new dialogue
    # turn could snap the arms/head into a full pose on its first frame.
    neutral_pose = pose_at(POSE_LIBRARY["idle"], time_seconds)
    target_pose = pose_at(POSE_LIBRARY[pose_name], time_seconds)
    pose = _blend_pose(neutral_pose, target_pose, strength)
    pose = refine_pose(pose, time_seconds, pose_name, strength)
    pose = apply_gesture(pose, gesture, time_seconds, strength)
    expression = EXPRESSIONS[expression_name]
    parts = {part.name: part for part in rig.parts}
    world: Dict[str, Tuple[float, ...]] = {}
    pending = set(parts)

    # Resolve parent transforms without relying on the declaration order.
    while pending:
        progressed = False
        for part_name in tuple(pending):
            part = parts[part_name]
            if part.parent is not None and part.parent not in world:
                continue
            angle = pose.get(part_name, expression.get(part_name, 0.0))
            low, high = part.angle_limits
            angle = max(low, min(high, angle))
            local = _part_matrix(part.pivot, angle)
            parent_matrix = world.get(part.parent, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0))
            world[part_name] = _multiply(parent_matrix, local)
            pending.remove(part_name)
            progressed = True
        if not progressed:
            raise ValueError("rig contains a parent cycle")

    manifest = asset_manifest(name)
    return {
        "character": name,
        "pose": pose_name,
        "gesture": gesture,
        "expression": expression_name,
        "time_seconds": float(time_seconds),
        "motion_intensity": strength,
        "canvas": manifest["canvas"],
        "palette": manifest["palette"],
        "layers": manifest["layers"],
        "parts": {
            part_name: {
                "parent": parts[part_name].parent,
                "pivot": {"x": parts[part_name].pivot[0], "y": parts[part_name].pivot[1]},
                "transform": _matrix_string(world[part_name]),
            }
            for part_name in parts
        },
        "face": {**dict(expression), **(facial_state or {})},
    }
