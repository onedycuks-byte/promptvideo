"""Rule-based, renderer-neutral character decision planning."""
from copy import deepcopy
from math import isfinite
from typing import Any, Sequence

class CharacterDecisionError(ValueError):
    pass

OPS = {"eq", "ne", "lt", "lte", "gt", "gte", "in", "exists"}

def _lookup(root: Any, path: str):
    value = root
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return False, None
        value = value[part]
    return True, value

def _match(actual, exists, op, expected):
    if op == "exists":
        return exists is bool(expected)
    if not exists:
        return False
    if op == "eq": return actual == expected
    if op == "ne": return actual != expected
    if op == "in": return isinstance(expected, (list, tuple, set)) and actual in expected
    if isinstance(actual, bool) or isinstance(expected, bool): return False
    if not isinstance(actual, (int, float)) or not isinstance(expected, (int, float)): return False
    if not isfinite(float(actual)) or not isfinite(float(expected)): return False
    return {"lt": actual < expected, "lte": actual <= expected,
            "gt": actual > expected, "gte": actual >= expected}[op]

def evaluate_character_decisions(actor_states: Sequence[dict[str, Any]],
        rules: Sequence[dict[str, Any]], context: dict[str, Any] | None = None,
        max_decisions_per_actor: int | None = None) -> dict[str, Any]:
    """Evaluate every rule against one actor and shared context; emit intents only."""
    if not isinstance(actor_states, (list, tuple)) or not isinstance(rules, (list, tuple)):
        raise CharacterDecisionError("actor_states and rules must be sequences")
    if context is None: context = {}
    if not isinstance(context, dict): raise CharacterDecisionError("context must be an object")
    if max_decisions_per_actor is not None and (isinstance(max_decisions_per_actor, bool)
            or not isinstance(max_decisions_per_actor, int) or max_decisions_per_actor < 0):
        raise CharacterDecisionError("max_decisions_per_actor must be an integer >= 0")
    actors = {}
    for i, state in enumerate(actor_states):
        if not isinstance(state, dict): raise CharacterDecisionError(f"actor_states[{i}] must be an object")
        aid = state.get("actor_id")
        if not isinstance(aid, str) or not aid.strip() or aid in actors:
            raise CharacterDecisionError("actor_id values must be unique non-empty strings")
        actors[aid] = deepcopy(state)
    checked, ids = [], set()
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict): raise CharacterDecisionError(f"rules[{i}] must be an object")
        rid, aid = rule.get("id"), rule.get("actor_id")
        if not isinstance(rid, str) or not rid.strip() or rid in ids:
            raise CharacterDecisionError("rule IDs must be unique non-empty strings")
        ids.add(rid)
        if aid not in actors: raise CharacterDecisionError(f"{rid}: unknown actor_id")
        priority = rule.get("priority", 0)
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise CharacterDecisionError(f"{rid}: priority must be an integer")
        conditions, actions = rule.get("conditions", []), rule.get("actions")
        if not isinstance(conditions, list) or not isinstance(actions, list) or not actions:
            raise CharacterDecisionError(f"{rid}: conditions must be a list and actions non-empty")
        for cond in conditions:
            if not isinstance(cond, dict): raise CharacterDecisionError(f"{rid}: condition must be an object")
            path, op = cond.get("path"), cond.get("operator")
            if not isinstance(path, str) or not (path.startswith("actor.") or path.startswith("context.")):
                raise CharacterDecisionError(f"{rid}: path must start with actor. or context.")
            if op not in OPS: raise CharacterDecisionError(f"{rid}: unsupported operator")
            if op != "exists" and "value" not in cond: raise CharacterDecisionError(f"{rid}: value required")
        for action in actions:
            if not isinstance(action, dict) or not isinstance(action.get("type"), str) or not action["type"].strip():
                raise CharacterDecisionError(f"{rid}: actions require a non-empty type")
        checked.append({"id": rid, "actor_id": aid, "priority": priority,
                        "conditions": deepcopy(conditions), "actions": deepcopy(actions), "index": i})
    checked.sort(key=lambda r: (-r["priority"], r["index"]))
    decisions = {aid: [] for aid in actors}
    for rule in checked:
        actor = actors[rule["actor_id"]]
        matches = True
        for cond in rule["conditions"]:
            root_name, path = cond["path"].split(".", 1)
            exists, actual = _lookup(actor if root_name == "actor" else context, path)
            if not _match(actual, exists, cond["operator"], cond.get("value")):
                matches = False
                break
        if matches:
            decisions[rule["actor_id"]].append({"rule_id": rule["id"],
                "priority": rule["priority"], "actions": deepcopy(rule["actions"])})
    if max_decisions_per_actor is not None:
        for aid in decisions: decisions[aid] = decisions[aid][:max_decisions_per_actor]
    return {"schema": "nassaurus.character-decisions.v1", "decisions": decisions,
            "matched_rule_ids": [d["rule_id"] for aid in actors for d in decisions[aid]],
            "actor_count": len(actors), "decision_count": sum(map(len, decisions.values()))}

def to_character_decision_manifest(result: dict[str, Any]) -> dict[str, Any]:
    """Return a detached adapter-facing decision manifest."""
    return deepcopy(result)
