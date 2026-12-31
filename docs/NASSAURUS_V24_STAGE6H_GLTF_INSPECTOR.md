# Nassaurus v24 Stage 6H — glTF / GLB Structural Inspector

## Purpose

Provide renderer-independent structural inspection for parsed glTF 2.x JSON
documents and GLB v2 containers.

## Implemented

- GLB magic, version, declared total length, chunk bounds, alignment and types.
- Exactly one leading JSON chunk.
- glTF 2.x asset version check.
- Node, scene, mesh, camera and skin index references.
- Skin joint and inverse-bind-matrix accessor references.
- Mesh primitive attribute/index/morph-target accessor references.
- Animation sampler input/output accessors and channel targets.
- A deterministic structural summary.

## Limitations

This is not a complete Khronos glTF Validator. It does not decode buffer
accessors, verify binary byte offsets/strides, validate every extension or
material schema, load external URI resources, inspect actual skeleton
semantics, or test Three.js playback. A structurally valid report is not proof
that an asset renders correctly. Full conformance should later be checked
against the official glTF Validator and the actual renderer loader.
