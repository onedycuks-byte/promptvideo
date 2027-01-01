# Nassaurus Studio v24 — Character Spatial Intelligence

## Scope
Adds renderer-neutral spatial checks and deterministic formation layout. The module provides pairwise center distances, nearest-neighbour reports, approximate sphere-overlap checks, and line/circle/grid placement generation.

## API
- `analyze_actor_spacing(actors, collision_padding=0.0)`
- `build_character_formation(actor_ids, formation="line", origin=(0,0,0), spacing=2.0, columns=None, radii=None)`
- `validate_formation_clearance(placements, padding=0.0)`

Each actor supplies an ID and a world position; optional radius defaults to 0.5 world units. A collision is reported when center distance is less than the sum of the two authored radii plus padding. Formation spacing is center-to-center for adjacent line/grid actors and nearest neighbours in a circle.

## Safety and limitations
- Radius is an authored bounding-sphere approximation; it is not extracted from GLB geometry.
- This stage does not perform physics simulation, continuous collision detection, pathfinding, obstacle avoidance, terrain grounding, IK, or animation.
- Generated coordinates are renderer-neutral and must be applied by the existing opt-in multi-character runtime or another adapter.
- Existing production entry points, default characters, publishing, and rendering are unchanged.
