"""Deterministic, renderer-neutral authored relationship and social scoring."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence


def _name(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _unit(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be numeric")
    number = float(value)
    if not isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"{field_name} must be finite and within 0..1")
    return number


def _tags(values: Sequence[str], field_name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{field_name} must be a sequence of strings")
    result = tuple(_name(value, field_name) for value in values)
    if len(set(result)) != len(result):
        raise ValueError(f"{field_name} must not contain duplicates")
    return result


@dataclass(frozen=True)
class RelationshipProfile:
    source_actor_id: str
    target_actor_id: str
    familiarity: float = 0.0
    trust: float = 0.0
    affinity: float = 0.0
    respect: float = 0.0
    tension: float = 0.0
    relationship_label: str = "unspecified"
    history_tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _name(self.source_actor_id, "source_actor_id")
        _name(self.target_actor_id, "target_actor_id")
        if self.source_actor_id == self.target_actor_id:
            raise ValueError("a relationship must connect two different actors")
        for field_name in ("familiarity", "trust", "affinity", "respect", "tension"):
            _unit(getattr(self, field_name), field_name)
        _name(self.relationship_label, "relationship_label")
        object.__setattr__(self, "history_tags", _tags(self.history_tags, "history_tags"))


@dataclass(frozen=True)
class SocialBehaviorCandidate:
    candidate_id: str
    base_score: float = 0.0
    relationship_weights: Mapping[str, float] = field(default_factory=dict)
    required_history_tags: tuple[str, ...] = ()
    context_tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _name(self.candidate_id, "candidate_id")
        if isinstance(self.base_score, bool) or not isinstance(self.base_score, (int, float)):
            raise ValueError("base_score must be numeric")
        if not isfinite(float(self.base_score)):
            raise ValueError("base_score must be finite")
        if not isinstance(self.relationship_weights, Mapping):
            raise ValueError("relationship_weights must be a mapping")
        clean = {}
        allowed = {"familiarity", "trust", "affinity", "respect", "tension"}
        for key, value in self.relationship_weights.items():
            name = _name(key, "relationship_weights key")
            if name not in allowed:
                raise ValueError(f"unsupported relationship dimension: {name}")
            clean[name] = _unit(value, f"relationship_weights.{name}")
        object.__setattr__(self, "relationship_weights", clean)
        object.__setattr__(self, "required_history_tags", _tags(self.required_history_tags, "required_history_tags"))
        object.__setattr__(self, "context_tags", _tags(self.context_tags, "context_tags"))


def validate_relationships(
    relationships: Sequence[RelationshipProfile],
) -> tuple[RelationshipProfile, ...]:
    if isinstance(relationships, (str, bytes)):
        raise ValueError("relationships must be a sequence")
    result = tuple(relationships)
    if any(not isinstance(item, RelationshipProfile) for item in result):
        raise ValueError("all relationships must be RelationshipProfile instances")
    pairs = [(item.source_actor_id, item.target_actor_id) for item in result]
    if len(pairs) != len(set(pairs)):
        raise ValueError("directed actor pairs must be unique")
    return result


def find_relationship(
    relationships: Sequence[RelationshipProfile], source_actor_id: str, target_actor_id: str,
) -> RelationshipProfile | None:
    source, target = _name(source_actor_id, "source_actor_id"), _name(target_actor_id, "target_actor_id")
    return next((item for item in validate_relationships(relationships)
                 if item.source_actor_id == source and item.target_actor_id == target), None)


def score_social_candidates(
    relationship: RelationshipProfile,
    candidates: Sequence[SocialBehaviorCandidate],
    context_tags: Sequence[str] = (),
) -> tuple[dict[str, Any], ...]:
    """Rank authored social responses; original candidate order breaks ties."""
    if not isinstance(relationship, RelationshipProfile):
        raise ValueError("relationship must be a RelationshipProfile")
    if isinstance(candidates, (str, bytes)):
        raise ValueError("candidates must be a sequence")
    items = tuple(candidates)
    if any(not isinstance(item, SocialBehaviorCandidate) for item in items):
        raise ValueError("all candidates must be SocialBehaviorCandidate instances")
    ids = [item.candidate_id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("candidate_id values must be unique")
    active = set(_tags(context_tags, "context_tags"))
    dimensions = {
        "familiarity": relationship.familiarity, "trust": relationship.trust,
        "affinity": relationship.affinity, "respect": relationship.respect,
        "tension": relationship.tension,
    }
    ranked = []
    for index, candidate in enumerate(items):
        required = set(candidate.required_history_tags)
        context = set(candidate.context_tags)
        eligible = required.issubset(relationship.history_tags) and context.issubset(active)
        score = float(candidate.base_score) + sum(
            dimensions[key] * weight for key, weight in candidate.relationship_weights.items()
        )
        ranked.append((eligible, score, index, candidate))
    ranked.sort(key=lambda item: (not item[0], -item[1], item[2]))
    return tuple({
        "source_actor_id": relationship.source_actor_id,
        "target_actor_id": relationship.target_actor_id,
        "candidate_id": candidate.candidate_id,
        "eligible": eligible,
        "score": score,
        "rank": rank,
    } for rank, (eligible, score, _, candidate) in enumerate(ranked, start=1))


def relationship_manifest(relationships: Sequence[RelationshipProfile]) -> dict[str, Any]:
    """Return a detached snapshot; reverse relationships remain independently authored."""
    return {
        "schema": "nassaurus.character_relationships.v1",
        "relationships": [{
            "source_actor_id": item.source_actor_id,
            "target_actor_id": item.target_actor_id,
            "familiarity": item.familiarity,
            "trust": item.trust,
            "affinity": item.affinity,
            "respect": item.respect,
            "tension": item.tension,
            "relationship_label": item.relationship_label,
            "history_tags": list(item.history_tags),
        } for item in validate_relationships(relationships)],
    }
