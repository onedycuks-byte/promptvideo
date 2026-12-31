"""Audit external resource references in local glTF JSON assets."""
from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit


def inspect_gltf_resources(document: Any, document_path: str | Path) -> dict[str, Any]:
    """Check buffer/image URIs without network access or decoding binary payloads."""
    if not isinstance(document, dict):
        return {"valid": False, "errors": ["glTF document must be an object"], "resources": []}
    base = Path(document_path).resolve().parent
    resources: list[dict[str, Any]] = []
    errors: list[str] = []
    for section in ("buffers", "images"):
        entries = document.get(section, [])
        if not isinstance(entries, list):
            errors.append(f"{section} must be an array")
            continue
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"{section}[{index}] must be an object")
                continue
            uri = entry.get("uri")
            if uri is None:
                # Buffer without URI is valid only for GLB's BIN chunk. Image
                # without URI must reference a bufferView.
                if section == "images" and "bufferView" not in entry:
                    errors.append(f"images[{index}] has neither uri nor bufferView")
                continue
            if not isinstance(uri, str) or not uri:
                errors.append(f"{section}[{index}] URI must be a non-empty string")
                continue
            if uri.startswith("data:"):
                try:
                    header, payload = uri.split(",", 1)
                    if ";base64" in header:
                        decoded_size = len(base64.b64decode(payload, validate=True))
                    else:
                        decoded_size = len(unquote(payload).encode("utf-8"))
                    resources.append({"section": section, "index": index,
                                      "uri_kind": "data", "status": "EMBEDDED",
                                      "decoded_bytes": decoded_size})
                except (ValueError, base64.binascii.Error) as exc:
                    errors.append(f"{section}[{index}] has invalid data URI: {exc}")
                continue
            parsed = urlsplit(uri)
            if parsed.scheme or parsed.netloc or uri.startswith(("/", "\\\\")):
                errors.append(f"{section}[{index}] external URI must be a local relative path: {uri}")
                continue
            decoded = unquote(parsed.path)
            if not decoded or "\x00" in decoded or "\\\\" in decoded:
                errors.append(f"{section}[{index}] URI path is invalid")
                continue
            candidate = (base / decoded).resolve()
            try:
                candidate.relative_to(base)
            except ValueError:
                errors.append(f"{section}[{index}] URI escapes the asset directory: {uri}")
                continue
            if not candidate.is_file():
                errors.append(f"{section}[{index}] referenced file is missing: {uri}")
                resources.append({"section": section, "index": index,
                                  "uri_kind": "external", "status": "MISSING",
                                  "uri": uri})
                continue
            resources.append({"section": section, "index": index,
                              "uri_kind": "external", "status": "FOUND",
                              "uri": uri, "bytes": candidate.stat().st_size})
    return {"valid": not errors, "errors": errors, "resources": resources,
            "resource_count": len(resources),
            "external_found": sum(x["status"] == "FOUND" for x in resources),
            "embedded_count": sum(x["status"] == "EMBEDDED" for x in resources)}
