"""Deterministic coordination of authored character action intents.

Tracks declarative action lifecycle and prerequisite readiness. This module
records state transitions only; it does not execute actions or animate actors.
"""
from __future__ import annotations

from copy import deepcopy
from math import isfinite
from typing import Any, Mapping


_TERMINAL = {"succeeded", "cancelled"}
_ALLOWED = {
    "queued": {"running", "cancelled"},
    "blocked": {"queued", "cancelled"},
    "running": {"succeeded", "failed", "cancelled"},
    "failed": {"queued", "cancelled"},
    "succeeded": set(),
    "cancelled": set(),
}


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _time(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if result < 0:
        raise ValueError(f"{name} must be non-negative")
    return result


def create_action_execution_state(
    action_plan: Mapping[str, Any], *, at_time: float = 0.0
) -> dict[str, Any]:
    """Create an isolated lifecycle ledger from a goal-driven action plan."""
    if not isinstance(action_plan, Mapping) or action_plan.get("schema") != "nassaurus.goal_driven_action_plan.v1":
        raise ValueError("action_plan must be a goal-driven action plan")
    at_time = _time(at_time, "at_time")
    plans = action_plan.get("plans")
    if not isinstance(plans, Mapping):
        raise ValueError("action plan is missing plans")
    actions: dict[str, dict[str, Any]] = {}
    for actor_id, items in plans.items():
        _text(actor_id, "actor_id")
        if not isinstance(items, (list, tuple)):
            raise ValueError("each actor plan must be a sequence")
        for item in items:
            if not isinstance(item, Mapping):
                raise ValueError("action plan entries must be mappings")
            action_id = _text(item.get("action_id"), "action_id")
            if action_id in actions:
                raise ValueError("action IDs must be globally unique in the execution ledger")
            reasons = list(item.get("reasons", []))
            prerequisites = list(item.get("prerequisite_action_ids", []))
            if any(not isinstance(reason, str) for reason in reasons):
                raise ValueError("action reasons must be strings")
            if any(not isinstance(dep, str) or not dep.strip() for dep in prerequisites):
                raise ValueError("prerequisite action IDs must be non-empty strings")
            prerequisite_only = all(reason.startswith("prerequisites_incomplete:")
                                    for reason in reasons)
            statically_eligible = bool(item.get("eligible")) or prerequisite_only
            actions[action_id] = {
                "action_id": action_id,
                "actor_id": actor_id,
                "goal_id": item.get("goal_id"),
                "action_type": item.get("action_type"),
                "target_actor_id": item.get("target_actor_id"),
                "metadata": deepcopy(item.get("metadata", {})),
                "status": "queued" if bool(item.get("eligible")) else "blocked",
                "eligible": bool(item.get("eligible")),
                "statically_eligible": statically_eligible,
                "prerequisite_action_ids": prerequisites,
                "reasons": reasons,
                "started_at": None,
                "finished_at": None,
                "updated_at": at_time,
                "failure_reason": None,
            }
    for action in actions.values():
        missing = set(action["prerequisite_action_ids"]) - set(actions)
        if missing:
            raise ValueError(f"{action['action_id']}: unknown prerequisites {sorted(missing)}")
    return {
        "schema": "nassaurus.character_action_execution_state.v1",
        "actions": actions,
        "event_count": 0,
        "created_at": at_time,
        "updated_at": at_time,
    }


def transition_action_state(
    state: Mapping[str, Any],
    action_id: str,
    new_status: str,
    *,
    at_time: float,
    reason: str = "",
) -> dict[str, Any]:
    """Apply one validated lifecycle transition and return a detached state."""
    if not isinstance(state, Mapping) or state.get("schema") != "nassaurus.character_action_execution_state.v1":
        raise ValueError("state must be a character action execution state")
    action_id = _text(action_id, "action_id")
    if new_status not in _ALLOWED:
        raise ValueError("unsupported action status")
    at_time = _time(at_time, "at_time")
    if not isinstance(reason, str):
        raise ValueError("reason must be a string")
    result = deepcopy(dict(state))
    actions = result.get("actions")
    if not isinstance(actions, dict) or action_id not in actions:
        raise ValueError(f"unknown action ID: {action_id}")
    action = actions[action_id]
    current = action["status"]
    if new_status not in _ALLOWED[current]:
        raise ValueError(f"invalid action transition: {current} -> {new_status}")
    if at_time < action["updated_at"] or at_time < result["updated_at"]:
        raise ValueError("action timestamps must be monotonic")
    if new_status == "running":
        incomplete = [dep for dep in action["prerequisite_action_ids"]
                      if actions[dep]["status"] != "succeeded"]
        if incomplete:
            raise ValueError(f"prerequisites are not complete: {sorted(incomplete)}")
    if new_status == "queued" and not action["statically_eligible"]:
        raise ValueError("action is not statically eligible for retry")
    action["status"] = new_status
    action["updated_at"] = at_time
    if new_status == "running":
        action["started_at"] = at_time
        action["failure_reason"] = None
    if new_status in {"succeeded", "failed", "cancelled"}:
        action["finished_at"] = at_time
    if new_status == "failed":
        action["failure_reason"] = reason.strip() or "unspecified_failure"
    elif new_status == "cancelled":
        action["failure_reason"] = reason.strip() or "cancelled"
    result["event_count"] += 1
    result["updated_at"] = at_time
    _refresh_prerequisite_readiness(result, at_time)
    return result


def _refresh_prerequisite_readiness(state: dict[str, Any], at_time: float) -> None:
    actions = state["actions"]
    for action in actions.values():
        if action["status"] != "blocked" or not action["statically_eligible"]:
            continue
        if all(actions[dep]["status"] == "succeeded"
               for dep in action["prerequisite_action_ids"]):
            action["status"] = "queued"
            action["eligible"] = True
            action["reasons"] = []
            action["updated_at"] = at_time


def action_execution_manifest(state: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached, JSON-friendly execution state and summary."""
    if not isinstance(state, Mapping) or state.get("schema") != "nassaurus.character_action_execution_state.v1":
        raise ValueError("state must be a character action execution state")
    actions = deepcopy(state["actions"])
    counts = {status: sum(1 for item in actions.values() if item["status"] == status)
              for status in ("queued", "blocked", "running", "succeeded", "failed", "cancelled")}
    return {
        "schema": state["schema"],
        "actions": actions,
        "summary": counts,
        "event_count": state["event_count"],
        "created_at": state["created_at"],
        "updated_at": state["updated_at"],
    }
