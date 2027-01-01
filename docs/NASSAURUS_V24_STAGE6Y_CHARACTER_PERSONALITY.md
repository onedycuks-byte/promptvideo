# Stage 6Y — Character Behavior & Personality System

## Purpose
Adds an authored, renderer-neutral personality profile and deterministic behavior-candidate scoring.

## Profile data
Each actor can carry numeric traits (0–1), weighted behavior tendencies (0–1), response-style metadata, stable preference tags, and avoidance tags. Values are authored by the caller; this module does not assign personalities to existing characters.

## Scoring
A candidate score combines its finite base score, weighted profile traits, an optional named tendency, and context-gated preference/avoidance adjustments. Candidates are sorted by descending score; authored order is the stable tie-breaker. Results include matched tags and rank.

## API
- `PersonalityProfile`, `ResponseStyle`, `BehaviorCandidate`
- `validate_profiles(profiles)`
- `score_behavior_candidates(profile, candidates, context_tags=(), preference_bonus=0.25, avoidance_penalty=0.5)`
- `personality_manifest(profiles)`

## Boundaries
This is deterministic authored-data evaluation, not psychological assessment, autonomous learning, dialogue generation, action execution, animation, GLB rigging, rendering, or MP4 production. It does not modify existing character definitions or the established production pipeline.
