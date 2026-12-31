#!/usr/bin/env python3
"""Offline quality gate for experimental Nassaurus MP4 previews.

This gate validates container/stream integrity and decodability. It does not
claim to judge artistic quality; framing and animation still require review.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, capture_output=True)


def probe(path: Path) -> dict:
    result = run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ])
    return json.loads(result.stdout)


def validate(path: Path, *, width: int = 1080, height: int = 1920,
             fps: int = 30, min_duration: float = 1.0,
             allow_audio: bool = False) -> list[str]:
    errors: list[str] = []
    if not path.is_file() or path.stat().st_size == 0:
        return [f"missing or empty video: {path}"]

    try:
        metadata = probe(path)
    except (subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        return [f"ffprobe failed: {exc}"]

    streams = metadata.get("streams", [])
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    if len(videos) != 1:
        errors.append(f"expected exactly one video stream; found {len(videos)}")
    else:
        video = videos[0]
        if video.get("codec_name") != "h264":
            errors.append(f"expected h264; found {video.get('codec_name')}")
        if (video.get("width"), video.get("height")) != (width, height):
            errors.append(f"expected resolution {width}x{height}; found {video.get('width')}x{video.get('height')}")
        rate = video.get("avg_frame_rate") or video.get("r_frame_rate")
        try:
            numerator, denominator = (int(x) for x in rate.split("/"))
            actual_fps = numerator / denominator
            if abs(actual_fps - fps) > 0.01:
                errors.append(f"expected {fps} fps; found {actual_fps:g}")
        except (AttributeError, ValueError, ZeroDivisionError):
            errors.append(f"invalid frame rate: {rate}")

    if audios and not allow_audio:
        errors.append("audio stream present; silent preview policy requires no audio")
    if allow_audio and len(audios) > 1:
        errors.append(f"expected at most one audio stream; found {len(audios)}")

    try:
        duration = float(metadata.get("format", {}).get("duration", 0))
        if duration < min_duration:
            errors.append(f"duration {duration:.3f}s is below minimum {min_duration:.3f}s")
    except (TypeError, ValueError):
        errors.append("missing or invalid container duration")

    # Decode the entire file; catches truncated/corrupt frames missed by metadata.
    try:
        run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"])
    except subprocess.CalledProcessError as exc:
        errors.append(f"full decode failed: {exc.stderr.strip() or exc}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--min-duration", type=float, default=1.0)
    parser.add_argument("--allow-audio", action="store_true")
    args = parser.parse_args()

    errors = validate(
        args.video, width=args.width, height=args.height, fps=args.fps,
        min_duration=args.min_duration, allow_audio=args.allow_audio,
    )
    report = {"status": "FAIL" if errors else "PASS", "video": str(args.video),
              "errors": errors, "checks": ["stream-count", "h264", "resolution",
              "frame-rate", "audio-policy", "duration", "full-decode"]}
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
