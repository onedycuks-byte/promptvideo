"""Dialogue-aware shot planning and virtual camera movement for PromptVideo.

This module creates scene metadata only; it never renders frames or video.
"""
from dataclasses import dataclass
from typing import Sequence, Tuple

from character_animation import DialogueTurn, active_turn_index


@dataclass(frozen=True)
class Shot:
    start: float
    end: float
    kind: str
    focus: str
    camera_scale: float
    camera_x: float
    camera_y: float
    reason: str


def _validate_dialogue(timeline: Sequence[DialogueTurn]) -> Tuple[str, ...]:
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


def build_shot_plan(timeline: Sequence[DialogueTurn]) -> Tuple[Shot, ...]:
    """Create a shot for each dialogue turn, with short two-shot bookends."""
    errors = _validate_dialogue(timeline)
    if errors:
        raise ValueError("; ".join(errors))
    if not timeline:
        return ()
    shots = []
    for index, (start, end, speaker, _text) in enumerate(timeline):
        if index == 0 or index == len(timeline) - 1:
            kind, focus, scale, x, reason = (
                "two_shot", "BOTH", 1.0, 0.0, "Establish or close the conversation"
            )
        elif index % 2 == 1:
            kind, focus, scale, x, reason = (
                "speaker_closeup", speaker, 1.22,
                0.18 if speaker == "BIMO" else -0.18,
                "Center the active speaker for a clean close-up"
            )
        else:
            listener = "JAKA" if speaker == "BIMO" else "BIMO"
            kind, focus, scale, x, reason = (
                "reaction", listener, 1.12,
                0.18 if listener == "BIMO" else -0.18,
                "Center the listener for a reaction shot"
            )
        shots.append(Shot(float(start), float(end), kind, focus, scale, x, 0.0, reason))
    return tuple(shots)


def shot_at(shots: Sequence[Shot], time_seconds: float):
    """Return the active shot, or None during gaps/outside the plan."""
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    for shot in shots:
        if shot.start <= time_seconds < shot.end:
            return shot
    return None


def camera_at(shots: Sequence[Shot], time_seconds: float) -> dict:
    """Return a smoothed camera state, interpolating toward the next shot."""
    current = shot_at(shots, time_seconds)
    if current is None:
        return {"kind": "two_shot", "focus": "BOTH", "scale": 1.0, "x": 0.0, "y": 0.0, "visibility": {"BIMO": 1.0, "JAKA": 1.0}}
    next_shot = next((item for item in shots if item.start >= current.end), None)
    # Ease the final 15% of a shot toward the next composition to avoid abrupt cuts.
    blend_start = current.end - max(0.12, (current.end - current.start) * 0.15)
    amount = 0.0
    if next_shot is not None and time_seconds > blend_start:
        progress = min(1.0, (time_seconds - blend_start) / (current.end - blend_start))
        amount = progress * progress * (3.0 - 2.0 * progress)
    target = next_shot or current
    current_visibility = {
        "BIMO": 1.0 if current.focus in ("BIMO", "BOTH") else 0.0,
        "JAKA": 1.0 if current.focus in ("JAKA", "BOTH") else 0.0,
    }
    target_visibility = {
        "BIMO": 1.0 if target.focus in ("BIMO", "BOTH") else 0.0,
        "JAKA": 1.0 if target.focus in ("JAKA", "BOTH") else 0.0,
    }
    visibility = {
        name: current_visibility[name] + (target_visibility[name] - current_visibility[name]) * amount
        for name in ("BIMO", "JAKA")
    }
    return {
        "kind": current.kind,
        "focus": current.focus,
        "scale": current.camera_scale + (target.camera_scale - current.camera_scale) * amount,
        "x": current.camera_x + (target.camera_x - current.camera_x) * amount,
        "y": current.camera_y + (target.camera_y - current.camera_y) * amount,
        "visibility": visibility,
        "transition_progress": amount,
    }


def validate_shot_plan(shots: Sequence[Shot]) -> Tuple[str, ...]:
    errors = []
    previous_end = 0.0
    for index, shot in enumerate(shots):
        if shot.start < 0 or shot.end <= shot.start:
            errors.append(f"shot {index}: invalid time range")
        if shot.start < previous_end:
            errors.append(f"shot {index}: overlap or out of order")
        if shot.focus not in ("BIMO", "JAKA", "BOTH"):
            errors.append(f"shot {index}: invalid focus")
        if shot.camera_scale < 1.0:
            errors.append(f"shot {index}: camera scale must be at least 1")
        previous_end = shot.end
    return tuple(errors)
