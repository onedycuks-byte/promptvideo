import asyncio
import datetime as dt
import math
import os
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import edge_tts

# Render settings can be overridden with environment variables.
W = int(os.getenv("VIDEO_WIDTH", "1080"))
H = int(os.getenv("VIDEO_HEIGHT", "1920"))
FPS = int(os.getenv("VIDEO_FPS", "24"))
TARGET_DURATION = max(20, int(os.getenv("VIDEO_DURATION", "30")))
SCENE_COUNT = 4
OUT = Path("output")
WORK = Path("work")
FRAMES = WORK / "scenes"
OUT.mkdir(exist_ok=True)
FRAMES.mkdir(parents=True, exist_ok=True)

TOPICS = [
    ("Jangan Menunda", "Kebiasaan menunda membuat pekerjaan terasa semakin berat. Mulailah dari langkah kecil hari ini. Lima menit tindakan lebih baik daripada rencana besar yang tidak pernah dimulai.", ["Jangan menunda", "Mulai dari hal kecil", "Lakukan sekarang", "Sedikit demi sedikit"]),
    ("Berani Mengakui Salah", "Setiap orang pernah melakukan kesalahan. Orang yang hebat bukan yang selalu benar, tetapi yang berani mengakui kesalahan, meminta maaf, dan memperbaiki tindakannya.", ["Semua bisa salah", "Akui dengan jujur", "Berani meminta maaf", "Perbaiki tindakan"]),
    ("Manfaat Membaca", "Membaca menambah pengetahuan dan melatih cara berpikir. Tidak harus langsung satu buku. Luangkan sepuluh menit setiap hari untuk membaca sesuatu yang bermanfaat.", ["Membaca itu penting", "Pengetahuan bertambah", "Mulai sepuluh menit", "Biasakan setiap hari"]),
    ("Jaga Kebersihan", "Lingkungan bersih membuat kita lebih nyaman dan sehat. Biasakan membuang sampah pada tempatnya, merapikan barang, dan menjaga kebersihan mulai dari rumah sendiri.", ["Lingkungan bersih", "Hidup lebih nyaman", "Buang sampah di tempatnya", "Mulai dari rumah"]),
    ("Dengarkan Sebelum Menjawab", "Saat orang lain berbicara, dengarkan sampai selesai. Jangan terburu-buru memotong. Mendengarkan dengan baik membantu kita memahami masalah dan menghargai sesama.", ["Dengarkan dahulu", "Jangan memotong", "Pahami maksudnya", "Hargai sesama"]),
    ("Hemat Air", "Air bersih sangat berharga. Matikan keran ketika tidak digunakan, gunakan air secukupnya, dan perbaiki kebocoran. Kebiasaan sederhana membantu menjaga persediaan air.", ["Air sangat berharga", "Gunakan secukupnya", "Matikan keran", "Jaga persediaannya"]),
    ("Berterima Kasih", "Ucapan terima kasih terlihat sederhana, tetapi membuat orang merasa dihargai. Biasakan mengucapkannya ketika menerima bantuan, perhatian, atau kebaikan dari siapa pun.", ["Jangan lupa berterima kasih", "Hargai kebaikan orang", "Ucapkan dengan tulus", "Sebarkan kebiasaan baik"]),
    ("Disiplin Waktu", "Waktu yang sudah berlalu tidak bisa diulang. Buat jadwal sederhana, dahulukan hal penting, dan usahakan datang tepat waktu. Disiplin dimulai dari kebiasaan kecil.", ["Waktu sangat berharga", "Buat jadwal sederhana", "Dahulukan yang penting", "Biasakan tepat waktu"]),
    ("Jangan Mengejek", "Setiap orang memiliki kelebihan dan kekurangan. Jangan menjadikan kekurangan orang lain sebagai bahan ejekan. Kata-kata yang baik bisa menguatkan, sedangkan ejekan bisa melukai.", ["Setiap orang berbeda", "Jangan mengejek", "Pilih kata yang baik", "Jaga perasaan sesama"]),
    ("Rajin Menabung", "Menabung mengajarkan kita mengatur uang. Sisihkan sedikit dari uang yang dimiliki sebelum membeli sesuatu. Jumlah kecil yang dikumpulkan rutin dapat menjadi bekal di kemudian hari.", ["Belajar mengatur uang", "Sisihkan sedikit", "Lakukan dengan rutin", "Siapkan masa depan"]),
    ("Berani Bertanya", "Tidak memahami sesuatu bukanlah hal memalukan. Bertanyalah dengan sopan ketika bingung. Pertanyaan yang baik membantu kita belajar dan mencegah kesalahpahaman.", ["Tidak tahu itu wajar", "Jangan malu bertanya", "Bertanya dengan sopan", "Terus belajar"]),
    ("Tolong-Menolong", "Membantu tidak harus dengan sesuatu yang besar. Menawarkan bantuan, berbagi ilmu, atau mendengarkan teman juga berarti. Kebaikan kecil dapat membuat hari seseorang lebih baik.", ["Bantu sesama", "Tak harus besar", "Berbagi dan mendengarkan", "Mulai dari hal kecil"]),
]

PALETTES = [(31, 112, 94), (42, 103, 145), (133, 91, 157), (190, 119, 48)]


