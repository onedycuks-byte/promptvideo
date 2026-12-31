# Stage 6K — Animation Clip Metadata & Track Compatibility

## Delivered

- Resolves registry animation_clip_id values to exactly one named glTF animation.
- Validates sampler/channel references, input/output accessor types for transform and weights tracks, interpolation identifiers, and available input-time bounds.
- Optionally checks transform nodes against canonical bone mapping and weights tracks against mesh morph-target counts.
- Reports clip duration when accessor min/max metadata is available; missing bounds are warnings, not fabricated values.
- Adds 11 unit tests and includes the module/tests in the validation workflow.

## Limits

Metadata-only validation. It does not decode accessor buffer payloads, verify keyframe ordering from binary data, calculate CUBICSPLINE payload cardinality, retarget skeletons, evaluate morph weights, or play animation in Three.js. Registry duration comparison is advisory (0.05 second tolerance). Weights tracks are checked against the target mesh morph count, not semantically matched across every mesh.

## Production safety

No production renderer, scheduler, audio, publishing, secrets, or auto-post workflow is changed. This is integration-branch code, not production activation.
