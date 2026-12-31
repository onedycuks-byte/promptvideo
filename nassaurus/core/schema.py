"""Small, dependency-free contracts for the experimental production brief."""
from __future__ import annotations

from typing import Any


MODES = {"legacy", "nassaurus", "hybrid"}
VISUAL_STYLES = {"hybrid", "2d", "3d", "cinematic", "illustration", "footage"}


class ContractError(ValueError):
    """Raised when an integration payload violates the shared contract."""


def validate_pipeline_config(config: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ContractError("pipeline config must be an object")
    mode = config.get("default_mode")
    if mode not in MODES:
        raise ContractError(f"default_mode must be one of {sorted(MODES)}")
    if config.get("production_mode", "legacy") != "legacy":
        raise ContractError("production_mode must remain legacy until release approval")
    if config.get("allow_experimental_scheduled_render") is not False:
        raise ContractError("experimental scheduled rendering must remain disabled")
    output = config.get("output")
    if not isinstance(output, dict):
        raise ContractError("output must be an object")
    for key in ("width", "height", "fps"):
        if not isinstance(output.get(key), int) or output[key] <= 0:
            raise ContractError(f"output.{key} must be a positive integer")
    return config


def validate_storyboard(storyboard: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(storyboard, dict):
        raise ContractError("storyboard must be an object")
    if not storyboard.get("title") or not isinstance(storyboard["title"], str):
        raise ContractError("storyboard.title is required")
    scenes = storyboard.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ContractError("storyboard.scenes must be a non-empty list")
    known_characters = set(storyboard.get("character_ids", []))
    previous_end = 0.0
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            raise ContractError(f"scene {index} must be an object")
        for field in ("id", "visual_description", "dialogue", "camera", "action"):
            if field not in scene:
                raise ContractError(f"scene {index} missing {field}")
        start, end = scene.get("start"), scene.get("end")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            raise ContractError(f"scene {index} start/end must be numeric")
        if start < 0 or end <= start or start < previous_end:
            raise ContractError(f"scene {index} has invalid or overlapping timing")
        previous_end = float(end)
        for character_id in scene.get("character_ids", []):
            if character_id not in known_characters:
                raise ContractError(f"scene {index} references unknown character {character_id}")
    return storyboard


def validate_production_brief(brief: dict[str, Any]) -> dict[str, Any]:
    required = ("title", "topic", "narration", "duration_seconds", "visual_style", "storyboard")
    for field in required:
        if field not in brief:
            raise ContractError(f"production brief missing {field}")
    if not isinstance(brief["duration_seconds"], (int, float)) or brief["duration_seconds"] <= 0:
        raise ContractError("duration_seconds must be positive")
    if brief["visual_style"] not in VISUAL_STYLES:
        raise ContractError(f"visual_style must be one of {sorted(VISUAL_STYLES)}")
    validate_storyboard(brief["storyboard"])
    return brief
