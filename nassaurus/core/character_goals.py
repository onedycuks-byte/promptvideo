"""Authored character goals and deterministic motivation evaluation.

This module evaluates declared goals and signals without learning, mutating goals,
executing behavior, or invoking a renderer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Sequence


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _unit(value: Any, name: str) -> float:
    result = _number(value, name)
    if not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be within 0..1")
    return result


@dataclass(frozen=True)
class CharacterGoal:
    goal_id: str
    actor_id: str
    title: str
    goal_type: str = "short_term"
    priority: float = 0.5
    progress: float = 0.0
    status: str = "active"
    tags: tuple[str, ...] = ()
    target_actor_id: str | None = None
    description: str = ""

    def __post_init__(self) -> None:
        for name in ("goal_id", "actor_id", "title"):
            _text(getattr(self, name), name)
        if self.goal_type not in {"short_term", "long_term"}:
            raise ValueError("goal_type must be short_term or long_term")
        if self.status not in {"active", "paused", "completed", "blocked"}:
            raise ValueError("unsupported goal status")
        object.__setattr__(self, "priority", _unit(self.priority, "priority"))
        object.__setattr__(self, "progress", _unit(self.progress, "progress"))
        tags = tuple(_text(tag, "tags") for tag in self.tags)
        if len(tags) != len(set(tags)):
            raise ValueError("goal tags must be unique")
        object.__setattr__(self, "tags", tags)
        if self.target_actor_id is not None:
            _text(self.target_actor_id, "target_actor_id")
        if not isinstance(self.description, str):
            raise ValueError("description must be a string")


@dataclass(frozen=True)
class GoalSignal:
    signal_id: str
    goal_id: str
    actor_id: str
    signal_type: str
    strength: float = 0.0
    timestamp: float = 0.0
    tags: tuple[str, ...] = ()
    description: str = ""

    def __post_init__(self) -> None:
        for name in ("signal_id", "goal_id", "actor_id"):
            _text(getattr(self, name), name)
        if self.signal_type not in {"obstacle", "opportunity"}:
            raise ValueError("signal_type must be obstacle or opportunity")
        object.__setattr__(self, "strength", _unit(self.strength, "strength"))
        timestamp = _number(self.timestamp, "timestamp")
        if timestamp < 0:
            raise ValueError("timestamp must be non-negative")
        object.__setattr__(self, "timestamp", timestamp)
        tags = tuple(_text(tag, "tags") for tag in self.tags)
        if len(tags) != len(set(tags)):
            raise ValueError("signal tags must be unique")
        object.__setattr__(self, "tags", tags)
        if not isinstance(self.description, str):
            raise ValueError("description must be a string")


def evaluate_character_goals(
    goals: Sequence[CharacterGoal],
    signals: Sequence[GoalSignal] = (),
    *,
    at_time: float | None = None,
    limit_per_actor: int | None = None,
) -> dict[str, Any]:
    """Evaluate authored motivation and rank goals independently per actor."""
    if isinstance(goals, (str, bytes)) or isinstance(signals, (str, bytes)):
        raise ValueError("goals and signals must be sequences")
    goals, signals = tuple(goals), tuple(signals)
    if any(not isinstance(item, CharacterGoal) for item in goals):
        raise ValueError("goals must contain CharacterGoal instances")
    if any(not isinstance(item, GoalSignal) for item in signals):
        raise ValueError("signals must contain GoalSignal instances")
    goal_ids = [item.goal_id for item in goals]
    if len(goal_ids) != len(set(goal_ids)):
        raise ValueError("goal IDs must be unique")
    signal_ids = [item.signal_id for item in signals]
    if len(signal_ids) != len(set(signal_ids)):
        raise ValueError("signal IDs must be unique")
    if at_time is not None:
        at_time = _number(at_time, "at_time")
        if at_time < 0:
            raise ValueError("at_time must be non-negative")
    if limit_per_actor is not None and (
        isinstance(limit_per_actor, bool) or not isinstance(limit_per_actor, int)
        or limit_per_actor < 0
    ):
        raise ValueError("limit_per_actor must be a non-negative integer")

    by_id = {goal.goal_id: goal for goal in goals}
    for signal in signals:
        goal = by_id.get(signal.goal_id)
        if goal is None or goal.actor_id != signal.actor_id:
            raise ValueError(f"signal {signal.signal_id} must reference a goal owned by its actor")

    output: dict[str, list[dict[str, Any]]] = {}
    for actor_id in dict.fromkeys(goal.actor_id for goal in goals):
        ranked = []
        for index, goal in enumerate(item for item in goals if item.actor_id == actor_id):
            relevant = [signal for signal in signals
                        if signal.goal_id == goal.goal_id
                        and (at_time is None or signal.timestamp <= at_time)]
            opportunities = sum(s.strength for s in relevant if s.signal_type == "opportunity")
            obstacles = sum(s.strength for s in relevant if s.signal_type == "obstacle")
            active = goal.status == "active"
            raw = goal.priority * (1.0 - goal.progress) + opportunities - obstacles
            motivation = min(1.0, max(0.0, raw)) if active else 0.0
            ranked.append((active, motivation, goal.priority, index, goal, opportunities, obstacles))
        ranked.sort(key=lambda item: (not item[0], -item[1], -item[2], item[3]))
        if limit_per_actor is not None:
            ranked = ranked[:limit_per_actor]
        output[actor_id] = [{
            "goal_id": goal.goal_id,
            "title": goal.title,
            "goal_type": goal.goal_type,
            "status": goal.status,
            "priority": goal.priority,
            "progress": goal.progress,
            "motivation": motivation,
            "opportunity_bonus": opportunities,
            "obstacle_penalty": obstacles,
            "tags": list(goal.tags),
            "target_actor_id": goal.target_actor_id,
        } for _, motivation, _, _, goal, opportunities, obstacles in ranked]

    return {
        "schema": "nassaurus.character_goal_motivation.v1",
        "goals_by_actor": output,
        "actor_count": len(output),
        "goal_count": len(goals),
        "signal_count": len(signals),
    }


def goal_motivation_manifest(result: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached JSON-friendly goal evaluation snapshot."""
    if not isinstance(result, Mapping) or result.get("schema") != "nassaurus.character_goal_motivation.v1":
        raise ValueError("result must be a character goal evaluation")
    return {
        "schema": result["schema"],
        "goals_by_actor": {
            actor_id: [dict(item, tags=list(item["tags"])) for item in items]
            for actor_id, items in result["goals_by_actor"].items()
        },
        "actor_count": result["actor_count"],
        "goal_count": result["goal_count"],
        "signal_count": result["signal_count"],
    }
