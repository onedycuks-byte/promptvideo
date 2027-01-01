"""Deterministic, renderer-neutral character animation state machine."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class StateSpec:
    name: str
    clip_id: str
    priority: int = 0
    loop: bool = True
    duration_seconds: float | None = None
    interruptible: bool = True
    allowed_next: tuple[str, ...] = ()


@dataclass
class ActiveState:
    spec: StateSpec
    elapsed: float = 0.0
    weight: float = 1.0


@dataclass(frozen=True)
class Transition:
    source: str | None
    target: str
    duration: float
    elapsed: float = 0.0

    @property
    def progress(self) -> float:
        if self.duration <= 0:
            return 1.0
        return min(1.0, max(0.0, self.elapsed / self.duration))


class AnimationStateMachine:
    """Tracks state/clip timing and crossfade weights without rendering poses."""

    def __init__(self, states: list[StateSpec], initial: str):
        self.states = {s.name: s for s in states}
        if len(self.states) != len(states):
            raise ValueError("state names must be unique")
        if initial not in self.states:
            raise ValueError(f"unknown initial state: {initial}")
        if any(not s.name or not s.clip_id for s in states):
            raise ValueError("state name and clip_id must be non-empty")
        if any(s.duration_seconds is not None and s.duration_seconds <= 0 for s in states):
            raise ValueError("duration_seconds must be positive when supplied")
        if any(not s.loop and s.duration_seconds is None for s in states):
            raise ValueError("non-looping states require duration_seconds")
        unknown = {n for s in states for n in s.allowed_next if n not in self.states}
        if unknown:
            raise ValueError(f"allowed_next references unknown states: {sorted(unknown)}")
        self.current = ActiveState(self.states[initial])
        self.previous: ActiveState | None = None
        self.transition: Transition | None = None

    def request(self, name: str, fade_seconds: float = 0.2, force: bool = False) -> bool:
        if name not in self.states:
            raise ValueError(f"unknown state: {name}")
        if fade_seconds < 0:
            raise ValueError("fade_seconds cannot be negative")
        if name == self.current.spec.name:
            return True
        target = self.states[name]
        current_spec = self.current.spec
        if not force:
            if current_spec.allowed_next and name not in current_spec.allowed_next:
                return False
            if not current_spec.interruptible:
                return False
            if target.priority < current_spec.priority:
                return False
        self.previous = self.current
        self.current = ActiveState(target, elapsed=0.0, weight=0.0 if fade_seconds else 1.0)
        self.transition = Transition(
            source=self.previous.spec.name,
            target=name,
            duration=fade_seconds,
        ) if fade_seconds else None
        if fade_seconds == 0:
            self.previous = None
        return True

    def update(self, delta_seconds: float) -> dict[str, Any]:
        if delta_seconds < 0:
            raise ValueError("delta_seconds cannot be negative")
        self.current.elapsed += delta_seconds
        if self.transition and self.previous:
            elapsed = self.transition.elapsed + delta_seconds
            progress = min(1.0, elapsed / self.transition.duration) if self.transition.duration else 1.0
            self.current.weight = progress
            self.previous.weight = 1.0 - progress
            self.transition = Transition(
                self.transition.source, self.transition.target,
                self.transition.duration, elapsed
            )
            if progress >= 1.0:
                self.previous = None
                self.transition = None
        clip_finished = False
        if (not self.current.spec.loop
                and self.current.spec.duration_seconds is not None
                and self.current.elapsed >= self.current.spec.duration_seconds):
            clip_finished = True
        return self.snapshot(clip_finished=clip_finished)

    def snapshot(self, clip_finished: bool = False) -> dict[str, Any]:
        layers = []
        if self.previous:
            layers.append({
                "state": self.previous.spec.name,
                "clip_id": self.previous.spec.clip_id,
                "time_seconds": self.previous.elapsed,
                "weight": self.previous.weight,
                "role": "outgoing",
            })
        layers.append({
            "state": self.current.spec.name,
            "clip_id": self.current.spec.clip_id,
            "time_seconds": self.current.elapsed,
            "weight": self.current.weight,
            "role": "incoming" if self.previous else "current",
        })
        return {
            "current_state": self.current.spec.name,
            "clip_finished": clip_finished,
            "transition_progress": self.transition.progress if self.transition else 1.0,
            "layers": layers,
        }
