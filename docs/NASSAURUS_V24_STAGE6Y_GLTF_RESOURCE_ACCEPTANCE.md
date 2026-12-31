# Stage 6Y — Local glTF Resource Acceptance

Checks the external resources referenced by a local .gltf JSON document:
- local relative buffer/image files must exist;
- absolute, remote, traversal, and invalid paths fail closed;
- valid data URIs are recognized as embedded;
- images using bufferView are accepted without an external URI.

This is offline path/existence validation. It does not decode buffers, verify
declared byteLength against actual glTF binary semantics, decode image formats,
or validate GPU upload/playback. GLB resources embedded in BIN chunks remain
covered by the existing GLB structural gate.

The tests use temporary files and synthetic JSON, not production character assets.
