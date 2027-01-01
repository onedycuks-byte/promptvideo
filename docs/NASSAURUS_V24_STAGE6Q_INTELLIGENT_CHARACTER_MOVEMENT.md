# Nassaurus Studio v25 — Intelligent Character Movement

## Capabilities
- Deterministic A* route planning on the XZ plane around circular actor/prop obstacle approximations.
- Configurable actor radius, obstacle radii, clearance, grid resolution and search expansion limit.
- Exact start and goal endpoints retained in the generated polyline.
- Constant-speed timed movement manifests and position sampling.

## API
- `plan_character_path(start, goal, obstacles=None, actor_radius=0.5, clearance=0.2, grid_step=0.5, max_expansions=50000)`
- `compile_character_movement(path, duration_seconds, start_time=0.0)`
- `sample_character_movement(compiled, time_seconds)`

Coordinates are [x,z] in the host world coordinate convention. Obstacles are `{id, position:[x,z], radius}`.

## Limitations
This is a deterministic planning-layer feature, not a physics engine. It uses a fixed grid and circular approximations, does not infer GLB colliders, does not avoid moving obstacles dynamically, and does not generate animation clips or control a renderer. The caller must replan if obstacles move. Tight passages may be missed at coarse grid resolution.
Existing production pipeline, scene defaults, characters, rendering and publishing are untouched.
