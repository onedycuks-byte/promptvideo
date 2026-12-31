import asyncio
import datetime as dt
import json
import math
import os
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import edge_tts
from tts_word_timing import normalize_word_boundaries
from mp4_validation import validate_mp4
from character_frame_renderer import render_svg_frame_sequence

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
    ("Kenapa Langit Biru?", "Cahaya matahari terdiri dari berbagai warna. Ketika memasuki atmosfer, molekul udara menyebarkan cahaya biru lebih kuat daripada cahaya merah. Cahaya biru yang tersebar ke berbagai arah itulah yang membuat langit tampak biru bagi mata kita.", ["Cahaya matahari punya banyak warna", "Udara menyebarkan cahaya biru", "Biru tersebar ke berbagai arah", "Itulah sebabnya langit tampak biru"]),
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


def draw_person(d, cx, head_y, shirt, shorts, pose, name, mouth_open=False, blink=False, motion=0.0, expression="neutral"): 
    """Draw a recurring big-head, small-body cartoon friend."""
    ink = (55, 43, 38)
    skin = (224, 164, 119)
    head_r = 116
    body_top = head_y + 104
    body_bottom = body_top + 205

    # Tiny, slightly oversized head and messy hair.
    d.ellipse((cx-head_r, head_y-head_r, cx+head_r, head_y+head_r),
              fill=skin, outline=ink, width=9)
    d.pieslice((cx-head_r-5, head_y-head_r-18, cx+head_r+5, head_y+35),
               180, 355, fill=(57, 43, 34))
    eye_top = head_y - (17 if expression == "surprised" else 8)
    eye_bottom = head_y + (24 if expression == "surprised" else 17)
    if blink:
        d.line((cx-49, head_y+5, cx-23, head_y+5), fill=ink, width=8)
        d.line((cx+23, head_y+5, cx+49, head_y+5), fill=ink, width=8)
    else:
        d.ellipse((cx-47, eye_top, cx-25, eye_bottom), fill=ink)
        d.ellipse((cx+25, eye_top, cx+47, eye_bottom), fill=ink)
    if expression == "curious":
        d.line((cx-57, head_y-30, cx-20, head_y-42), fill=ink, width=8)
        d.line((cx+20, head_y-42, cx+57, head_y-30), fill=ink, width=8)
    elif expression == "surprised":
        d.arc((cx-58, head_y-58, cx-17, head_y-22), 190, 350, fill=ink, width=8)
        d.arc((cx+17, head_y-58, cx+58, head_y-22), 190, 350, fill=ink, width=8)
    elif expression == "encouraging":
        d.arc((cx-58, head_y-34, cx-17, head_y-5), 190, 350, fill=ink, width=7)
        d.arc((cx+17, head_y-34, cx+58, head_y-5), 190, 350, fill=ink, width=7)
    elif expression == "concerned":
        d.line((cx-57, head_y-20, cx-20, head_y-35), fill=ink, width=8)
        d.line((cx+20, head_y-35, cx+57, head_y-20), fill=ink, width=8)
    if mouth_open:
        d.ellipse((cx-25, head_y+39, cx+25, head_y+78), fill=(105, 42, 43), outline=ink, width=5)
    elif expression == "surprised":
        d.ellipse((cx-19, head_y+43, cx+19, head_y+78), fill=(105, 42, 43), outline=ink, width=5)
    elif expression == "concerned":
        d.arc((cx-43, head_y+58, cx+43, head_y+105), 195, 345, fill=(120, 55, 48), width=7)
    elif expression == "encouraging":
        d.arc((cx-48, head_y+20, cx+48, head_y+94), 5, 175, fill=(120, 55, 48), width=9)
    else:
        d.arc((cx-43, head_y+28, cx+43, head_y+91), 8, 170, fill=(120, 55, 48), width=7)
    d.ellipse((cx-78, head_y+34, cx-48, head_y+55), fill=(235, 135, 123))
    d.ellipse((cx+48, head_y+34, cx+78, head_y+55), fill=(235, 135, 123))

    # Small, worn shirt with visible patches.
    d.rounded_rectangle((cx-76, body_top, cx+76, body_bottom),
                        radius=34, fill=shirt, outline=ink, width=8)
    d.polygon([(cx-75, body_top+155), (cx-20, body_top+145),
               (cx-12, body_top+178), (cx-66, body_top+190)],
              fill=(211, 190, 143), outline=ink)
    d.line((cx+18, body_top+38, cx+47, body_top+75), fill=(235, 225, 190), width=7)

    # Short legs and mismatched sandals.
    d.line((cx-38, body_bottom-2, cx-48, body_bottom+93), fill=(65, 54, 47), width=22)
    d.line((cx+38, body_bottom-2, cx+50, body_bottom+93), fill=(65, 54, 47), width=22)
    d.line((cx-48, body_bottom+92, cx-77, body_bottom+98), fill=(120, 75, 48), width=17)
    d.line((cx+50, body_bottom+92, cx+80, body_bottom+98), fill=(120, 75, 48), width=17)

    # Arms change pose from scene to scene.
    arm_y = body_top + 55 + int(9 * motion)
    hand_bob = int(24 * motion)
    if pose % 4 == 0:  # explaining
        d.line((cx-65, arm_y, cx-135, arm_y-55-hand_bob), fill=skin, width=27)
        d.line((cx+65, arm_y, cx+120, arm_y+65+hand_bob), fill=skin, width=27)
    elif pose % 4 == 1:  # thinking
        d.line((cx-65, arm_y, cx-112, arm_y+80+hand_bob), fill=skin, width=27)
        d.line((cx+65, arm_y, cx+90, head_y+48+hand_bob), fill=skin, width=27)
    elif pose % 4 == 2:  # encouraging
        d.line((cx-65, arm_y, cx-130, arm_y-65-hand_bob), fill=skin, width=27)
        d.line((cx+65, arm_y, cx+135, arm_y-70+hand_bob), fill=skin, width=27)
    else:  # listening
        d.line((cx-65, arm_y, cx-105, arm_y+80), fill=skin, width=27)
        d.line((cx+65, arm_y, cx+115, arm_y+80), fill=skin, width=27)

    d.text((cx, body_bottom+125), name, font=font(27, True), fill=(65, 68, 65), anchor="mm")


