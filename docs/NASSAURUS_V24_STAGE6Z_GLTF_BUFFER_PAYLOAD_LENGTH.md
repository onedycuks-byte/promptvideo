# Stage 6Z — glTF Buffer Payload Length Gate

Extends the local resource audit for standalone .gltf documents:
- external buffer files must exist inside the asset directory;
- each external buffer's actual file size must equal its declared byteLength;
- embedded data-URI buffers are decoded for byte-count validation;
- embedded buffer byte count must equal declared byteLength;
- a standalone .gltf buffer without a URI is rejected (URI-less buffers belong to GLB BIN-chunk handling);
- image URI existence/path checks and bufferView-backed images remain supported.

The check is deliberately limited to byte counts and safe local references. It
does not decode accessor layouts, validate image codecs, verify bufferView /
accessor bounds, or prove browser playback. GLB BIN-chunk padding and buffer
association require a separate container-aware payload gate.

Tests use temporary files and synthetic documents; no production character
asset is implied or accepted by this stage.
