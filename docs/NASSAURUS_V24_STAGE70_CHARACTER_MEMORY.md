# Nassaurus v24 — Stage 70: Character Memory & Experience System

## Purpose
Provides authored, per-character event memories and deterministic retrieval for story-planning systems.

## Capabilities
- Store authored event summaries, timestamps, importance, memory type, participants, tags, and provenance label.
- Isolate retrieval by actor.
- Retrieve by matching authored tags and/or participant IDs.
- Deterministic ranking by relevance, importance, recency, then authored order.
- Validate unique memory IDs and finite non-negative timestamps.
- Export detached JSON-friendly manifests.

## Boundaries
The module does not create memories from live scenes, infer what a character experienced, summarize dialogue, mutate relationship scores, learn autonomously, persist to a database, execute behavior, or render animation/video. Memory content is explicitly authored and supplied by the caller.
