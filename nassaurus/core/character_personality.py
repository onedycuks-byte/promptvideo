"""Deterministic, renderer-neutral authored character personality profiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence


def _text(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _tags(values: Sequence[str], field_name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{field_name} must be a sequence of strings")
    result = tuple(_text(value, field_name) for value in values)
    if len(set(result)) != len(result):
        raise ValueError(f"{field_name} must not contain duplicates")
    return result


def _weights(values: Mapping[str, float], field_name: str) -> dict[str, float]:
    if not isinstance(values, Mapping):
        raise ValueError(f"{field_name} must be a mapping")
    result: dict[str, float] = {}
    for key, value in values.items():
        name = _text(key, field_name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field_name}.{name} must be numeric")
        number = float(value)
        if not isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError(f"{field_name}.{name} must be finite and within 0..1")
        result[name] = number
    return result


@dataclass(frozen=True)
class ResponseStyle:
    tone: str = "neutral"
    verbosity: str = "balanced"
    directness: float = 0.5
    warmth: float = 0.5

    def __post_init__(self) -> None:
        _text(self.tone, "tone")
        _text(self.verbosity, "verbosity")
        for name in ("directness", "warmth"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be numeric")
            if not isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
                raise ValueError(f"{name} must be finite and within 0..1")


@dataclass(frozen=True)
class PersonalityProfile:
    actor_id: str
    traits: Mapping[str, float] = field(default_factory=dict)
    tendencies: Mapping[str, float] = field(default_factory=dict)
    response_style: ResponseStyle = field(default_factory=ResponseStyle)
    preferences: tuple[str, ...] = ()
    avoidances: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text(self.actor_id, "actor_id")
        object.__setattr__(self, "traits", _weights(self.traits, "traits"))
        object.__setattr__(self, "tendencies", _weights(self.tendencies, "tendencies"))
        object.__setattr__(self, "preferences", _tags(self.preferences, "preferences"))
        object.__setattr__(self, "avoidances", _tags(self.avoidances, "avoidances"))
        if not isinstance(self.response_style, ResponseStyle):
            raise ValueError("response_style must be a ResponseStyle")


@dataclass(frozen=True)
class BehaviorCandidate:
    candidate_id: str
    base_score: float = 0.0
    trait_weights: Mapping[str, float] = field(default_factory=dict)
    tendency: str | None = None
    context_tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text(self.candidate_id, "candidate_id")
        if isinstance(self.base_score, bool) or not isinstance(self.base_score, (int, float)):
            raise ValueError("base_score must be numeric")
        if not isfinite(float(self.base_score)):
            raise ValueError("base_score must be finite")
        object.__setattr__(self, "trait_weights", _weights(self.trait_weights, "trait_weights"))
        if self.tendency is not None:
            _text(self.tendency, "tendency")
        object.__setattr__(self, "context_tags", _tags(self.context_tags, "context_tags"))


def validate_profiles(profiles: Sequence[PersonalityProfile]) -> tuple[PersonalityProfile, ...]:
    if isinstance(profiles, (str, bytes)):
        raise ValueError("profiles must be a sequence")
    result = tuple(profiles)
    if any(not isinstance(profile, PersonalityProfile) for profile in result):
        raise ValueError("all profiles must be PersonalityProfile instances")
    ids = [profile.actor_id for profile in result]
    if len(ids) != len(set(ids)):
        raise ValueError("actor_id values must be unique")
    return result


def score_behavior_candidates(
    profile: PersonalityProfile,
    candidates: Sequence[BehaviorCandidate],
    context_tags: Sequence[str] = (),
    preference_bonus: float = 0.25,
    avoidance_penalty: float = 0.5,
) -> tuple[dict[str, Any], ...]:
    """Score candidates deterministically; authored order breaks score ties."""
    if not isinstance(profile, PersonalityProfile):
        raise ValueError("profile must be a PersonalityProfile")
    if isinstance(candidates, (str, bytes)):
        raise ValueError("candidates must be a sequence")
    items = tuple(candidates)
    if any(not isinstance(item, BehaviorCandidate) for item in items):
        raise ValueError("all candidates must be BehaviorCandidate instances")
    ids = [item.candidate_id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("candidate_id values must be unique")
    active_tags = set(_tags(context_tags, "context_tags"))
    for name, value in (("preference_bonus", preference_bonus), ("avoidance_penalty", avoidance_penalty)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)) or value < 0:
            raise ValueError(f"{name} must be a finite non-negative number")

    scored = []
    for index, item in enumerate(items):
        score = float(item.base_score)
        score += sum(profile.traits.get(name, 0.0) * weight for name, weight in item.trait_weights.items())
        if item.tendency is not None:
            score += profile.tendencies.get(item.tendency, 0.0)
        tags = set(item.context_tags)
        score += float(preference_bonus) * len(tags & set(profile.preferences) & active_tags)
        score -= float(avoidance_penalty) * len(tags & set(profile.avoidances) & active_tags)
        scored.append((score, index, item))
    scored.sort(key=lambda entry: (-entry[0], entry[1]))
    return tuple({
        "actor_id": profile.actor_id,
        "candidate_id": item.candidate_id,
        "score": score,
        "rank": rank,
        "matched_preferences": tuple(sorted(set(item.context_tags) & set(profile.preferences) & active_tags)),
        "matched_avoidances": tuple(sorted(set(item.context_tags) & set(profile.avoidances) & active_tags)),
    } for rank, (score, _, item) in enumerate(scored, start=1))


def personality_manifest(profiles: Sequence[PersonalityProfile]) -> dict[str, Any]:
    """Return a detached, JSON-friendly snapshot of authored profiles."""
    validated = validate_profiles(profiles)
    return {
        "schema": "nassaurus.character_personality.v1",
        "profiles": [
            {
                "actor_id": profile.actor_id,
                "traits": dict(profile.traits),
                "tendencies": dict(profile.tendencies),
                "response_style": {
                    "tone": profile.response_style.tone,
                    "verbosity": profile.response_style.verbosity,
                    "directness": profile.response_style.directness,
                    "warmth": profile.response_style.warmth,
                },
                "preferences": list(profile.preferences),
                "avoidances": list(profile.avoidances),
            }
            for profile in validated
        ],
    }
