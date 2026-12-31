#!/usr/bin/env python3
"""Create a deterministic contact sheet for human review of a rendered MP4.

Requires FFmpeg. This is a review aid, not an artistic-quality score.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def build_command(ffmpeg: str, source: Path, output: Path, fps: float, columns: int,
                  rows: int, width: int, height: int) -> list[str]:
    if fps <= 0 or columns < 1 or rows < 1 or width < 1 or height < 1:
        raise ValueError("fps, grid dimensions, and thumbnail dimensions must be positive")
    filters = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"tile={columns}x{rows}:padding=12:margin=12"
    )
    return [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
        "-vf", filters, "-frames:v", "1", "-q:v", "2", str(output),
    ]


def create_contact_sheet(source: Path, output: Path, fps: float = 1.0,
                         columns: int = 3, rows: int = 3,
                         width: int = 270, height: int = 480) -> Path:
    if not source.is_file():
        raise FileNotFoundError(f"Input video not found: {source}")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg executable not found")
    output.parent.mkdir(parents=True, exist_ok=True)
    command = build_command(ffmpeg, source, output, fps, columns, rows, width, height)
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"FFmpeg contact-sheet failed: {result.stderr.strip()}")
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("FFmpeg did not create a non-empty contact sheet")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fps", type=float, default=1.0,
                        help="sample frames per second (default: 1)")
    parser.add_argument("--columns", type=int, default=3)
    parser.add_argument("--rows", type=int, default=3)
    args = parser.parse_args()
    try:
        result = create_contact_sheet(args.video, args.output, args.fps,
                                      args.columns, args.rows)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
