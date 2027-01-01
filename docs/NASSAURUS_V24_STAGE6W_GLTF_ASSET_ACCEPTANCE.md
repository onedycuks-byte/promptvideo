# Stage 6W — GLB/GLTF Asset Structural Acceptance

## Purpose
Run the existing Nassaurus glTF 2.0 structural inspector against actual model files found in Bimo/Jaka character asset folders.

## Status model
- `NO_MODEL_FILES`: no candidate GLB/GLTF found.
- `STRUCTURE_VALID_ONLY`: every discovered file passes container/JSON metadata inspection.
- `INVALID_MODEL_FILES`: at least one candidate fails parsing or structural validation.

## Scope and limits
GLB uses the existing binary container parser. GLTF uses JSON parsing and the existing document inspector. External buffer/image resources are not fetched. A valid result is not proof of decoded vertex data, skin deformation, animation playback, lip-sync, or visual quality. Later stages must run the existing bone, morph, clip, and browser runtime checks against the same exact asset file.

This stage does not modify production rendering or publishing.
