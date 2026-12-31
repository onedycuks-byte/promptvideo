#!/usr/bin/env python3
"""Report camera-related source locations in the archived Nassaurus v24 engine."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

PATTERNS = (
    re.compile(r"PerspectiveCamera|OrthographicCamera"),
    re.compile(r"camera\\.position|camera\\.lookAt"),
    re.compile(r"lookAt\\s*\\("),
    re.compile(r"camera\\s*=|this\\.camera"),
    re.compile(r"setViewOffset|fov|zoom"),
)


def inspect(path: Path, context: int = 3) -> tuple[list[str], list[tuple[int, str]]]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hits: dict[int, str] = {}
    for number, line in enumerate(lines, 1):
        if any(pattern.search(line) for pattern in PATTERNS):
            hits[number] = line.rstrip()
    if not hits:
        raise RuntimeError("no recognizable camera declarations or updates found")

    selected: set[int] = set()
    for number in hits:
        selected.update(range(max(1, number - context), min(len(lines), number + context) + 1))
    excerpts = [(number, lines[number - 1].rstrip()) for number in sorted(selected)]
    return [f"camera-related match at line {n}: {line.strip()}" for n, line in hits.items()], excerpts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", type=Path)
    parser.add_argument("--context", type=int, default=3)
    args = parser.parse_args()
    if not args.engine.is_file():
        parser.error(f"engine file not found: {args.engine}")
    if args.context < 0 or args.context > 20:
        parser.error("--context must be between 0 and 20")
    matches, excerpts = inspect(args.engine, args.context)
    print(f"Found {len(matches)} camera-related source lines in {args.engine}")
    for item in matches:
        print(item)
    print("\\n--- CAMERA SOURCE EXCERPTS ---")
    for number, line in excerpts:
        print(f"{number:5d}: {line}")
    print("--- END CAMERA SOURCE EXCERPTS ---")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
