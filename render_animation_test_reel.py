"""Render a silent visual test reel for PromptVideo character animation."""
from pathlib import Path
import subprocess
import tempfile

from character_frame_renderer import render_svg_frame_sequence
from mp4_validation import validate_mp4

FPS = 12
WIDTH = 720
HEIGHT = 1280
DURATION = 12.0
TIMELINE = (
    (0.0, 2.8, "BIMO", "Mulailah dari langkah kecil. Jangan menunggu sempurna."),
    (2.8, 5.6, "JAKA", "Apa kita mulai sekarang? Aku siap!"),
    (5.6, 8.4, "BIMO", "Ayo berjalan bersama, satu langkah dulu."),
    (8.4, 11.2, "JAKA", "Haha, ternyata lebih mudah kalau bersama!"),
)
CAPTIONS = (
    "SHOT 1 • TWO SHOT + GESTUR MENJELASKAN",
    "SHOT 2 • CLOSE-UP + TELAPAK BERTANYA",
    "SHOT 3 • REACTION + SIKLUS JALAN",
    "SHOT 4 • TWO SHOT + REAKSI BERSAMA",
)


def main():
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "promptvideo-animation-test-reel.mp4"
    with tempfile.TemporaryDirectory(prefix="promptvideo-reel-") as temp:
        frames = Path(temp) / "frames"
        count = render_svg_frame_sequence(
            timeline=TIMELINE,
            title="UJI ANIMASI KARAKTER",
            captions=CAPTIONS,
            duration=DURATION,
            output_dir=frames,
            fps=FPS,
            width=WIDTH,
            height=HEIGHT,
        )
        pattern = str(frames / "frame_%06d.jpg")
        command = [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", str(DURATION), "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-c:a", "aac",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output_path),
        ]
        subprocess.run(command, check=True)
    result = validate_mp4(
        output_path, expected_width=WIDTH, expected_height=HEIGHT,
        min_duration=10,
    )
    print(f"Rendered {count} frames at {FPS} FPS: {output_path}")
    print(result)


if __name__ == "__main__":
    main()
