"""Utilities for converting Edge TTS word-boundary events into seconds.

Edge TTS reports offsets and durations in 100-nanosecond ticks. This module
normalizes those events into a stable, serializable word timeline.
"""
from dataclasses import asdict, dataclass
import math
from typing import Iterable


TICKS_PER_SECOND = 10_000_000


@dataclass(frozen=True)
class WordTiming:
    text: str
    start: float
    end: float
    speaker: str = ""


def ticks_to_seconds(value):
    """Convert Edge TTS 100-nanosecond ticks to seconds."""
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("tick value must be finite and non-negative")
    return float(value) / TICKS_PER_SECOND


def normalize_word_boundaries(
    events: Iterable[dict],
    segment_duration: float,
    timeline_start: float = 0.0,
    speaker: str = "",
):
    """Normalize Edge TTS WordBoundary events to absolute timeline seconds.

    Events may be raw Edge TTS stream dictionaries or already-extracted
    dictionaries. Invalid/non-word events are ignored; malformed word timing
    values raise ValueError rather than silently creating misleading timings.
    """
    if not math.isfinite(segment_duration) or segment_duration < 0:
        raise ValueError("segment_duration must be finite and non-negative")
    if not math.isfinite(timeline_start) or timeline_start < 0:
        raise ValueError("timeline_start must be finite and non-negative")

    words = []
    for event in events:
        if not isinstance(event, dict) or event.get("type") not in (None, "WordBoundary"):
            continue
        text = str(event.get("text", "")).strip()
        if not text:
            continue
        if "offset" not in event or "duration" not in event:
            raise ValueError("word boundary requires offset and duration")
        start = ticks_to_seconds(event["offset"])
        duration = ticks_to_seconds(event["duration"])
        if duration <= 0:
            continue
        start = min(start, segment_duration)
        end = min(start + duration, segment_duration)
        if end <= start:
            continue
        words.append(WordTiming(
            text=text,
            start=timeline_start + start,
            end=timeline_start + end,
            speaker=speaker,
        ))

    words.sort(key=lambda item: (item.start, item.end))
    # Edge streams may contain duplicate boundaries. Keep the first occurrence
    # at an identical start/text pair and preserve genuine overlaps.
    unique = []
    seen = set()
    for word in words:
        key = (round(word.start, 6), word.text.casefold())
        if key in seen:
            continue
        seen.add(key)
        unique.append(word)
    return tuple(asdict(word) for word in unique)


def word_at(word_timeline, time_seconds: float):
    """Return the word active at an absolute timestamp, or None."""
    if not math.isfinite(time_seconds):
        raise ValueError("time_seconds must be finite")
    for word in word_timeline:
        if word["start"] <= time_seconds < word["end"]:
            return dict(word)
    return None
