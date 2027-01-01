"""Renderer-neutral animation layer blending and mask resolution."""
from __future__ import annotations

from typing import Any


def validate_layers(layers: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(layers, list) or not layers:
        return ["layers must be a non-empty list"]
    seen: set[str] = set()
    for i, layer in enumerate(layers):
        label = f"layers[{i}]"
        if not isinstance(layer, dict):
            errors.append(f"{label} must be an object")
            continue
        lid = layer.get("id")
        if not isinstance(lid, str) or not lid.strip():
            errors.append(f"{label}.id must be non-empty")
        elif lid in seen:
            errors.append(f"duplicate layer id: {lid}")
        else:
            seen.add(lid)
        if not isinstance(layer.get("clip_id"), str) or not layer["clip_id"].strip():
            errors.append(f"{label}.clip_id must be non-empty")
        weight = layer.get("weight", 1.0)
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not 0 <= weight <= 1:
            errors.append(f"{label}.weight must be between 0 and 1")
        if layer.get("mode", "override") not in {"override", "additive"}:
            errors.append(f"{label}.mode must be override or additive")
        priority = layer.get("priority", 0)
        if isinstance(priority, bool) or not isinstance(priority, int):
            errors.append(f"{label}.priority must be an integer")
        mask = layer.get("mask", [])
        if not isinstance(mask, list) or any(not isinstance(x, str) or not x.strip() for x in mask):
            errors.append(f"{label}.mask must be a list of target IDs")
        elif len(mask) != len(set(mask)):
            errors.append(f"{label}.mask must not contain duplicates")
    return errors


def resolve_layers(layers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return stable evaluation order; higher priority layers evaluate last."""
    errors = validate_layers(layers)
    if errors:
        raise ValueError("invalid animation layers: " + "; ".join(errors))
    return [
        {
            "id": layer["id"],
            "clip_id": layer["clip_id"],
            "weight": float(layer.get("weight", 1.0)),
            "mode": layer.get("mode", "override"),
            "priority": layer.get("priority", 0),
            "mask": tuple(layer.get("mask", [])),
        }
        for layer in sorted(layers, key=lambda item: (item.get("priority", 0), item["id"]))
        if layer.get("weight", 1.0) > 0
    ]


def blend_scalar(base: float, samples: list[dict[str, Any]]) -> float:
    """Blend scalar samples in order, respecting target masks and layer modes."""
    value = float(base)
    for sample in samples:
        weight = float(sample["weight"])
        target = sample.get("target")
        mask = sample.get("mask", ())
        if mask and target not in mask:
            continue
        sample_value = sample.get("value")
        if isinstance(sample_value, bool) or not isinstance(sample_value, (int, float)):
            raise ValueError("blend_scalar only accepts numeric sample values")
        if sample["mode"] == "override":
            value = value * (1 - weight) + float(sample_value) * weight
        elif sample["mode"] == "additive":
            value += float(sample_value) * weight
        else:
            raise ValueError(f"unsupported blend mode: {sample['mode']}")
    return value
