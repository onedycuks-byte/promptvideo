"""Connect authored memories, personality and relationships to emotion planning.

This module creates explainable emotion influences only from explicit mappings.
It does not infer emotional meaning from memory summaries or mutate source records.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence

from .character_emotion_evolution import (
    EMOTION_CHANNELS, EmotionBaseline, EmotionState, evolve_emotion_state,
)
from .character_memory import CharacterMemory, validate_memories
from .character_personality import PersonalityProfile
from .character_relationships import RelationshipProfile, validate_relationships

RELATIONSHIP_DIMENSIONS = ("familiarity", "trust", "affinity", "respect", "tension")


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _emotion_deltas(values: Mapping[str, float], name: str) -> dict[str, float]:
    if not isinstance(values, Mapping):
        raise ValueError(f"{name} must be a mapping")
    clean = {}
    for emotion, raw in values.items():
        if emotion not in EMOTION_CHANNELS:
            raise ValueError(f"unsupported emotion channel: {emotion}")
        value = _number(raw, f"{name}.{emotion}")
        if not -1.0 <= value <= 1.0:
            raise ValueError(f"{name}.{emotion} must be within -1..1")
        clean[emotion] = value
    return clean


@dataclass(frozen=True)
class MemoryEmotionMapping:
    memory_id: str
    actor_id: str
    emotion_deltas: Mapping[str, float]
    importance_scale: float = 1.0

    def __post_init__(self) -> None:
        _text(self.memory_id, "memory_id")
        _text(self.actor_id, "actor_id")
        scale = _number(self.importance_scale, "importance_scale")
        if not 0.0 <= scale <= 2.0:
            raise ValueError("importance_scale must be within 0..2")
        object.__setattr__(self, "importance_scale", scale)
        object.__setattr__(self, "emotion_deltas", _emotion_deltas(self.emotion_deltas, "emotion_deltas"))


@dataclass(frozen=True)
class RelationshipEmotionProfile:
    source_actor_id: str
    target_actor_id: str
    dimension_weights: Mapping[str, Mapping[str, float]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text(self.source_actor_id, "source_actor_id")
        _text(self.target_actor_id, "target_actor_id")
        if self.source_actor_id == self.target_actor_id:
            raise ValueError("relationship emotion profile requires two different actors")
        if not isinstance(self.dimension_weights, Mapping):
            raise ValueError("dimension_weights must be a mapping")
        clean = {}
        for dimension, deltas in self.dimension_weights.items():
            if dimension not in RELATIONSHIP_DIMENSIONS:
                raise ValueError(f"unsupported relationship dimension: {dimension}")
            clean[dimension] = _emotion_deltas(deltas, f"dimension_weights.{dimension}")
        object.__setattr__(self, "dimension_weights", clean)


def compile_emotional_context(
    actor_id: str,
    memories: Sequence[CharacterMemory] = (),
    memory_mappings: Sequence[MemoryEmotionMapping] = (),
    personality: PersonalityProfile | None = None,
    relationship: RelationshipProfile | None = None,
    relationship_emotion: RelationshipEmotionProfile | None = None,
    trait_sensitivity: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Compile transparent emotion deltas from explicit memory/relationship mappings."""
    actor = _text(actor_id, "actor_id")
    memory_items = validate_memories(memories)
    mappings = tuple(memory_mappings)
    if any(not isinstance(item, MemoryEmotionMapping) for item in mappings):
        raise ValueError("memory_mappings must contain MemoryEmotionMapping records")
    mapping_ids = [item.memory_id for item in mappings]
    if len(mapping_ids) != len(set(mapping_ids)):
        raise ValueError("memory mappings must have unique memory_id values")
    memory_by_id = {item.memory_id: item for item in memory_items}
    total = {channel: 0.0 for channel in EMOTION_CHANNELS}
    memory_contributions = []
    for mapping in mappings:
        memory = memory_by_id.get(mapping.memory_id)
        if memory is None:
            raise ValueError(f"memory mapping references unknown memory_id: {mapping.memory_id}")
        if memory.actor_id != actor or mapping.actor_id != actor:
            raise ValueError("memory mapping and memory must belong to actor_id")
        if memory.importance != mapping.importance_scale and mapping.importance_scale == 0:
            pass
        scale = memory.importance * mapping.importance_scale
        applied = {}
        for emotion, delta in mapping.emotion_deltas.items():
            amount = delta * scale
            total[emotion] += amount
            applied[emotion] = amount
        memory_contributions.append({
            "memory_id": memory.memory_id,
            "importance": memory.importance,
            "scale": scale,
            "deltas": applied,
        })

    personality_traits: dict[str, float] = {}
    if personality is not None:
        if not isinstance(personality, PersonalityProfile) or personality.actor_id != actor:
            raise ValueError("personality must belong to actor_id")
        personality_traits = dict(personality.traits)
    sensitivities = {} if trait_sensitivity is None else dict(trait_sensitivity)
    if not isinstance(sensitivities, dict):
        raise ValueError("trait_sensitivity must be a mapping")
    for emotion, trait in sensitivities.items():
        if emotion not in EMOTION_CHANNELS:
            raise ValueError(f"unsupported emotion channel: {emotion}")
        _text(trait, f"trait_sensitivity.{emotion}")
    # A trait scales the corresponding authored memory influence by 0.5..1.5.
    sensitivity_factors = {
        emotion: 0.5 + personality_traits.get(trait, 0.5)
        for emotion, trait in sensitivities.items()
    }
    for emotion, factor in sensitivity_factors.items():
        total[emotion] *= factor

    relationship_contributions = {}
    if relationship is not None:
        if not isinstance(relationship, RelationshipProfile) or relationship.source_actor_id != actor:
            raise ValueError("relationship must be directed from actor_id")
        if relationship_emotion is None:
            raise ValueError("relationship_emotion profile is required with relationship")
        if not isinstance(relationship_emotion, RelationshipEmotionProfile):
            raise ValueError("relationship_emotion must be a RelationshipEmotionProfile")
        if (relationship_emotion.source_actor_id, relationship_emotion.target_actor_id) != (
            relationship.source_actor_id, relationship.target_actor_id
        ):
            raise ValueError("relationship emotion profile must match directed relationship")
        dimensions = {
            "familiarity": relationship.familiarity,
            "trust": relationship.trust,
            "affinity": relationship.affinity,
            "respect": relationship.respect,
            "tension": relationship.tension,
        }
        for dimension, weights in relationship_emotion.dimension_weights.items():
            applied = {}
            for emotion, weight in weights.items():
                amount = dimensions[dimension] * weight
                total[emotion] += amount
                applied[emotion] = amount
            relationship_contributions[dimension] = applied
    elif relationship_emotion is not None:
        raise ValueError("relationship is required with relationship_emotion")

    return {
        "schema": "nassaurus.character_emotional_context.v1",
        "actor_id": actor,
        "deltas": {key: max(-1.0, min(1.0, value)) for key, value in total.items()},
        "memory_contributions": memory_contributions,
        "relationship_contributions": relationship_contributions,
        "personality_sensitivity": sensitivity_factors,
    }


