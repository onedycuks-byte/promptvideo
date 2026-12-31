"""Text-timed Indonesian viseme planning (metadata only; no audio/video rendering).

This is grapheme-based approximation, not acoustic phoneme recognition. Each
letter group is assigned a mouth pose and a duration weight so dialogue text can
drive a first-pass mouth-shape sequence when word-level audio alignment is absent.
"""
from dataclasses import asdict, dataclass
import math
import re
from typing import Tuple


@dataclass(frozen=True)
class Viseme:
    symbol: str
    mouth_shape: str
    mouth_open: float
    weight: float


# Indonesian vowel groups and consonant closures mapped to practical 2D mouth poses.
VOWELS = {
    "a": ("A", "wide", 0.92),
    "e": ("E", "open", 0.62),
    "i": ("I", "smile", 0.28),
    "o": ("O", "round", 0.72),
    "u": ("U", "round", 0.42),
}
CLOSED = {"m", "b", "p"}
LABIODENTAL = {"f", "v"}
SILENT = set(" .,!?;:-—'\"()")


def _tokenize(text: str) -> Tuple[Viseme, ...]:
    result = []
    index = 0
    while index < len(text):
        char = text[index].casefold()
        if char in SILENT:
            index += 1
            continue
        if char.isspace():
            index += 1
            continue
        if char in VOWELS:
            symbol, shape, opening = VOWELS[char]
            result.append(Viseme(symbol, shape, opening, 1.25))
        elif char in CLOSED:
            result.append(Viseme("MBP", "closed", 0.0, 0.85))
        elif char in LABIODENTAL:
            result.append(Viseme("FV", "teeth", 0.18, 0.8))
        elif char == "w":
            result.append(Viseme("W", "round", 0.34, 0.9))
        elif char == "y":
            result.append(Viseme("Y", "smile", 0.24, 0.75))
        elif char in "tnsldrz":
            result.append(Viseme("DENTAL", "slightly_open", 0.22, 0.7))
        elif char in "kgxh":
            result.append(Viseme("BACK", "open", 0.38, 0.8))
        else:
            result.append(Viseme("REST", "slightly_open", 0.16, 0.65))
        index += 1
    return tuple(result)


def build_viseme_timeline(text: str, duration_seconds: float) -> Tuple[dict, ...]:
    """Spread text-derived visemes over a known dialogue duration."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not math.isfinite(duration_seconds) or duration_seconds < 0:
        raise ValueError("duration_seconds must be finite and non-negative")
    tokens = _tokenize(text)
    if not tokens or duration_seconds == 0:
        return ()
    total_weight = sum(token.weight for token in tokens)
    cursor = 0.0
    timeline = []
    for index, token in enumerate(tokens):
        start = cursor
        cursor = duration_seconds if index == len(tokens) - 1 else cursor + duration_seconds * token.weight / total_weight
        timeline.append({
            **asdict(token),
            "start": start,
            "end": cursor,
        })
    return tuple(timeline)


def viseme_at(timeline, elapsed_seconds: float) -> dict:
    """Return the active mouth pose, or a neutral rest pose outside the line."""
    if not math.isfinite(elapsed_seconds):
        raise ValueError("elapsed_seconds must be finite")
    if not timeline or elapsed_seconds < 0 or elapsed_seconds >= timeline[-1]["end"]:
        return {"symbol": "REST", "mouth_shape": "closed", "mouth_open": 0.0}
    active = next((item for item in timeline if item["start"] <= elapsed_seconds < item["end"]), timeline[-1])
    return {
        "symbol": active["symbol"],
        "mouth_shape": active["mouth_shape"],
        "mouth_open": active["mouth_open"],
    }


def viseme_for_text_time(text: str, elapsed_seconds: float, duration_seconds: float) -> dict:
    """Convenience lookup for one point in a dialogue line."""
    return viseme_at(build_viseme_timeline(text, duration_seconds), elapsed_seconds)
