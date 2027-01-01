"""Deterministic authored emotion-state evolution for character story planning."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence

EMOTION_CHANNELS = ("joy", "sadness", "anger", "fear", "surprise", "curiosity", "trust", "tension")


def _id(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _finite(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{field_name} must be a finite number")
    return float(value)


def _unit(value: Any, field_name: str) -> float:
    number = _finite(value, field_name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{field_name} must be within 0..1")
    return number


def _channels(values: Mapping[str, float], field_name: str) -> dict[str, float]:
    if not isinstance(values, Mapping):
        raise ValueError(f"{field_name} must be a mapping")
    result = {key: 0.0 for key in EMOTION_CHANNELS}
    for key, value in values.items():
        if key not in EMOTION_CHANNELS:
            raise ValueError(f"unsupported emotion channel: {key}")
        result[key] = _unit(value, f"{field_name}.{key}")
    return result


@dataclass(frozen=True)
class EmotionBaseline:
    actor_id: str
    values: Mapping[str, float] = field(default_factory=dict)
    decay_per_second: float = 0.05

    def __post_init__(self) -> None:
        _id(self.actor_id, "actor_id")
        object.__setattr__(self, "values", _channels(self.values, "values"))
        decay = _unit(self.decay_per_second, "decay_per_second")
        object.__setattr__(self, "decay_per_second", decay)


@dataclass(frozen=True)
class EmotionState:
    actor_id: str
    timestamp: float
    values: Mapping[str, float]

    def __post_init__(self) -> None:
        _id(self.actor_id, "actor_id")
        timestamp = _finite(self.timestamp, "timestamp")
        if timestamp < 0:
            raise ValueError("timestamp must be non-negative")
        object.__setattr__(self, "timestamp", timestamp)
        object.__setattr__(self, "values", _channels(self.values, "values"))


@dataclass(frozen=True)
class EmotionEventRule:
    rule_id: str
    event_name: str
    deltas: Mapping[str, float]
    target_actor_id: str | None = None

    def __post_init__(self) -> None:
        _id(self.rule_id, "rule_id")
        _id(self.event_name, "event_name")
        if self.target_actor_id is not None:
            _id(self.target_actor_id, "target_actor_id")
        if not isinstance(self.deltas, Mapping):
            raise ValueError("deltas must be a mapping")
        clean = {}
        for channel, delta in self.deltas.items():
            if channel not in EMOTION_CHANNELS:
                raise ValueError(f"unsupported emotion channel: {channel}")
            number = _finite(delta, f"deltas.{channel}")
            if not -1.0 <= number <= 1.0:
                raise ValueError(f"deltas.{channel} must be within -1..1")
            clean[channel] = number
        object.__setattr__(self, "deltas", clean)


def validate_emotion_rules(rules: Sequence[EmotionEventRule]) -> tuple[EmotionEventRule, ...]:
    if isinstance(rules, (str, bytes)):
        raise ValueError("rules must be a sequence")
    result = tuple(rules)
    if any(not isinstance(rule, EmotionEventRule) for rule in result):
        raise ValueError("all rules must be EmotionEventRule instances")
    ids = [rule.rule_id for rule in result]
    if len(ids) != len(set(ids)):
        raise ValueError("rule_id values must be unique")
    return result


def evolve_emotion_state(
    state: EmotionState,
    baseline: EmotionBaseline,
    rules: Sequence[EmotionEventRule] = (),
    event: Mapping[str, Any] | None = None,
    timestamp: float | None = None,
) -> dict[str, Any]:
    """Decay toward authored baseline, then apply matching authored event deltas."""
    if not isinstance(state, EmotionState) or not isinstance(baseline, EmotionBaseline):
        raise ValueError("state and baseline must be their declared types")
    if state.actor_id != baseline.actor_id:
        raise ValueError("state and baseline actor_id must match")
    target_time = state.timestamp if timestamp is None else _finite(timestamp, "timestamp")
    if target_time < state.timestamp:
        raise ValueError("timestamp cannot move backwards")
    elapsed = target_time - state.timestamp
    factor = max(0.0, 1.0 - baseline.decay_per_second * elapsed)
    values = {
        channel: baseline.values[channel] + (state.values[channel] - baseline.values[channel]) * factor
        for channel in EMOTION_CHANNELS
    }
    matched = []
    if event is not None:
        if not isinstance(event, Mapping):
            raise ValueError("event must be a mapping")
        event_name = _id(event.get("name"), "event.name")
        rules_checked = validate_emotion_rules(rules)
        for rule in rules_checked:
            if rule.event_name != event_name:
                continue
            if rule.target_actor_id is not None and rule.target_actor_id != state.actor_id:
                continue
            matched.append(rule.rule_id)
            for channel, delta in rule.deltas.items():
                values[channel] = max(0.0, min(1.0, values[channel] + delta))
    elif rules:
        validate_emotion_rules(rules)
    return {
        "state": EmotionState(state.actor_id, target_time, values),
        "elapsed_seconds": elapsed,
        "decay_factor": factor,
        "applied_rule_ids": matched,
    }


def emotion_state_manifest(state: EmotionState, baseline: EmotionBaseline) -> dict[str, Any]:
    if not isinstance(state, EmotionState) or not isinstance(baseline, EmotionBaseline):
        raise ValueError("state and baseline must be their declared types")
    if state.actor_id != baseline.actor_id:
        raise ValueError("state and baseline actor_id must match")
    return {
        "schema": "nassaurus.character_emotion_state.v1",
        "actor_id": state.actor_id,
        "timestamp": state.timestamp,
        "values": dict(state.values),
        "baseline": dict(baseline.values),
        "decay_per_second": baseline.decay_per_second,
    }
