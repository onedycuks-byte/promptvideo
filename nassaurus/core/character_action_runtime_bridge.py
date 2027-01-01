"""Validate and package action dispatches for an explicitly supplied runtime.

This bridge emits host-facing command records only. It never calls a runtime,
changes lifecycle state, or causes character/scene side effects.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping, Sequence


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def compile_runtime_dispatch_batch(
    dispatch_manifest: Mapping[str, Any],
    *,
    runtime_id: str,
    actor_ids: Sequence[str],
    supported_channels: Sequence[str],
) -> dict[str, Any]:
    """Validate adapter envelopes against a runtime contract and package commands."""
    runtime_id = _required_text(runtime_id, "runtime_id")
    if not isinstance(dispatch_manifest, Mapping) or dispatch_manifest.get(
        "schema"
    ) != "nassaurus.character_action_dispatch_manifest.v1":
        raise ValueError("dispatch_manifest must be a character action dispatch manifest")
    if not isinstance(actor_ids, (list, tuple)) or isinstance(actor_ids, (str, bytes)):
        raise ValueError("actor_ids must be a sequence")
    actors = tuple(_required_text(item, "actor_id") for item in actor_ids)
    if len(actors) != len(set(actors)):
        raise ValueError("actor_ids must be unique")
    if not isinstance(supported_channels, (list, tuple)) or isinstance(
        supported_channels, (str, bytes)
    ):
        raise ValueError("supported_channels must be a sequence")
    channels = tuple(_required_text(item, "supported_channel") for item in supported_channels)
    if len(channels) != len(set(channels)):
        raise ValueError("supported_channels must be unique")
    dispatches = dispatch_manifest.get("dispatches")
    if not isinstance(dispatches, list):
        raise ValueError("dispatch_manifest is missing dispatches")

    actor_set, channel_set = set(actors), set(channels)
    commands, rejected, seen = [], [], set()
    for index, dispatch in enumerate(dispatches):
        if not isinstance(dispatch, Mapping):
            raise ValueError(f"dispatches[{index}] must be a mapping")
        dispatch_id = _required_text(dispatch.get("dispatch_id"), "dispatch_id")
        if dispatch_id in seen:
            raise ValueError(f"duplicate dispatch_id: {dispatch_id}")
        seen.add(dispatch_id)
        actor_id = _required_text(dispatch.get("actor_id"), "actor_id")
        channel = _required_text(dispatch.get("channel"), "channel")
        adapter_id = _required_text(dispatch.get("adapter_id"), "adapter_id")
        operation = _required_text(dispatch.get("operation"), "operation")
        action_id = _required_text(dispatch.get("action_id"), "action_id")
        reason = None
        if actor_id not in actor_set:
            reason = "actor_not_registered"
        elif channel not in channel_set:
            reason = "channel_not_supported"
        target_actor_id = dispatch.get("target_actor_id")
        if target_actor_id is not None:
            target_actor_id = _required_text(target_actor_id, "target_actor_id")
            if target_actor_id not in actor_set:
                reason = "target_actor_not_registered"
        if dispatch.get("lifecycle_status") != "queued":
            reason = "action_not_dispatchable"
        payload = dispatch.get("payload", {})
        if not isinstance(payload, Mapping):
            raise ValueError(f"{dispatch_id}: payload must be a mapping")
        if reason:
            rejected.append({"dispatch_id": dispatch_id, "action_id": action_id, "reason": reason})
            continue
        commands.append({
            "command_id": f"{runtime_id}:{dispatch_id}",
            "runtime_id": runtime_id,
            "dispatch_id": dispatch_id,
            "action_id": action_id,
            "actor_id": actor_id,
            "target_actor_id": target_actor_id,
            "adapter_id": adapter_id,
            "channel": channel,
            "operation": operation,
            "payload": deepcopy(dict(payload)),
        })
    return {
        "schema": "nassaurus.runtime_dispatch_batch.v1",
        "runtime_id": runtime_id,
        "commands": commands,
        "rejected": rejected,
        "command_count": len(commands),
        "rejected_count": len(rejected),
        "execution_required": True,
    }


def runtime_dispatch_batch_copy(batch: Mapping[str, Any]) -> dict[str, Any]:
    """Return a detached copy of a runtime dispatch batch."""
    if not isinstance(batch, Mapping) or batch.get(
        "schema"
    ) != "nassaurus.runtime_dispatch_batch.v1":
        raise ValueError("batch must be a runtime dispatch batch")
    return deepcopy(dict(batch))
