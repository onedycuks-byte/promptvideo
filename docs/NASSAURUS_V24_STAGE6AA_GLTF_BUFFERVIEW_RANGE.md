# Stage 6AA — glTF BufferView Range Acceptance

Adds a focused metadata/range gate for every glTF `bufferView`:
- validates that `buffer` references an existing buffer;
- validates non-negative integer `byteOffset` (default zero);
- requires positive integer `byteLength`;
- checks offset + length does not exceed the referenced buffer's declared `byteLength`;
- validates optional `byteStride` as a multiple of four in the glTF-supported range 4–252;
- validates optional `target` against ARRAY_BUFFER (34962) and ELEMENT_ARRAY_BUFFER (34963).

The gate is integrated into the character-model acceptance inventory for
standalone glTF JSON. GLB container integration is intentionally deferred until
the BIN chunk's physical length can be checked alongside the JSON document. It checks declared buffer bounds, not the physical
GLB BIN chunk length or decoded accessor element ranges. Accessor/sparse layout
validation remains a separate future stage.

Tests use synthetic documents. No production Bimo/Jaka model is implied.
