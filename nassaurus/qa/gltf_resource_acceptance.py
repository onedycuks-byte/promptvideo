"""Audit local glTF buffer and image resources and declared buffer sizes."""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit


def inspect_gltf_resources(document: Any, document_path: str | Path) -> dict[str, Any]:
    """Check local resource references and exact buffer byteLength declarations.

    This is an offline file/size gate; it does not decode accessor or image data.
    """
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
            label = f"{section}[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{label} must be an object")
                continue
            uri = entry.get("uri")
            if uri is None:
                if section == "buffers":
                    errors.append(f"{label} has no URI; standalone glTF requires an external or data URI")
                elif "bufferView" not in entry:
                    errors.append(f"{label} has neither uri nor bufferView")
                continue
            if not isinstance(uri, str) or not uri:
                errors.append(f"{label} URI must be a non-empty string")
                continue
            if uri.startswith("data:"):
                try:
                    header, payload = uri.split(",", 1)
                    if ";base64" in header:
                        decoded_size = len(base64.b64decode(payload, validate=True))
                    else:
                        decoded_size = len(unquote(payload).encode("utf-8"))
                    record = {"section": section, "index": index, "uri_kind": "data",
                              "status": "EMBEDDED", "decoded_bytes": decoded_size}
                    if section == "buffers":
                        declared = entry.get("byteLength")
                        if isinstance(declared, bool) or not isinstance(declared, int) or declared < 0:
                            errors.append(f"{label}.byteLength must be a non-negative integer")
                        elif decoded_size != declared:
                            errors.append(
                                f"{label} data URI size {decoded_size} does not match byteLength {declared}"
                            )
                    resources.append(record)
                except (ValueError, base64.binascii.Error) as exc:
                    errors.append(f"{label} has invalid data URI: {exc}")
                continue
            parsed = urlsplit(uri)
            if parsed.scheme or parsed.netloc or uri.startswith(("/", "\\\\")):
                errors.append(f"{label} external URI must be a local relative path: {uri}")
                continue
            decoded = unquote(parsed.path)
            if not decoded or "\\x00" in decoded or "\\\\" in decoded:
                errors.append(f"{label} URI path is invalid")
                continue
            candidate = (base / decoded).resolve()
            try:
                candidate.relative_to(base)
            except ValueError:
                errors.append(f"{label} URI escapes the asset directory: {uri}")
                continue
            if not candidate.is_file():
                errors.append(f"{label} referenced file is missing: {uri}")
                resources.append({"section": section, "index": index, "uri_kind": "external",
                                  "status": "MISSING", "uri": uri})
                continue
            actual_size = candidate.stat().st_size
            record = {"section": section, "index": index, "uri_kind": "external",
                      "status": "FOUND", "uri": uri, "bytes": actual_size}
            if section == "buffers":
                declared = entry.get("byteLength")
                if isinstance(declared, bool) or not isinstance(declared, int) or declared < 0:
                    errors.append(f"{label}.byteLength must be a non-negative integer")
                elif actual_size != declared:
                    errors.append(
                        f"{label} file size {actual_size} does not match byteLength {declared}"
                    )
            resources.append(record)
    return {
        "valid": not errors,
        "errors": errors,
        "resources": resources,
        "resource_count": len(resources),
        "external_found": sum(x["status"] == "FOUND" for x in resources),
        "embedded_count": sum(x["status"] == "EMBEDDED" for x in resources),
    }
