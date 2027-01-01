"""Authored, deterministic character memory and experience retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Mapping, Sequence


def _text(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _tags(values: Sequence[str], field_name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{field_name} must be a sequence of strings")
    result = tuple(_text(item, field_name) for item in values)
    if len(result) != len(set(result)):
        raise ValueError(f"{field_name} must not contain duplicates")
    return result


def _unit(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be numeric")
    number = float(value)
    if not isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"{field_name} must be finite and within 0..1")
    return number


@dataclass(frozen=True)
class CharacterMemory:
    memory_id: str
    actor_id: str
    summary: str
    occurred_at: float
    importance: float = 0.5
    memory_type: str = "event"
    participants: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    source: str = "authored"

    def __post_init__(self) -> None:
        for key in ("memory_id", "actor_id", "summary", "memory_type", "source"):
            _text(getattr(self, key), key)
        if isinstance(self.occurred_at, bool) or not isinstance(self.occurred_at, (int, float)):
            raise ValueError("occurred_at must be numeric")
        if not isfinite(float(self.occurred_at)) or self.occurred_at < 0:
            raise ValueError("occurred_at must be finite and non-negative")
        _unit(self.importance, "importance")
        object.__setattr__(self, "participants", _tags(self.participants, "participants"))
        object.__setattr__(self, "tags", _tags(self.tags, "tags"))


def validate_memories(memories: Sequence[CharacterMemory]) -> tuple[CharacterMemory, ...]:
    if isinstance(memories, (str, bytes)):
        raise ValueError("memories must be a sequence")
    result = tuple(memories)
    if any(not isinstance(item, CharacterMemory) for item in result):
        raise ValueError("all memories must be CharacterMemory instances")
    ids = [item.memory_id for item in result]
    if len(ids) != len(set(ids)):
        raise ValueError("memory_id values must be unique")
    return result


def retrieve_memories(
    memories: Sequence[CharacterMemory],
    actor_id: str,
    query_tags: Sequence[str] = (),
    participant_ids: Sequence[str] = (),
    limit: int = 10,
) -> tuple[dict[str, Any], ...]:
    """Retrieve only authored memories for one actor, ranked deterministically."""
    actor = _text(actor_id, "actor_id")
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    tags = set(_tags(query_tags, "query_tags"))
    participants = set(_tags(participant_ids, "participant_ids"))
    ranked = []
    for index, memory in enumerate(validate_memories(memories)):
        if memory.actor_id != actor:
            continue
        tag_hits = len(tags.intersection(memory.tags))
        participant_hits = len(participants.intersection(memory.participants))
        if tags and tag_hits == 0 and (not participants or participant_hits == 0):
            continue
        if participants and participant_hits == 0 and not tags:
            continue
        ranked.append((memory, tag_hits, participant_hits, index))
    ranked.sort(key=lambda item: (
        -(item[1] + item[2]), -item[0].importance, -item[0].occurred_at, item[3]
    ))
    return tuple({
        "memory_id": memory.memory_id,
        "actor_id": memory.actor_id,
        "summary": memory.summary,
        "occurred_at": memory.occurred_at,
        "importance": memory.importance,
        "memory_type": memory.memory_type,
        "participants": list(memory.participants),
        "tags": list(memory.tags),
        "source": memory.source,
        "tag_matches": tag_hits,
        "participant_matches": participant_hits,
        "relevance": tag_hits + participant_hits,
    } for memory, tag_hits, participant_hits, _ in ranked[:limit])


def memory_manifest(memories: Sequence[CharacterMemory]) -> dict[str, Any]:
    """Return a detached, JSON-friendly snapshot without changing memory records."""
    return {
        "schema": "nassaurus.character_memory.v1",
        "memories": [{
            "memory_id": item.memory_id,
            "actor_id": item.actor_id,
            "summary": item.summary,
            "occurred_at": item.occurred_at,
            "importance": item.importance,
            "memory_type": item.memory_type,
            "participants": list(item.participants),
            "tags": list(item.tags),
            "source": item.source,
        } for item in validate_memories(memories)],
    }
