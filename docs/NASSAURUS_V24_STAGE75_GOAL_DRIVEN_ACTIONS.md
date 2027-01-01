# Nassaurus Studio v24 — Stage 75: Goal-Driven Action System

## Scope
Adds a deterministic planner that converts evaluated, authored character goals
into ranked action intents. Options are actor- and goal-scoped and can declare
context-tag requirements, prerequisites, target actors, weights, and metadata.

## Planning
An option is eligible only when its goal exists for the same actor, the goal is
active and motivated, all required context tags are present, and all declared
prerequisite action IDs are complete. Eligible options rank first, then by
motivation multiplied by authored action weight, with authored order as the
stable tie-breaker. Output is a detached JSON-friendly manifest.

## Boundaries
The module does not execute actions, move characters, update goal progress,
infer missing goals, resolve physical feasibility, call the renderer, render
MP4, or publish content. Prerequisites are authored action dependencies, not
runtime execution receipts. Existing production pipeline remains unchanged.
