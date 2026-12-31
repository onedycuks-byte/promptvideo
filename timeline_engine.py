"""Dialogue-driven timeline that combines animation states and character composition.

This module is deterministic planning data only. It does not render images, audio, or video.
"""
from dataclasses import dataclass
from typing import Sequence, Tuple

from character_animation import DialogueTurn, character_states
from character_composer import compose_character
from acting_engine import acting_at, build_acting_plan
from facial_animation import build_facial_state
from phoneme_lipsync import (
    build_viseme_timeline_from_words,
    viseme_for_text_time,
    viseme_from_word_timeline,
)


POSE_ALIASES = {
    "reacting": "listening",
    "concerned": "listening",
    "thinking": "thinking",
    "laughing": "laughing",
    "questioning": "questioning",
    "explaining": "explaining",
    "listening": "listening",
    "encouraging": "encouraging",
    "walking": "walking",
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
    word_timeline=None,
) -> TimelineFrame:
    """Build composed Bimo/Jaka states for a timestamp without rendering."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("; ".join(errors))

    word_visemes = build_viseme_timeline_from_words(word_timeline) if word_timeline is not None else None
    frame_number = round(time_seconds * fps)
    states = character_states(timeline, time_seconds, frame_number, fps)
    acting_plan = build_acting_plan(timeline)
    performance = acting_at(acting_plan, time_seconds)
    composed = {}
    for name, state in states.items():
        acting = performance[name]
        pose = POSE_ALIASES.get(acting.pose, POSE_ALIASES.get(state.pose, "listening"))
        expression = acting.emotion if acting.emotion in (
            "neutral", "curious", "concerned", "surprised", "encouraging", "sad", "happy"
        ) else state.expression
        active_turn = next(
            (turn for turn in timeline if turn[0] <= time_seconds < turn[1]),
            None,
        )
        active_text = active_turn[3] if active_turn else ""
        is_active_speaker = bool(active_turn and active_turn[2] == name and acting.speaking)
        viseme = None
        if is_active_speaker:
            if word_visemes is not None:
                viseme = viseme_from_word_timeline(word_visemes, time_seconds, speaker=name)
            else:
                viseme = viseme_for_text_time(
                    active_text,
                    time_seconds - active_turn[0],
                    active_turn[1] - active_turn[0],
                )
        facial = build_facial_state(
            name,
            time_seconds,
            expression=expression,
            speaking=acting.speaking,
            gaze_target=acting.gaze_target,
            intensity=acting.intensity,
            text=active_text if acting.speaking else "",
            mouth_override=viseme if is_active_speaker else None,
        )
        composed[name] = {
            "animation": state,
            "acting": acting,
            "facial": facial,
            "viseme": viseme if is_active_speaker else None,
            "composition": compose_character(
                name,
                pose_name=pose,
                time_seconds=time_seconds,
                expression_name=expression,
                motion_intensity=acting.intensity,
                facial_state=facial,
                gesture=acting.gesture,
            ),
        }
    return TimelineFrame(float(time_seconds), frame_number, composed)