def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, selected_font, max_width):
    lines, line = [], ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=selected_font)[2] <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def draw_scene(index, title, caption):
    color = PALETTES[index % len(PALETTES)]
    im = Image.new("RGB", (W, H), (241, 247, 244))
    d = ImageDraw.Draw(im)

    # Header and title card.
    d.rectangle((0, 0, W, 470), fill=color)
    d.ellipse((W - 360, -180, W + 120, 300), fill=tuple(min(255, v + 22) for v in color))
    d.text((72, 82), "PENGETAHUAN SEDERHANA", font=font(34, True), fill="white")
    title_font = font(66, True)
    title_lines = wrap_text(d, title, title_font, W - 150)
    title_y = 190
    for line in title_lines[:2]:
        d.text((72, title_y), line, font=title_font, fill="white")
        title_y += 86

    # Friendly illustrated character.
    cx, cy = W // 2, 900
    d.ellipse((cx - 190, cy - 220, cx + 190, cy + 160), fill=(245, 190, 145), outline=(70, 55, 48), width=10)
    d.pieslice((cx - 200, cy - 245, cx + 200, cy + 130), 180, 360, fill=(55, 43, 35))
    d.ellipse((cx - 78, cy - 40, cx - 40, cy - 2), fill=(35, 35, 35))
    d.ellipse((cx + 40, cy - 40, cx + 78, cy - 2), fill=(35, 35, 35))
    d.arc((cx - 65, cy + 18, cx + 65, cy + 115), 10, 170, fill=(120, 55, 48), width=9)
    d.rounded_rectangle((cx - 245, cy + 145, cx + 245, cy + 600), radius=120, fill=color, outline=(50, 55, 55), width=9)
    d.line((cx - 190, cy + 245, cx - 330, cy + 390), fill=(245, 190, 145), width=55)
    d.line((cx + 190, cy + 245, cx + 330, cy + 390), fill=(245, 190, 145), width=55)

    # Caption panel.
    panel = (58, 1510, W - 58, 1810)
    d.rounded_rectangle(panel, radius=42, fill="white", outline=color, width=8)
    caption_font = font(58, True)
    lines = wrap_text(d, caption, caption_font, W - 190)
    line_height = 78
    y = panel[1] + (panel[3] - panel[1] - min(len(lines), 3) * line_height) // 2
    for line in lines[:3]:
        box = d.textbbox((0, 0), line, font=caption_font)
        x = (W - (box[2] - box[0])) // 2
        d.text((x, y), line, font=caption_font, fill=(25, 45, 40))
        y += line_height

    d.text((70, 1850), "Belajar  •  Bertumbuh  •  Berbuat baik", font=font(28), fill=(75, 90, 85))
    im.save(FRAMES / f"scene{index + 1}.jpg", quality=94, optimize=True)


def probe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def make_music(path, duration):
    rate = 44100
    notes = [261.63, 329.63, 392.00, 329.63]
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        chunk = bytearray()
        for sample_index in range(int(rate * duration)):
            t = sample_index / rate
            freq = notes[int(t / 2.5) % len(notes)]
            fade_in = min(1.0, t * 2)
            fade_out = min(1.0, max(0.0, (duration - t) * 2))
            sample = int(1250 * fade_in * fade_out * math.sin(2 * math.pi * freq * t))
            chunk.extend(sample.to_bytes(2, "little", signed=True))
            if len(chunk) >= 65536:
                wav.writeframesraw(chunk)
                chunk.clear()
        if chunk:
            wav.writeframesraw(chunk)


async def main():
    now = dt.datetime.now(dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=7)))
    slot = (int(os.getenv("VIDEO_SLOT", "1")) - 1) % 4
    topic_index = (now.timetuple().tm_yday + slot) % len(TOPICS)
    title, narration, captions = TOPICS[topic_index]

    voice = os.getenv("TTS_VOICE", "id-ID-ArdiNeural")
    narration_path = WORK / "narration.mp3"
    await edge_tts.Communicate(narration, voice=voice, rate="+0%", volume="+0%").save(str(narration_path))

    # Never cut off the narration: extend the video when speech is longer than target.
    narration_duration = probe_duration(narration_path)
    duration = max(TARGET_DURATION, math.ceil(narration_duration + 2))
    scene_duration = duration / SCENE_COUNT

    for index, caption in enumerate(captions):
        draw_scene(index, title, caption)

    concat_file = WORK / "scenes.txt"
    with concat_file.open("w", encoding="utf-8") as handle:
        for index in range(SCENE_COUNT):
            handle.write(f"file '{(FRAMES / f'scene{index + 1}.jpg').resolve()}'\n")
            handle.write(f"duration {scene_duration:.3f}\n")
        handle.write(f"file '{(FRAMES / f'scene{SCENE_COUNT}.jpg').resolve()}'\n")

    visual_path = WORK / "visual.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-t", str(duration), "-r", str(FPS), "-vf", f"scale={W}:{H},format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-movflags", "+faststart",
        str(visual_path),
    ], check=True)

    music_path = WORK / "music.wav"
    make_music(music_path, duration)
    date = now.strftime("%Y%m%d")
    safe_title = title.lower().replace(" ", "-")
    output_path = OUT / f"{date}-slot{slot + 1}-{safe_title}.mp4"

    subprocess.run([
        "ffmpeg", "-y", "-i", str(visual_path), "-i", str(narration_path), "-i", str(music_path),
        "-filter_complex", f"[1:a]volume=1.0,apad=pad_dur={duration}[voice];[2:a]volume=0.12[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2[audio]",
        "-map", "0:v:0", "-map", "[audio]", "-t", str(duration),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        str(output_path),
    ], check=True)

    print(f"Created: {output_path}")
    print(f"Topic: {title} | Voice: {voice}")
    print(f"Resolution: {W}x{H} | FPS: {FPS} | Duration: {duration}s")
    print(f"Narration duration: {narration_duration:.2f}s")


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    asyncio.run(main())
