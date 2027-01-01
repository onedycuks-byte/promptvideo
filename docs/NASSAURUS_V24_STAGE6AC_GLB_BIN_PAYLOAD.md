# Stage 6AC — GLB BIN Payload Integration

## Delivered

- Parses the GLB v2 JSON and optional BIN chunks.
- Enforces JSON-first ordering and a single optional BIN chunk.
- Checks that GLB buffer[0] has no URI and is backed by the BIN chunk.
- Compares the BIN chunk byte count to the declared buffer byteLength.
- Allows the GLB specification's 0–3 trailing padding bytes and rejects short payloads or excess padding.
- Connects the GLB container report to the existing bufferView range and accessor layout validators.

## Scope and limitations

This is a container/payload-length acceptance gate. It does not decode accessor values, validate sparse index ordering, decode images, or prove that a production character deforms correctly in a browser. The GLB BIN chunk is checked by length and association; accessor and bufferView ranges are checked against the declared buffer length. The existing browser integration fixtures remain synthetic and are not production Bimo/Jaka assets.
