"""Pure animation planning utilities for PromptVideo.

This module computes character states only. It does not create images, audio, or video,
so it can be tested quickly without invoking the render pipeline.
"""
from dataclasses import dataclass
import math
from typing import Sequence, Tuple

DialogueTurn = Tuple[float, float, str, str]

TURN_EXPRESSIONS = {
    0: "curious",
    1: "concerned",
    2: "surprised",
    3: "encouraging",
}

TURN_POSES = {
    0: "questioning",
    1: "explaining",
    2: "reacting",
    3: "encouraging",
}


@dataclass(frozen=True)
class CharacterState:
    name: str
    speaking: bool
    expression: str
    pose: str
    mouth_open: bool
    blink: bool
    body_bob: float
    gesture: float
    head_turn: float


def active_turn_index(timeline: Sequence[DialogueTurn], time_seconds: float) -> int:
    """Return the active dialogue turn, or -1 during pauses/outside dialogue."""
    for index, (start, end, _speaker, _text) in enumerate(timeline):
        if start <= time_seconds < end:
            return index
    return -1


def _smooth_pulse(value: float) -> float:
    """Smooth periodic pulse in the 0..1 range."""
    return (math.sin(value) + 1.0) / 2.0


def character_states(
    timeline: Sequence[DialogueTurn],
    time_seconds: float,
    frame_number: int,
    fps: int = 12,
) -> dict:
    """Compute deterministic Bimo/Jaka animation states for one frame."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    if time_seconds < 0 or frame_number < 0:
        raise ValueError("time_seconds and frame_number must be non-negative")

    turn_index = active_turn_index(timeline, time_seconds)
    speaker = timeline[turn_index][2] if turn_index >= 0 else None
    expression = TURN_EXPRESSIONS.get(turn_index, "neutral")
    pose = TURN_POSES.get(turn_index, "listening")

    # Mouth movement is only enabled for the current speaker. This is a timed
    # animation cue, not phoneme-level lip synchronization.
    mouth_open = speaker is not None and math.sin(2 * math.pi * 4.2 * time_seconds) > -0.15
    phase = frame_number * 0.34
    blink_bimo = frame_number % 83 in (0, 1)
    blink_jaka = frame_number % 97 in (0, 1)

    result = {}
    for name in ("BIMO", "JAKA"):
        speaking = speaker == name
        listener_expression = "concerned" if name == "BIMO" and speaker == "JAKA" else "encouraging" if name == "JAKA" and speaker == "BIMO" else "neutral"
        applies_turn_expression = (
            (name == "BIMO" and turn_index in (0, 2))
            or (name == "JAKA" and turn_index in (1, 3))
        )
        char_expression = expression if applies_turn_expression else listener_expression
        char_pose = pose if speaking else "listening"
        strength = 1.0 if speaking else 0.28
        offset = 0.0 if name == "BIMO" else 1.2
        bob = math.sin(frame_number * 0.22 + offset) * (5.0 if speaking else 2.0)
        gesture = _smooth_pulse(phase + offset) * strength
        # Small head turn toward the active speaker/listener relationship.
        head_turn = (0.12 if name == "BIMO" else -0.12) if not speaking and speaker else 0.0
        result[name] = CharacterState(
            name=name,
            speaking=speaking,
            expression=char_expression,
            pose=char_pose,
            mouth_open=bool(speaking and mouth_open),
            blink=blink_bimo if name == "BIMO" else blink_jaka,
            body_bob=bob,
            gesture=gesture,
            head_turn=head_turn,
        )
    return result
