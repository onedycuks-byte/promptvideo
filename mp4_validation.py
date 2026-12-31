"""Structural validation for finished MP4 files before artifact delivery."""
import argparse
import json
import subprocess
from pathlib import Path


def inspect_mp4(path):
    """Return ffprobe metadata or raise a clear error for invalid media."""
    media_path = Path(path)
    if not media_path.is_file() or media_path.stat().st_size == 0:
        raise ValueError(f"MP4 file is missing or empty: {media_path}")

    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_streams", "-show_format",
            "-of", "json", str(media_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        metadata = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError("ffprobe returned invalid JSON") from exc

    streams = metadata.get("streams", [])
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio_streams = [item for item in streams if item.get("codec_type") == "audio"]
    if video is None:
        raise ValueError("MP4 has no video stream")
    if not audio_streams:
        raise ValueError("MP4 has no audio stream")
    if len(audio_streams) != 1:
        raise ValueError(
            f"expected exactly one audio stream (dialogue only), found {len(audio_streams)}"
        )
    audio = audio_streams[0]
    if video.get("codec_name") != "h264":
        raise ValueError(f"expected H.264 video, got {video.get('codec_name')}")
    if audio.get("codec_name") != "aac":
        raise ValueError(f"expected AAC audio, got {audio.get('codec_name')}")

    try:
        duration = float(metadata["format"]["duration"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("MP4 duration is missing or invalid") from exc
    if duration <= 0:
        raise ValueError("MP4 duration must be positive")

    def stream_duration(stream):
        try:
            value = float(stream["duration"])
        except (KeyError, TypeError, ValueError):
            return None
        return value if value > 0 else None

    video_duration = stream_duration(video)
    audio_duration = stream_duration(audio)
    av_drift = (
        abs(video_duration - audio_duration)
        if video_duration is not None and audio_duration is not None
        else None
    )

    return {
        "path": str(media_path),
        "size_bytes": media_path.stat().st_size,
        "duration": duration,
        "video_duration": video_duration,
        "audio_duration": audio_duration,
        "av_drift": av_drift,
        "width": int(video["width"]),
        "height": int(video["height"]),
        "video_codec": video["codec_name"],
        "audio_codec": audio["codec_name"],
    }


def validate_mp4(
    path, expected_width=None, expected_height=None, min_duration=1.0,
    max_av_drift=1.0,
):
    """Validate codecs, streams, dimensions, duration, and A/V synchronization."""
    details = inspect_mp4(path)
    if expected_width is not None and details["width"] != expected_width:
        raise ValueError(
            f"expected width {expected_width}, got {details['width']}"
        )
    if expected_height is not None and details["height"] != expected_height:
        raise ValueError(
            f"expected height {expected_height}, got {details['height']}"
        )
    if details["duration"] < min_duration:
        raise ValueError(
            f"video is too short: {details['duration']:.2f}s < {min_duration:.2f}s"
        )
    if max_av_drift < 0:
        raise ValueError("max_av_drift must be non-negative")
    drift = details["av_drift"]
    if drift is not None and drift > max_av_drift:
        raise ValueError(
            f"audio/video duration mismatch: {drift:.2f}s > {max_av_drift:.2f}s"
        )
    return details


def main():
    parser = argparse.ArgumentParser(description="Validate rendered MP4 output.")
    parser.add_argument("files", nargs="+", help="MP4 files to inspect")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--min-duration", type=float, default=1.0)
    parser.add_argument("--max-av-drift", type=float, default=1.0)
    args = parser.parse_args()

    failed = False
    for filename in args.files:
        try:
            info = validate_mp4(
                filename,
                expected_width=args.width,
                expected_height=args.height,
                min_duration=args.min_duration,
                max_av_drift=args.max_av_drift,
            )
            print(
                f"OK: {info['path']} | {info['width']}x{info['height']} | "
                f"{info['duration']:.2f}s | H.264/AAC | A/V drift: "
                f"{info['av_drift'] if info['av_drift'] is not None else 'not reported'} | "
                f"{info['size_bytes']} bytes"
            )
        except (ValueError, subprocess.CalledProcessError, OSError) as exc:
            failed = True
            print(f"INVALID: {filename}: {exc}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
