"""Deterministic facial performance metadata for Bimo and Jaka.

This module computes eye, gaze, brow, and mouth cues only. It does not render media.
"""
from dataclasses import asdict, dataclass
import math


@dataclass(frozen=True)
class FacialState:
    eye_open: float
    blink: float
    gaze_x: float
    gaze_y: float
    brow_tension: float
    brow_raise: float
    mouth_shape: str
    mouth_open: float
    head_turn: float
    emotion: str


BLINK_PERIODS = {"BIMO": 3.7, "JAKA": 4.1}
BLINK_PHASES = {"BIMO": 0.35, "JAKA": 1.15}
GAZE_TARGETS = {
    "BOTH": (0.0, 0.0),
    "BIMO": (-0.22, 0.0),
    "JAKA": (0.22, 0.0),
    "partner": (0.18, 0.0),
    "camera": (0.0, 0.0),
    "down": (0.0, 0.22),
    "up": (0.0, -0.18),
}


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, float(value)))


def _blink_amount(character, time_seconds):
    period = BLINK_PERIODS[character]
    phase = (time_seconds + BLINK_PHASES[character]) % period
    # A short, smooth blink centered at 0.12 seconds in each cycle.
    distance = abs(phase - 0.12)
    if distance >= 0.085:
        return 0.0
    return 1.0 - (distance / 0.085) ** 2


def build_facial_state(
    character,
    time_seconds,
    expression="neutral",
    speaking=False,
    gaze_target="BOTH",
    intensity=1.0,
    text="",
    mouth_override=None,
):
    """Return normalized face controls for one character at one timestamp."""
    name = character.upper()
    if name not in BLINK_PERIODS:
        raise KeyError(f"unknown character: {character}")
    if not math.isfinite(time_seconds) or time_seconds < 0:
        raise ValueError("time_seconds must be finite and non-negative")
    if not math.isfinite(intensity):
        raise ValueError("intensity must be finite")

    strength = _clamp(intensity)
    blink = _blink_amount(name, time_seconds)
    gaze = GAZE_TARGETS.get(gaze_target, (0.0, 0.0))
    # Tiny eye drift prevents a perfectly frozen stare without obscuring intent.
    drift = math.sin(time_seconds * 1.7 + BLINK_PHASES[name]) * 0.025
    gaze_x = _clamp(0.5 + gaze[0] * strength + drift, 0.0, 1.0)
    gaze_y = _clamp(0.5 + gaze[1] * strength, 0.0, 1.0)

    brow_profiles = {
        "neutral": (0.0, 0.0),
        "curious": (0.15, 0.65),
        "concerned": (0.75, 0.15),
        "surprised": (0.05, 1.0),
        "encouraging": (0.1, 0.55),
        "sad": (0.8, 0.1),
        "happy": (0.0, 0.35),
    }
    brow_tension, brow_raise = brow_profiles.get(expression, (0.0, 0.0))
    brow_tension *= strength
    brow_raise *= strength

    if not speaking:
        mouth_shape, mouth_open = "smile" if expression in ("happy", "encouraging") else "closed", 0.0
    elif expression == "laughing" or any(word in text.casefold() for word in ("haha", "wkwk", "ngakak")):
        mouth_shape = "laugh"
        mouth_open = 0.35 + 0.65 * ((math.sin(time_seconds * 17.0) + 1.0) / 2.0)
    else:
        pulse = (math.sin(2.0 * math.pi * 3.8 * time_seconds + BLINK_PHASES[name]) + 1.0) / 2.0
        mouth_open = _clamp((0.12 + 0.78 * pulse) * strength)
        mouth_shape = "wide" if expression == "surprised" else "smile" if expression in ("happy", "encouraging") else "open"

    if mouth_override is not None:
        mouth_shape = mouth_override.get("mouth_shape", mouth_shape)
        mouth_open = _clamp(mouth_override.get("mouth_open", mouth_open)) * strength
    head_turn = max(-1.0, min(1.0, gaze[0] * 2.0 * strength))
    return asdict(FacialState(
        eye_open=1.0 - blink,
        blink=blink,
        gaze_x=gaze_x,
        gaze_y=gaze_y,
        brow_tension=brow_tension,
        brow_raise=brow_raise,
        mouth_shape=mouth_shape,
        mouth_open=mouth_open,
        head_turn=head_turn,
        emotion=expression,
    ))
