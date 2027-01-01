# Nassaurus Studio v24 — Stage 6K: Cinematic Camera Director

## Purpose
The camera director adds renderer-neutral shot planning and camera continuity. It defines shot scale, framing, angle, movement, subject/target, focal length, movement parameters and easing.

## API
- `compile_camera_plan(plan)`: validates scene references, actor/prop targets, shot bounds, supported cinematic vocabulary and non-overlapping camera intervals per scene.
- `sample_camera_plan(compiled, scene_id, time_seconds)`: samples the active shot and eased movement progress.
- `to_camera_cues(compiled)`: exports camera cue descriptors for a future renderer adapter.

## Supported vocabulary
Shot types: establishing, wide, full, medium, close_up, extreme_close_up, over_shoulder, point_of_view, insert.
Framing: center, rule_of_thirds_left/right, profile, two_shot, group, headroom.
Angles: eye_level, low, high, birds_eye, worms_eye, dutch.
Movement: static, pan, tilt, dolly, truck, orbit, crane, zoom, handheld.

## Scope
This is a planning module. It does not calculate physical camera transforms, generate keyframes automatically, control a renderer, or render MP4. Movement parameters remain authored metadata until a renderer adapter is connected.
