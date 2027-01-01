# Nassaurus v24 — Stage 6Z: Character Relationship & Social Intelligence

## Purpose
Adds a renderer-neutral, deterministic relationship model between authored actors and a scoring layer for candidate social responses.

## Model
- Directed relationship profiles: source actor, target actor, familiarity, trust, affinity, respect, tension, label, and authored history tags.
- Reverse relationships are separate records; reciprocity is never assumed.
- Social behavior candidates can reference relationship dimensions, required history tags, and active scene context tags.
- Candidate ranking places eligible candidates first, then sorts by descending score; authored order breaks ties.
- Manifest export returns detached JSON-friendly data.

## Boundaries
This is authored planning data, not an autonomous social simulation. It does not infer emotions, generate dialogue, update trust, learn from scenes, execute actions, resolve conflicts, or render animation/video. All relationship values and history tags must be explicitly authored by the caller.
