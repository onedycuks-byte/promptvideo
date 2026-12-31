"""Dialogue intent and performance planning for PromptVideo.

This module produces deterministic acting metadata only; it does not render media.
"""
from dataclasses import dataclass
import re
from typing import Sequence, Tuple



@dataclass(frozen=True)
class ActingState:
    character: str
    emotion: str
    pose: str
    gesture: str
    gaze_target: str
    intensity: float
    speaking: bool


# Ordered keyword groups: first matching intent wins.
INTENT_KEYWORDS = (
    ("walking", ("berjalan", "melangkah", "jalan bersama", "ayo jalan")),
    ("laughing", ("haha", "hahaha", "wkwk", "lucu", "tertawa", "ngakak")),
    ("sad", ("sedih", "kecewa", "kehilangan", "menangis", "gagal")),
    ("surprised", ("wah", "astaga", "serius", "benarkah", "masa")),
    ("thinking", ("hmm", "berpikir", "menurutku", "merenung", "memikirkan")),
    ("encouraging", ("semangat", "jangan menyerah", "kamu bisa", "terus mencoba", "ayo")),
    ("explaining", ("karena", "caranya", "langkah", "pertama", "kedua", "yaitu", "mulailah")),
    ("questioning", ("?", "apa", "siapa", "kapan", "dimana", "di mana")),
)


INTENT_PERFORMANCE = {
    "walking": ("encouraging", "walking", "walking", 0.8),
    "laughing": ("happy", "reacting", "shoulder_bounce", 0.9),
    "sad": ("sad", "concerned", "hands_close", 0.65),
    "surprised": ("surprised", "reacting", "lean_back", 0.95),
    "thinking": ("curious", "thinking", "chin_touch", 0.55),
    "encouraging": ("encouraging", "encouraging", "open_palm", 0.85),
    "explaining": ("concerned", "explaining", "hand_sweep", 0.7),
    "questioning": ("curious", "questioning", "question_palm", 0.65),
    "neutral": ("neutral", "listening", "idle", 0.25),
}


def classify_intent(text: str, fallback: str = "neutral") -> str:
    """Classify a dialogue line using simple Indonesian/English keyword cues."""
    if not isinstance(text, str):
        raise TypeError("dialogue text must be a string")
    normalized = re.sub(r"\s+", " ", text.casefold())
    for intent, keywords in INTENT_KEYWORDS:
        if any(keyword in normalized for keyword in keywords):
            return intent
    return fallback if fallback in INTENT_PERFORMANCE else "neutral"


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def build_acting_plan(timeline: Sequence[Tuple[float, float, str, str]]) -> Tuple[dict, ...]:
    """Build one speaker/listener performance cue per dialogue turn."""
    from timeline_engine import validate_timeline

    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("; ".join(errors))
    plan = []
    for index, (start, end, speaker, text) in enumerate(timeline):
        fallback = ("questioning", "explaining", "surprised", "encouraging")[index % 4]
        intent = classify_intent(text, fallback)
        emotion, pose, gesture, intensity = INTENT_PERFORMANCE[intent]
        listener = "JAKA" if speaker == "BIMO" else "BIMO"
        plan.append({
            "start": float(start),
            "end": float(end),
            "speaker": speaker,
            "listener": listener,
            "intent": intent,
            "states": {
                speaker: ActingState(speaker, emotion, pose, gesture, listener, intensity, True),
                listener: ActingState(listener, "curious", "listening", "subtle_nod", speaker, 0.3, False),
            },
        })
    return tuple(plan)


def acting_at(
    plan: Sequence[dict],
    time_seconds: float,
    transition_seconds: float = 0.22,
) -> dict:
    """Return active acting cues with eased intensity at turn boundaries."""
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    if transition_seconds < 0:
        raise ValueError("transition_seconds must be non-negative")
    active = next((item for item in plan if item["start"] <= time_seconds < item["end"]), None)
    if active is None:
        return {
            name: ActingState(name, "neutral", "listening", "idle", "BOTH", 0.0, False)
            for name in ("BIMO", "JAKA")
        }

    fade_in = 1.0 if transition_seconds == 0 else _smoothstep(
        (time_seconds - active["start"]) / transition_seconds
    )
    fade_out = 1.0 if transition_seconds == 0 else _smoothstep(
        (active["end"] - time_seconds) / transition_seconds
    )
    blend = min(fade_in, fade_out)
    result = {}
    for name, state in active["states"].items():
        result[name] = ActingState(
            character=state.character,
            emotion=state.emotion,
            pose=state.pose,
            gesture=state.gesture,
            gaze_target=state.gaze_target,
            intensity=round(state.intensity * blend, 4),
            speaking=state.speaking,
        )
    return result
