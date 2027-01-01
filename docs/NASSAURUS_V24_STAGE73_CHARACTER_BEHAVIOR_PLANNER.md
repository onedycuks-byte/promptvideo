# Nassaurus v24 — Stage 73: Character Autonomous Behavior Planning

## Purpose
Introduces a deterministic planning layer that ranks authored behavior candidates using character personality, current emotion, scene context tags, and proximity awareness.

## Capabilities
- Per-actor authored behavior candidate catalogs.
- Explainable scoring from base score, personality trait weights, and emotion weights.
- Eligibility gates for minimum emotion intensities, required scene tags, nearby actors, nearby objects, and a specified nearby target.
- Eligible candidates always rank before ineligible candidates; score descending and authored order break ties.
- Per-actor candidate limits and detached JSON-friendly manifests.
- Actor-isolated planning and explicit reasons when a candidate is ineligible.

## Boundaries
"Autonomous" means selecting and ranking from creator-authored candidate intents using supplied snapshots. It does not invent actions, execute actions, mutate emotions/memories/relationships, run animation, call a renderer, or produce MP4. The caller remains responsible for reviewing and deciding whether to execute any intent.