def apply_emotional_context(
    state: EmotionState,
    baseline: EmotionBaseline,
    context: Mapping[str, Any],
    timestamp: float | None = None,
) -> dict[str, Any]:
    """Apply a compiled, detached emotional context after baseline decay."""
    if not isinstance(context, Mapping) or context.get("actor_id") != state.actor_id:
        raise ValueError("context must belong to state.actor_id")
    deltas = _emotion_deltas(context.get("deltas", {}), "context.deltas")
    evolved = evolve_emotion_state(state, baseline, timestamp=timestamp)["state"]
    values = {
        channel: max(0.0, min(1.0, evolved.values[channel] + deltas.get(channel, 0.0)))
        for channel in EMOTION_CHANNELS
    }
    return {
        "state": EmotionState(state.actor_id, evolved.timestamp, values),
        "context_schema": context.get("schema"),
        "memory_ids": [item["memory_id"] for item in context.get("memory_contributions", [])],
        "relationship_dimensions": list(context.get("relationship_contributions", {}).keys()),
    }


def emotional_context_manifest(context: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached JSON-friendly snapshot of compiled influence metadata."""
    if not isinstance(context, Mapping) or context.get("schema") != "nassaurus.character_emotional_context.v1":
        raise ValueError("context must be a compiled emotional context")
    return {
        "schema": context["schema"],
        "actor_id": context["actor_id"],
        "deltas": dict(context["deltas"]),
        "memory_contributions": [
            {"memory_id": item["memory_id"], "importance": item["importance"],
             "scale": item["scale"], "deltas": dict(item["deltas"])}
            for item in context["memory_contributions"]
        ],
        "relationship_contributions": {
            key: dict(value) for key, value in context["relationship_contributions"].items()
        },
        "personality_sensitivity": dict(context["personality_sensitivity"]),
    }