def draw_scene(index, title, caption, speaker=None, mouth_open=False, frame_no=0, turn_index=-1):
    color = PALETTES[index % len(PALETTES)]
    im = Image.new("RGB", (W, H), (241, 247, 244))
    d = ImageDraw.Draw(im)

    # Header and title card.
    d.rectangle((0, 0, W, 440), fill=color)
    d.ellipse((W - 360, -180, W + 120, 300), fill=tuple(min(255, v + 22) for v in color))
    d.text((72, 70), "DUA SAHABAT • CERITA MOTIVASI", font=font(31, True), fill="white")
    title_font = font(65, True)
    title_lines = wrap_text(d, title, title_font, W - 150)
    title_y = 170
    for line in title_lines[:2]:
        d.text((72, title_y), line, font=title_font, fill="white")
        title_y += 83

    # Recurring duo: Bimo (green) and Jaka (ochre), with small bodies and large heads.
    d.ellipse((90, 625, W-90, 1450), fill=(226, 235, 228))
    d.ellipse((145, 1260, W-145, 1455), fill=(211, 224, 214))
    blink = (frame_no % 83) in (0, 1)
    phase = math.sin(frame_no * 0.34)
    bimo_motion = phase if speaker == "BIMO" else phase * 0.28
    jaka_motion = phase if speaker == "JAKA" else phase * 0.28
    bimo_bob = int((5 if speaker == "BIMO" else 2) * math.sin(frame_no * 0.22))
    jaka_bob = int((5 if speaker == "JAKA" else 2) * math.sin(frame_no * 0.22 + 1.2))
    expressions = {0: "curious", 1: "concerned", 2: "surprised", 3: "encouraging"}
    active_expression = expressions.get(turn_index, "neutral")
    bimo_expression = active_expression if turn_index in (0, 2) else ("concerned" if speaker == "JAKA" else "neutral")
    jaka_expression = active_expression if turn_index in (1, 3) else ("encouraging" if speaker == "BIMO" else "neutral")
    draw_person(d, W//2-190, 900 + bimo_bob, (73, 119, 91), (92, 77, 61), index, "BIMO",
                mouth_open=(speaker == "BIMO" and mouth_open), blink=blink, motion=bimo_motion, expression=bimo_expression)
    draw_person(d, W//2+190, 900 + jaka_bob, (190, 139, 65), (83, 76, 68), index+1, "JAKA",
                mouth_open=(speaker == "JAKA" and mouth_open), blink=(frame_no % 97) in (0, 1), motion=jaka_motion, expression=jaka_expression)

    # Caption panel.
    panel = (58, 1510, W - 58, 1810)
    d.rounded_rectangle(panel, radius=42, fill="white", outline=color, width=8)
    caption_font = font(51, True)
    lines = wrap_text(d, caption, caption_font, W - 190)
    line_height = 68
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



