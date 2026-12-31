"""Dialogue-driven timeline that combines animation states and character composition.

This module is deterministic planning data only. It does not render images, audio, or video.
"""
from dataclasses import dataclass
from typing import Sequence, Tuple

from character_animation import DialogueTurn, character_states
from character_composer import compose_character


POSE_ALIASES = {
    "reacting": "listening",
    "questioning": "questioning",
    "explaining": "explaining",
    "listening": "listening",
    "encouraging": "encouraging",
}


@dataclass(frozen=True)
class TimelineFrame:
    time_seconds: float
    frame_number: int
    characters: dict


def validate_timeline(timeline: Sequence[DialogueTurn]) -> Tuple[str, ...]:
    """Return timing/speaker errors; empty tuple means the timeline is valid."""
    errors = []
    previous_end = 0.0
    for index, turn in enumerate(timeline):
        if len(turn) != 4:
            errors.append(f"turn {index}: expected (start, end, speaker, text)")
            continue
        start, end, speaker, text = turn
        if start < 0 or end <= start:
            errors.append(f"turn {index}: invalid time range")
        if start < previous_end:
            errors.append(f"turn {index}: overlaps or is out of order")
        if speaker not in ("BIMO", "JAKA"):
            errors.append(f"turn {index}: unknown speaker {speaker}")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"turn {index}: dialogue text is empty")
        previous_end = end
    return tuple(errors)


def timeline_duration(timeline: Sequence[DialogueTurn]) -> float:
    """Return the end time of the last dialogue turn (zero for an empty timeline)."""
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("; ".join(errors))
    return max((float(turn[1]) for turn in timeline), default=0.0)


def frame_at(
    timeline: Sequence[DialogueTurn],
    time_seconds: float,
    fps: int = 12,
) -> TimelineFrame:
    """Build composed Bimo/Jaka states for a timestamp without rendering."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("; ".join(errors))

    frame_number = round(time_seconds * fps)
    states = character_states(timeline, time_seconds, frame_number, fps)
    composed = {}
    for name, state in states.items():
        pose = POSE_ALIASES.get(state.pose, "listening")
        composed[name] = {
            "animation": state,
            "composition": compose_character(
                name,
                pose_name=pose,
                time_seconds=time_seconds,
                expression_name=state.expression,
            ),
        }
    return TimelineFrame(float(time_seconds), frame_number, composed)
