# Nassaurus v24 — Stage 71: Character Emotion Evolution System

## Purpose
Adds deterministic, authored emotion state evolution for story-planning characters.

## Capabilities
- Per-actor emotion baseline and current state across joy, sadness, anger, fear, surprise, curiosity, trust, and tension.
- Time-based decay toward an authored baseline.
- Explicit event rules with signed emotion deltas and optional target actor.
- Bounded values and monotonic timestamps.
- Deterministic rule application and detached state manifests.

## Boundaries
No emotion inference from dialogue/audio/video, psychological diagnosis, autonomous learning, automatic relationship mutation, dialogue generation, action execution, or rendering. Event rules and starting state are authored inputs. The system is a planning primitive only.
