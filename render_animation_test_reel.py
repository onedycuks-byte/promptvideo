"""Render a 25-second hybrid-style visual sample for Episode 1."""
from pathlib import Path
import subprocess
import tempfile

from character_frame_renderer import render_svg_frame_sequence
from mp4_validation import validate_mp4

FPS = 12
WIDTH = 1080
HEIGHT = 1920
DURATION = 25.0
TIMELINE = (
    (0.0, 5.0, "BIMO", "Dompetku kosong, Jak. Kalau dibuka, isinya cuma angin!"),
    (5.0, 10.0, "JAKA", "Kalau cuma mengeluh, kapan dompetmu berubah?"),
    (10.0, 15.0, "BIMO", "Aku sudah punya rencana besar. Tinggal mulai... besok!"),
    (15.0, 20.0, "JAKA", "Jangan tunggu besok. Satu langkah kecil, mulai hari ini."),
    (20.0, 25.0, "BIMO", "Miskin hari ini bukan berarti menyerah selamanya!"),
)
CAPTIONS = (
    "BIMO • DOMPET KOSONG, TAPI MASIH BISA BERCANDA",
    "JAKA • BERHENTI MENGELUH, MULAI BERGERAK",
    "BIMO • PUNYA RENCANA, TAPI SUKA MENUNDA",
    "JAKA • SATU LANGKAH KECIL HARI INI",
    "PENUTUP • MISKIN BOLEH, MENYERAH JANGAN!",
)


def main():
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "episode-01-miskin-boleh-menyerah-jangan.mp4"
    with tempfile.TemporaryDirectory(prefix="promptvideo-episode-01-") as temp:
        frames = Path(temp) / "frames"
        count = render_svg_frame_sequence(
            timeline=TIMELINE,
            title="MISKIN BOLEH, MENYERAH JANGAN!",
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
        min_duration=20,
    )
    print(f"Rendered {count} frames at {FPS} FPS: {output_path}")
    print(result)


if __name__ == "__main__":
    main()
