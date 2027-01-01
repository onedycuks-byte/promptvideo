# Nassaurus v24 — Keyframe Timeline

## Purpose

A renderer-neutral timeline describes animated properties as ordered keyframes.
Tracks can target bones, morph targets, the character root, camera, or props.
The sampler returns values at an exact timeline time without depending on a
rendering library.

## Supported values

Scalar values and 2-, 3-, or 4-component vectors are supported. Adjacent
keyframes must have matching shapes. Interpolation supports linear, ease-in,
ease-out, ease-in-out, and step easing.

## Validation

Track IDs must be unique. Keyframe times must be non-negative, strictly
increasing, and no later than the timeline duration. Target identifiers and
property names are required. Unsupported target types, easing names, and
value shapes are rejected.

## Boundary

This is a planning and sampling module, not a skeletal animation renderer.
The next integration layer must map sampled track targets/properties to actual
Three.js bones, morph influences, camera transforms, and prop transforms.
