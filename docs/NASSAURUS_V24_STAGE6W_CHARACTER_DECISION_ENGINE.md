# Nassaurus v24 — Stage 6W: Character Intelligence & Decision Engine

## Purpose
Deterministic authored rule evaluation for character response planning. Rules inspect actor state and shared scene context, then emit declarative action intents for downstream adapters.

## Rule model
- Unique rule and actor IDs; integer priority.
- All conditions in a rule must match.
- Paths start with actor. or context.
- Operators: eq, ne, lt, lte, gt, gte, in, exists.
- Higher priority rules are emitted first; authored order breaks ties.
- Optional per-actor decision limit is applied after ranking.

## Integration boundary
This engine does not infer missing facts, learn autonomously, execute actions, synthesize dialogue or animation, access GLB assets, invoke a renderer, or change the production pipeline. It returns a detached planning manifest.

## Validation
Run: python -m unittest tests.test_nassaurus_character_decision_engine -v
