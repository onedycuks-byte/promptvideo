# Nassaurus v24 Stage 6E — Character Acting & Gesture Director

## Purpose
A renderer-neutral action-plan compiler for explicit character acting cues: idle, walk, head turn, point, wave, talk, and react. Each action carries actor, timing, target, priority, blend mode, body-channel mask, optional expression, speech cue, and parameters.

## Contract
- compile_acting_plan(plan) validates and sorts actions by start time, descending priority, then stable ID.
- active_actions(compiled, time_seconds, actor_id=None) samples the half-open interval [start, end) and can isolate one actor.
- to_animation_layers(compiled) exports descriptors compatible in shape with the animation-layer planning stage.
- Simultaneous override actions on the same actor and same body channel are rejected. Disjoint channels can overlap; additive actions can overlap.

## Limits
This is a planning/compiler layer only. It does not parse natural-language prompts, create keyframes, synthesize skeletal motion, retarget rigs, drive Three.js, or guarantee that a clip exists. The clip_id in the layer adapter is currently the action name and requires a later clip-binding registry.

## Safety
No production generator, scheduler, script bank, TTS, FFmpeg publishing path, secrets, or Facebook auto-post behavior is changed. Production remains in legacy mode.