def srt_timestamp(seconds):
    milliseconds = int(round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3600000)
    minutes, milliseconds = divmod(milliseconds, 60000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


async def save_tts_segment_with_boundaries(text, voice, output_path):
    """Save one Edge TTS segment and collect its real word-boundary events."""
    communicate = edge_tts.Communicate(text, voice=voice, rate="+0%", volume="+0%")
    boundaries = []
    with open(output_path, "wb") as audio_file:
        async for message in communicate.stream():
            if message.get("type") == "audio":
                audio_file.write(message["data"])
            elif message.get("type") == "WordBoundary":
                boundaries.append(message)
    return boundaries


async def make_dialogue(title, narration, captions, output_path):
    bimo_voice = os.getenv("TTS_VOICE_BIMO", os.getenv("TTS_VOICE", "id-ID-ArdiNeural"))
    jaka_voice = os.getenv("TTS_VOICE_JAKA", "id-ID-GadisNeural")
    turns = [
        ("BIMO", f"Jaka, aku ingin belajar tentang {title.lower()}. Tapi kadang aku bingung harus mulai dari mana.", bimo_voice),
        ("JAKA", narration, jaka_voice),
        ("BIMO", "Oh, jadi aku tidak harus menunggu semuanya sempurna untuk mulai bertindak?", bimo_voice),
        ("JAKA", f"Betul, Bimo. {captions[-1]}. Ayo kita mulai dari sekarang!", jaka_voice),
    ]
    concat_path = WORK / "dialogue.txt"
    subtitle_path = WORK / "subtitles.srt"
    timeline = []
    word_timeline = []
    cursor = 0.0
    with concat_path.open("w", encoding="utf-8") as concat:
        for index, (speaker, text, voice) in enumerate(turns, start=1):
            segment = WORK / f"dialogue_{index}.mp3"
            boundaries = await save_tts_segment_with_boundaries(text, voice, segment)
            segment_duration = probe_duration(segment)
            concat.write(f"file '{segment.resolve()}'\n")
            timeline.append((cursor, cursor + segment_duration, speaker, text))
            word_timeline.extend(normalize_word_boundaries(
                boundaries, segment_duration, timeline_start=cursor, speaker=speaker
            ))
            cursor += segment_duration
    with subtitle_path.open("w", encoding="utf-8") as srt:
        for index, (start, end, speaker, text) in enumerate(timeline, start=1):
            srt.write(f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n{speaker}: {text}\n\n")
    word_timing_path = WORK / "word_timing.json"
    with word_timing_path.open("w", encoding="utf-8") as timing_file:
        json.dump(word_timeline, timing_file, ensure_ascii=False, indent=2)

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-c:a", "libmp3lame", "-q:a", "3", str(output_path),
    ], check=True)
    return cursor, subtitle_path, bimo_voice, jaka_voice, timeline, word_timing_path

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
    topic_index = int(os.getenv("VIDEO_TOPIC_INDEX", str((now.timetuple().tm_yday + slot) % len(TOPICS)))) % len(TOPICS)
    title, narration, captions = TOPICS[topic_index]

    dialogue_path = WORK / "dialogue.mp3"
    dialogue_duration, subtitle_path, bimo_voice, jaka_voice, timeline, word_timing_path = await make_dialogue(
        title, narration, captions, dialogue_path
    )
    duration = max(TARGET_DURATION, math.ceil(dialogue_duration + 2))
    scene_duration = duration / SCENE_COUNT

    # Render the actual SVG character compositor frame-by-frame. The legacy
    # Pillow renderer remains available only as an explicit emergency fallback.
    animation_fps = int(os.getenv("ANIMATION_FPS", str(FPS)))
    use_svg_renderer = os.getenv("USE_SVG_CHARACTER_RENDERER", "1").strip().lower() not in ("0", "false", "no")
    with word_timing_path.open("r", encoding="utf-8") as timing_file:
        word_timeline = json.load(timing_file)

    frame_count = int(math.ceil(duration * animation_fps))
    if use_svg_renderer:
        frame_count = render_svg_frame_sequence(
            timeline=timeline,
            title=title,
            captions=captions,
            duration=duration,
            output_dir=FRAMES,
            fps=animation_fps,
            width=W,
            height=H,
            word_timeline=word_timeline,
        )
        print(f"Rendered {frame_count} SVG-composited frames", flush=True)
    else:
        for frame_no in range(frame_count):
            t = frame_no / animation_fps
            scene_index = min(SCENE_COUNT - 1, int(t / scene_duration))
            active_turn = next((i for i, (start, finish, _, _) in enumerate(timeline) if start <= t < finish), -1)
            speaker = timeline[active_turn][2] if active_turn >= 0 else None
            mouth_open = speaker is not None and math.sin(2 * math.pi * 4.2 * t) > -0.15
            draw_scene(scene_index, title, captions[scene_index], speaker, mouth_open, frame_no, active_turn)
            with Image.open(FRAMES / f"scene{scene_index + 1}.jpg") as scene_image:
                scene_image.save(FRAMES / f"frame_{frame_no:06d}.jpg", quality=82, optimize=True)
            if frame_no % animation_fps == 0:
                print(f"Rendered {frame_no + 1}/{frame_count} frames ({t:.1f}s)", flush=True)

    visual_path = WORK / "visual.mp4"
    # Dialogue subtitles are kept as an SRT sidecar in work/ for editing.
    # The SVG compositor already draws the designed on-screen caption panel;
    # burning the full SRT here duplicates it and can cover the characters.
    # Camera framing and transitions are authored per-frame by scene_director;
    # do not add a second global zoom that fights the planned virtual camera.
    video_filter = f"scale={W}:{H},format=yuv420p"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(animation_fps), "-i", str(FRAMES / "frame_%06d.jpg"),
        "-t", str(duration), "-r", str(FPS), "-vf", video_filter,
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-movflags", "+faststart",
        str(visual_path),
    ], check=True)

    # Copyright-conscious default: no generated music bed or third-party soundtrack.
    # Keep the two-speaker dialogue as the sole audio stream.
    date = now.strftime("%Y%m%d")
    safe_title = "-".join("".join(ch.lower() if ch.isalnum() else " " for ch in title).split())
    output_path = OUT / f"{date}-slot{slot + 1}-{safe_title}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(visual_path), "-i", str(dialogue_path),
        "-map", "0:v:0", "-map", "1:a:0", "-af", "apad",
        "-t", str(duration), "-c:v", "copy", "-c:a", "aac",
        "-b:a", "160k", "-movflags", "+faststart", str(output_path),
    ], check=True)

    mp4_info = validate_mp4(
        output_path,
        expected_width=W,
        expected_height=H,
        min_duration=max(1.0, dialogue_duration * 0.95),
    )
    print(
        f"MP4 validation: {mp4_info['width']}x{mp4_info['height']} | "
        f"{mp4_info['duration']:.2f}s | H.264/AAC"
    )
    print(f"Created: {output_path}")
    print(f"Topic: {title} | Bimo: {bimo_voice} | Jaka: {jaka_voice}")
    print(f"Resolution: {W}x{H} | FPS: {FPS} | Duration: {duration}s")
    print(f"Dialogue duration: {dialogue_duration:.2f}s | Subtitles: {subtitle_path}")
    print(f"Word timing metadata: {word_timing_path}")


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    asyncio.run(main())

# Preview renderer keeps animation frames at the final output FPS.
