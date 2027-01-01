# Stage 6AB — glTF Accessor Data Layout Acceptance

Adds an offline accessor-layout gate for standalone glTF JSON:
- validates supported component types, accessor types, positive counts, and offsets;
- computes scalar/vector/matrix element sizes, including matrix column padding;
- checks accessor ranges against bufferView byteLength and effective byteStride;
- validates component alignment and normalized-type restrictions;
- validates sparse accessor count, index component type, and sparse index/value ranges;
- permits accessors without bufferView as zero-initialized accessors.

This is metadata/range validation only. It does not decode actual binary values,
verify sparse index ordering or uniqueness, validate semantic-specific accessor
formats, or prove GPU upload/browser playback. GLB BIN payload association is
still a separate container-aware task.

Tests use synthetic documents; no production Bimo/Jaka model is implied.
