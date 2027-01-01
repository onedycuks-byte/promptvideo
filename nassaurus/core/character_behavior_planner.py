"""Deterministic, renderer-neutral autonomous behavior planning.

Only authored candidate definitions and supplied snapshots are considered. The
planner ranks possible intents; it never executes actions or mutates source data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence

from .character_emotion_evolution import EMOTION_CHANNELS, EmotionState
from .character_personality import PersonalityProfile
from .character_awareness import CharacterAwarenessError


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _score(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _unit(value: Any, name: str) -> float:
    number = _score(value, name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be within 0..1")
    return number


@dataclass(frozen=True)
class BehaviorPlanCandidate:
    candidate_id: str
    action_type: str
    base_score: float = 0.0
    trait_weights: Mapping[str, float] = field(default_factory=dict)
    emotion_weights: Mapping[str, float] = field(default_factory=dict)
    required_emotions: Mapping[str, float] = field(default_factory=dict)
    required_context_tags: tuple[str, ...] = ()
    required_nearby_actor: bool = False
    required_nearby_object: bool = False
    target_actor_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    goal_weights: Mapping[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text(self.candidate_id, "candidate_id")
        _text(self.action_type, "action_type")
        object.__setattr__(self, "base_score", _score(self.base_score, "base_score"))
        for field_name in ("trait_weights", "emotion_weights", "required_emotions"):
            raw = getattr(self, field_name)
            if not isinstance(raw, Mapping):
                raise ValueError(f"{field_name} must be a mapping")
            clean = {}
            for key, value in raw.items():
                if field_name != "trait_weights" and key not in EMOTION_CHANNELS:
                    raise ValueError(f"unsupported emotion channel: {key}")
                clean[_text(key, f"{field_name} key")] = (
                    _score(value, f"{field_name}.{key}") if field_name == "trait_weights"
                    else _unit(value, f"{field_name}.{key}")
                )
            object.__setattr__(self, field_name, clean)
        tags = tuple(_text(tag, "required_context_tags") for tag in self.required_context_tags)
        if len(tags) != len(set(tags)):
            raise ValueError("required_context_tags must be unique")
        object.__setattr__(self, "required_context_tags", tags)
        if not isinstance(self.required_nearby_actor, bool) or not isinstance(self.required_nearby_object, bool):
            raise ValueError("awareness requirements must be booleans")
        if self.target_actor_id is not None:
            _text(self.target_actor_id, "target_actor_id")
        if not isinstance(self.goal_weights, Mapping):
            raise ValueError("goal_weights must be a mapping")
        clean_goal_weights = {_text(key, "goal_weights key"): _score(value, f"goal_weights.{key}")
                              for key, value in self.goal_weights.items()}
        object.__setattr__(self, "goal_weights", clean_goal_weights)
        if not isinstance(self.metadata, Mapping):
            raise ValueError("metadata must be a mapping")
        object.__setattr__(self, "metadata", dict(self.metadata))


def plan_character_behaviors(
    profiles: Sequence[PersonalityProfile],
    candidates_by_actor: Mapping[str, Sequence[BehaviorPlanCandidate]],
    emotion_states: Mapping[str, EmotionState] | None = None,
    awareness: Mapping[str, Any] | None = None,
    context_tags: Sequence[str] = (),
    *,
    limit_per_actor: int | None = None,
    goal_motivations_by_actor: Mapping[str, Mapping[str, float]] | None = None,
) -> dict[str, Any]:
    """Rank eligible authored behavior intents using personality, emotion and awareness."""
    if isinstance(profiles, (str, bytes)):
        raise ValueError("profiles must be a sequence")
    profiles = tuple(profiles)
    if any(not isinstance(item, PersonalityProfile) for item in profiles):
        raise ValueError("profiles must contain PersonalityProfile instances")
    actor_ids = [item.actor_id for item in profiles]
    if len(actor_ids) != len(set(actor_ids)):
        raise ValueError("profile actor_id values must be unique")
    if not isinstance(candidates_by_actor, Mapping):
        raise ValueError("candidates_by_actor must be a mapping")
    if emotion_states is None:
        emotion_states = {}
    if goal_motivations_by_actor is None:
        goal_motivations_by_actor = {}
    if not isinstance(goal_motivations_by_actor, Mapping):
        raise ValueError("goal_motivations_by_actor must be a mapping")
    clean_goal_motivations = {}
    for actor_key, values in goal_motivations_by_actor.items():
        actor_key = _text(actor_key, "goal motivation actor_id")
        if not isinstance(values, Mapping):
            raise ValueError("goal motivations for each actor must be a mapping")
        clean_goal_motivations[actor_key] = {
            _text(goal_id, "goal motivation ID"): _unit(value, f"goal_motivation.{goal_id}")
            for goal_id, value in values.items()
        }
    if awareness is None:
        awareness = {}
    if not isinstance(emotion_states, Mapping) or not isinstance(awareness, Mapping):
        raise ValueError("emotion_states and awareness must be mappings")
    tags = tuple(_text(tag, "context_tags") for tag in context_tags)
    active_tags = set(tags)
    if len(active_tags) != len(tags):
        raise ValueError("context_tags must be unique")
    if limit_per_actor is not None and (
        isinstance(limit_per_actor, bool) or not isinstance(limit_per_actor, int) or limit_per_actor < 0
    ):
        raise ValueError("limit_per_actor must be a non-negative integer")

    plans = {}
    for profile in profiles:
        actor_id = profile.actor_id
        raw_candidates = candidates_by_actor.get(actor_id, ())
        if isinstance(raw_candidates, (str, bytes)):
            raise ValueError(f"candidates for {actor_id} must be a sequence")
        candidates = tuple(raw_candidates)
        if any(not isinstance(item, BehaviorPlanCandidate) for item in candidates):
            raise ValueError(f"candidates for {actor_id} must be BehaviorPlanCandidate instances")
        candidate_ids = [item.candidate_id for item in candidates]
        if len(candidate_ids) != len(set(candidate_ids)):
            raise ValueError(f"candidate IDs for {actor_id} must be unique")
        emotion_state = emotion_states.get(actor_id)
        if emotion_state is not None and (
            not isinstance(emotion_state, EmotionState) or emotion_state.actor_id != actor_id
        ):
            raise ValueError(f"emotion state must belong to {actor_id}")
        emotions = {} if emotion_state is None else emotion_state.values
        snapshot = awareness.get(actor_id, {})
        if not isinstance(snapshot, Mapping):
            raise ValueError(f"awareness snapshot for {actor_id} must be a mapping")
        nearby_actors = snapshot.get("nearby_actors", [])
        nearby_objects = snapshot.get("nearby_objects", [])
        if not isinstance(nearby_actors, (list, tuple)) or not isinstance(nearby_objects, (list, tuple)):
            raise ValueError(f"awareness lists for {actor_id} must be sequences")

        ranked = []
        for index, candidate in enumerate(candidates):
            reasons = []
            missing_tags = sorted(set(candidate.required_context_tags) - active_tags)
            if missing_tags:
                reasons.append("missing_context_tags:" + ",".join(missing_tags))
            for emotion, minimum in candidate.required_emotions.items():
                if emotions.get(emotion, 0.0) < minimum:
                    reasons.append(f"emotion_below:{emotion}")
            if candidate.required_nearby_actor and not nearby_actors:
                reasons.append("no_nearby_actor")
            if candidate.required_nearby_object and not nearby_objects:
                reasons.append("no_nearby_object")
            if candidate.target_actor_id is not None and candidate.target_actor_id not in {
                item.get("actor_id") for item in nearby_actors if isinstance(item, Mapping)
            }:
                reasons.append("target_not_nearby")
            eligible = not reasons
            score = candidate.base_score
            score += sum(profile.traits.get(trait, 0.0) * weight
                         for trait, weight in candidate.trait_weights.items())
            score += sum(emotions.get(emotion, 0.0) * weight
                         for emotion, weight in candidate.emotion_weights.items())
            score += sum(clean_goal_motivations.get(actor_id, {}).get(goal_id, 0.0) * weight
                         for goal_id, weight in candidate.goal_weights.items())
            ranked.append((eligible, score, index, candidate, reasons))
        ranked.sort(key=lambda item: (not item[0], -item[1], item[2]))
        if limit_per_actor is not None:
            ranked = ranked[:limit_per_actor]
        plans[actor_id] = [{
            "candidate_id": candidate.candidate_id,
            "action_type": candidate.action_type,
            "eligible": eligible,
            "score": score,
            "rank": rank,
            "reasons": list(reasons),
            "target_actor_id": candidate.target_actor_id,
            "metadata": dict(candidate.metadata),
        } for rank, (eligible, score, _, candidate, reasons) in enumerate(ranked, start=1)]

    return {
        "schema": "nassaurus.character_behavior_plan.v1",
        "plans": plans,
        "actor_count": len(profiles),
        "candidate_count": sum(len(items) for items in plans.values()),
        "eligible_count": sum(1 for items in plans.values() for item in items if item["eligible"]),
    }


def behavior_plan_manifest(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached JSON-friendly behavior planning snapshot."""
    if not isinstance(plan, Mapping) or plan.get("schema") != "nassaurus.character_behavior_plan.v1":
        raise ValueError("plan must be a behavior planning result")
    return {
        "schema": plan["schema"],
        "plans": {
            actor_id: [{
                "candidate_id": item["candidate_id"],
                "action_type": item["action_type"],
                "eligible": item["eligible"],
                "score": item["score"],
                "rank": item["rank"],
                "reasons": list(item["reasons"]),
                "target_actor_id": item["target_actor_id"],
                "metadata": dict(item["metadata"]),
            } for item in items]
            for actor_id, items in plan["plans"].items()
        },
        "actor_count": plan["actor_count"],
        "candidate_count": plan["candidate_count"],
        "eligible_count": plan["eligible_count"],
    }
