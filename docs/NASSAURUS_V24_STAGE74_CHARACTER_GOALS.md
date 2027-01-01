# Nassaurus Studio v24 — Stage 74: Character Goal & Motivation System

## Scope
Adds authored short-term and long-term character goals, bounded priority/progress,
active/paused/completed/blocked states, and explicit obstacle/opportunity signals.
Motivation is evaluated deterministically per actor and exposed as a detached
JSON-friendly manifest.

## Behavior-planning bridge
Behavior candidates may declare `goal_weights`. The existing planner accepts an
optional `goal_motivations_by_actor` mapping and adds the weighted motivation
contribution to candidate scores. Omitting the mapping preserves prior scoring.
Eligibility rules and deterministic tie-breaking are unchanged.

## Motivation formula
For active goals:

`clamp(priority * (1 - progress) + opportunity_strength - obstacle_strength, 0, 1)`

Inactive goals receive zero motivation. Signals after the optional evaluation
time are ignored. Inputs are authored snapshots; no source objects are mutated.

## Boundaries
This stage does not invent goals, infer motivations, learn autonomously, update
goal progress from live scenes, execute behavior, persist a database, synthesize
animation/dialogue, render MP4, or publish content. Existing production and
publishing pipelines remain untouched.
