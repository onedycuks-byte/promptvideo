"""Renderer-neutral adapter envelopes for coordinated character actions.

Builds dispatch descriptions for a host runtime. It never invokes adapters,
changes action lifecycle state, or performs animation/scene side effects.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


@dataclass(frozen=True)
class ActionAdapterBinding:
    action_type: str
    adapter_id: str
    channel: str
    operation: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("action_type", "adapter_id", "channel", "operation"):
            _text(getattr(self, name), name)
        if not isinstance(self.metadata, Mapping):
            raise ValueError("metadata must be a mapping")
        object.__setattr__(self, "metadata", deepcopy(dict(self.metadata)))


def build_action_dispatch_manifest(
    execution_state: Mapping[str, Any],
    bindings: Sequence[ActionAdapterBinding],
    *,
    include_blocked: bool = False,
) -> dict[str, Any]:
    """Compile lifecycle state into deterministic, non-executing dispatch envelopes."""
    if not isinstance(execution_state, Mapping) or execution_state.get("schema") != "nassaurus.character_action_execution_state.v1":
        raise ValueError("execution_state must be a character action execution state")
    if isinstance(bindings, (str, bytes)):
        raise ValueError("bindings must be a sequence")
    binding_items = tuple(bindings)
    if any(not isinstance(item, ActionAdapterBinding) for item in binding_items):
        raise ValueError("bindings must contain ActionAdapterBinding instances")
    by_type = {}
    adapter_ids = set()
    for binding in binding_items:
        if binding.action_type in by_type:
            raise ValueError(f"duplicate action_type binding: {binding.action_type}")
        if binding.adapter_id in adapter_ids:
            raise ValueError(f"duplicate adapter_id: {binding.adapter_id}")
        by_type[binding.action_type] = binding
        adapter_ids.add(binding.adapter_id)

    actions = execution_state.get("actions")
    if not isinstance(actions, Mapping):
        raise ValueError("execution_state is missing actions")
    dispatches = []
    skipped = []
    for action_id, action in actions.items():
        if not isinstance(action, Mapping):
            raise ValueError("execution action entries must be mappings")
        status = action.get("status")
        if status != "queued" and not (include_blocked and status == "blocked"):
            continue
        binding = by_type.get(action.get("action_type"))
        if binding is None:
            skipped.append({
                "action_id": action_id,
                "reason": "adapter_not_bound",
                "action_type": action.get("action_type"),
            })
            continue
        if status == "blocked":
            skipped.append({"action_id": action_id, "reason": "action_blocked"})
            continue
        payload = deepcopy(action.get("metadata", {}))
        dispatches.append({
            "dispatch_id": f"{action_id}:{action.get('updated_at')}",
            "action_id": action_id,
            "actor_id": action.get("actor_id"),
            "goal_id": action.get("goal_id"),
            "target_actor_id": action.get("target_actor_id"),
            "adapter_id": binding.adapter_id,
            "channel": binding.channel,
            "operation": binding.operation,
            "payload": payload,
            "adapter_metadata": deepcopy(dict(binding.metadata)),
            "lifecycle_status": status,
        })
    return {
        "schema": "nassaurus.character_action_dispatch_manifest.v1",
        "dispatches": dispatches,
        "skipped": skipped,
        "dispatch_count": len(dispatches),
        "skipped_count": len(skipped),
        "execution_state_updated_at": execution_state.get("updated_at"),
    }


def action_dispatch_manifest_copy(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached copy of a validated dispatch manifest."""
    if not isinstance(manifest, Mapping) or manifest.get("schema") != "nassaurus.character_action_dispatch_manifest.v1":
        raise ValueError("manifest must be a character action dispatch manifest")
    return deepcopy(dict(manifest))
