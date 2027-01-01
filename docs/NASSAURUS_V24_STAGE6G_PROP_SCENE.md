# Nassaurus Studio v15 — Prop & Scene Interaction

## Purpose
A renderer-neutral event timeline for props in a scene. It records where a prop is, who owns or holds it, whether it is visible/active, and when those properties change.

## Prop state
Each prop has a unique id, optional display name, position/rotation (3D vectors), positive scale, optional actor owner, and visible/active flags.

## Events
Events are deterministic and ordered by timestamp then id:
- `move`: update position and optional rotation.
- `attach`: assign prop to a known actor.
- `release`: clear its owner.
- `show` / `hide`: visibility.
- `activate` / `deactivate`: logical activity.

## API
- `compile_prop_scene(plan)`: validate props, transforms, actor references, event names, and times.
- `sample_prop_scene(compiled, time_seconds)`: replay events up to a timestamp and return a snapshot.
- `prop_state_at(compiled, prop_id, time_seconds)`: sample one prop.

## Scope
This is a planning/state layer only. It does not perform physics, attachment constraints, collision detection, hand IK, or renderer updates. Interaction Studio remains a separate layer; an integration adapter can be added after the contracts are validated. No rendering or publishing occurs.
