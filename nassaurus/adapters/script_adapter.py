"""Translate an existing PromptVideo knowledge script into a neutral storyboard."""
from __future__ import annotations

from typing import Any

from nassaurus.core.schema import validate_production_brief


def script_to_production_brief(
    script: dict[str, Any],
    *,
    duration_seconds: float = 30.0,
    character_ids: list[str] | None = None,
    visual_style: str = "hybrid",
) -> dict[str, Any]:
    """Create a renderer-neutral brief; this function does not render media."""
    if not isinstance(script, dict):
        raise ValueError("script must be an object")
    title = script.get("title")
    narration = script.get("narration")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("script.title is required")
    if not isinstance(narration, str) or not narration.strip():
        raise ValueError("script.narration is required")

    captions = script.get("captions") or [title, narration]
    captions = [str(item).strip() for item in captions if str(item).strip()]
    if not captions:
        captions = [title, narration]

    ids = list(dict.fromkeys(character_ids or []))
    duration = float(duration_seconds)
    segment = duration / len(captions)
    scenes = []
    for index, caption in enumerate(captions):
        start = round(index * segment, 3)
        end = round(duration if index == len(captions) - 1 else (index + 1) * segment, 3)
        scenes.append({
            "id": f"scene-{index + 1:02d}",
            "start": start,
            "end": end,
            "visual_description": f"Visualize the educational idea: {caption}",
            "dialogue": narration if index == 0 else "",
            "character_ids": ids,
            "action": "present_and_explain" if ids else "environmental_visual_storytelling",
            "expression": "friendly" if ids else "none",
            "camera": "medium_portrait" if ids else "cinematic_portrait",
            "transition": "cut" if index == 0 else "dissolve",
            "caption": caption,
        })

    storyboard = {
        "title": title.strip(),
        "duration_seconds": duration,
        "character_ids": ids,
        "scenes": scenes,
    }
    brief = {
        "title": title.strip(),
        "topic": script.get("category", "Edukasi"),
        "script_id": script.get("id"),
        "narration": narration.strip(),
        "duration_seconds": duration,
        "character_ids": ids,
        "visual_style": visual_style,
        "audio": {
            "provider": "promptvideo_edge_tts",
            "music": False,
            "dialogue_source": "existing_script_narration",
        },
        "storyboard": storyboard,
    }
    return validate_production_brief(brief)
