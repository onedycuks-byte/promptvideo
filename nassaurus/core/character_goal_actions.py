"""Deterministic goal-driven action intent planning.

Authored action options are matched to evaluated character goals and scene
context. The planner emits declarative intents only; it never executes them.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _unit(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be within 0..1")
    return result


@dataclass(frozen=True)
class GoalActionOption:
    action_id: str
    actor_id: str
    goal_id: str
    action_type: str
    action_weight: float = 1.0
    required_context_tags: tuple[str, ...] = ()
    prerequisite_action_ids: tuple[str, ...] = ()
    target_actor_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("action_id", "actor_id", "goal_id", "action_type"):
            _text(getattr(self, name), name)
        object.__setattr__(self, "action_weight", _unit(self.action_weight, "action_weight"))
        tags = tuple(_text(item, "required_context_tags") for item in self.required_context_tags)
        if len(tags) != len(set(tags)):
            raise ValueError("required_context_tags must be unique")
        object.__setattr__(self, "required_context_tags", tags)
        prerequisites = tuple(_text(item, "prerequisite_action_ids")
                              for item in self.prerequisite_action_ids)
        if len(prerequisites) != len(set(prerequisites)):
            raise ValueError("prerequisite_action_ids must be unique")
        if self.action_id in prerequisites:
            raise ValueError("an action cannot depend on itself")
        object.__setattr__(self, "prerequisite_action_ids", prerequisites)
        if self.target_actor_id is not None:
            _text(self.target_actor_id, "target_actor_id")
        if not isinstance(self.metadata, Mapping):
            raise ValueError("metadata must be a mapping")
        object.__setattr__(self, "metadata", deepcopy(dict(self.metadata)))


def plan_goal_driven_actions(
    goal_evaluation: Mapping[str, Any],
    action_options: Sequence[GoalActionOption],
    *,
    context_tags: Sequence[str] = (),
    completed_action_ids: Sequence[str] = (),
    limit_per_actor: int | None = None,
) -> dict[str, Any]:
    """Rank authored next-action intents for each actor's motivated goals."""
    if not isinstance(goal_evaluation, Mapping) or goal_evaluation.get("schema") != "nassaurus.character_goal_motivation.v1":
        raise ValueError("goal_evaluation must be a character goal motivation result")
    if isinstance(action_options, (str, bytes)):
        raise ValueError("action_options must be a sequence")
    options = tuple(action_options)
    if any(not isinstance(item, GoalActionOption) for item in options):
        raise ValueError("action_options must contain GoalActionOption instances")
    ids = [item.action_id for item in options]
    if len(ids) != len(set(ids)):
        raise ValueError("action IDs must be unique")
    tags = tuple(_text(item, "context_tags") for item in context_tags)
    if len(tags) != len(set(tags)):
        raise ValueError("context_tags must be unique")
    completed = tuple(_text(item, "completed_action_ids") for item in completed_action_ids)
    if len(completed) != len(set(completed)):
        raise ValueError("completed_action_ids must be unique")
    if limit_per_actor is not None and (
        isinstance(limit_per_actor, bool) or not isinstance(limit_per_actor, int)
        or limit_per_actor < 0
    ):
        raise ValueError("limit_per_actor must be a non-negative integer")

    goals_by_actor = goal_evaluation.get("goals_by_actor")
    if not isinstance(goals_by_actor, Mapping):
        raise ValueError("goal evaluation is missing goals_by_actor")
    goal_lookup = {}
    for actor_id, goals in goals_by_actor.items():
        _text(actor_id, "actor_id")
        if not isinstance(goals, (list, tuple)):
            raise ValueError("each actor's goals must be a sequence")
        for goal in goals:
            if not isinstance(goal, Mapping) or not isinstance(goal.get("goal_id"), str):
                raise ValueError("invalid evaluated goal entry")
            goal_lookup[(actor_id, goal["goal_id"])] = goal

    known_actions = set(ids)
    for option in options:
        unknown = set(option.prerequisite_action_ids) - known_actions
        if unknown:
            raise ValueError(f"{option.action_id}: unknown prerequisites {sorted(unknown)}")

    plans: dict[str, list[dict[str, Any]]] = {}
    for actor_id in goals_by_actor:
        ranked = []
        for index, option in enumerate(item for item in options if item.actor_id == actor_id):
            goal = goal_lookup.get((actor_id, option.goal_id))
            reasons = []
            if goal is None:
                reasons.append("goal_not_found")
                motivation = 0.0
                goal_status = "missing"
            else:
                motivation = _unit(goal.get("motivation", 0.0), "goal motivation")
                goal_status = goal.get("status", "unknown")
                if goal_status != "active":
                    reasons.append("goal_not_active")
                if motivation <= 0:
                    reasons.append("goal_not_motivated")
            missing_tags = sorted(set(option.required_context_tags) - set(tags))
            if missing_tags:
                reasons.append("missing_context_tags:" + ",".join(missing_tags))
            missing_prerequisites = sorted(set(option.prerequisite_action_ids) - set(completed))
            if missing_prerequisites:
                reasons.append("prerequisites_incomplete:" + ",".join(missing_prerequisites))
            eligible = not reasons
            score = motivation * option.action_weight
            ranked.append((eligible, score, index, option, reasons, goal_status, motivation))
        ranked.sort(key=lambda item: (not item[0], -item[1], item[2]))
        if limit_per_actor is not None:
            ranked = ranked[:limit_per_actor]
        plans[actor_id] = [{
            "action_id": option.action_id,
            "goal_id": option.goal_id,
            "action_type": option.action_type,
            "eligible": eligible,
            "score": score,
            "rank": rank,
            "reasons": list(reasons),
            "goal_status": goal_status,
            "goal_motivation": motivation,
            "target_actor_id": option.target_actor_id,
            "metadata": deepcopy(dict(option.metadata)),
            "prerequisite_action_ids": list(option.prerequisite_action_ids),
        } for rank, (eligible, score, _, option, reasons, goal_status, motivation)
            in enumerate(ranked, start=1)]

    return {
        "schema": "nassaurus.goal_driven_action_plan.v1",
        "plans": plans,
        "actor_count": len(plans),
        "action_count": sum(len(items) for items in plans.values()),
        "eligible_count": sum(1 for items in plans.values() for item in items if item["eligible"]),
    }


def goal_action_plan_manifest(result: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached JSON-friendly action-intent manifest."""
    if not isinstance(result, Mapping) or result.get("schema") != "nassaurus.goal_driven_action_plan.v1":
        raise ValueError("result must be a goal-driven action plan")
    return {
        "schema": result["schema"],
        "plans": {
            actor_id: [dict(item, reasons=list(item["reasons"]), metadata=deepcopy(item["metadata"]))
                       for item in items]
            for actor_id, items in result["plans"].items()
        },
        "actor_count": result["actor_count"],
        "action_count": result["action_count"],
        "eligible_count": result["eligible_count"],
    }
