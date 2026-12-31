# PromptVideo-Auto

Generator video otomatis vertikal 9:16 berbasis Python, Edge TTS, SVG, Pillow, CairoSVG, dan FFmpeg.

## Fokus pengembangan saat ini: MP4 lokal

Untuk tahap ini aplikasi **hanya membuat MP4**. Tidak ada langkah upload atau publikasi ke YouTube. File hasil render disimpan di folder `output/` dan pada GitHub Actions tersedia sebagai artifact yang dapat diunduh.

## Pipeline produksi

1. Memilih topik dan naskah dialog Bimo–Jaka.
2. Menghasilkan audio tiap tokoh menggunakan Edge TTS bahasa Indonesia.
3. Mengumpulkan event `WordBoundary` untuk waktu kata yang lebih akurat.
4. Membuat timeline dialog, acting, pose, ekspresi, dan viseme.
5. Menyusun setiap karakter sebagai layer SVG.
6. Merender frame SVG menjadi JPEG bernomor untuk FFmpeg.
7. Menggabungkan frame, subtitle, suara tokoh, dan musik latar.
8. Menghasilkan MP4 H.264/AAC dengan `faststart`.

Renderer SVG menjadi jalur default. Renderer Pillow lama masih tersedia sebagai fallback darurat melalui `USE_SVG_CHARACTER_RENDERER=0`.

## Output default

- Resolusi: 1080 × 1920 (portrait 9:16).
- Video: 24 FPS.
- Animasi karakter: 12 frame per detik, lalu dikonversi FFmpeg ke FPS output.
- Durasi target: 30 detik; durasi aktual diperpanjang bila dialog TTS lebih panjang.
- Audio: dua suara Edge TTS, dengan musik latar lebih pelan.
- Subtitle: dibakar ke video.
- Codec: H.264 untuk video dan AAC untuk audio.
- File akhir: `output/YYYYMMDD-slotN-judul.mp4`.

## Menjalankan dari GitHub

1. Buka tab **Actions**.
2. Pilih workflow **PromptVideo Auto**.
3. Klik **Run workflow**, lalu pilih slot 1–4.
4. Tunggu job render selesai.
5. Buka hasil workflow dan unduh artifact `promptvideo-...`.
6. Ekstrak ZIP, lalu putar file MP4.

Artifact disimpan selama 14 hari. Workflow tidak mengunggah video ke YouTube.

## Menjalankan secara lokal

Persyaratan:
- Python 3.11
- FFmpeg dan FFprobe
- Dependensi Python dari `requirements.txt`

Jalankan:

```bash
python -m pip install -r requirements.txt
python generate.py
```

File MP4 akan muncul di folder `output/`. Edge TTS memerlukan koneksi internet saat membuat audio.

## Pengaturan environment

| Variabel | Default | Keterangan |
|---|---:|---|
| `VIDEO_WIDTH` | 1080 | Lebar video |
| `VIDEO_HEIGHT` | 1920 | Tinggi video |
| `VIDEO_FPS` | 24 | FPS video akhir |
| `ANIMATION_FPS` | 12 | FPS render karakter |
| `VIDEO_DURATION` | 30 | Durasi target dalam detik |
| `VIDEO_SLOT` | 1 | Materi slot 1–4 |
| `USE_SVG_CHARACTER_RENDERER` | 1 | Gunakan renderer karakter SVG |
| `TTS_VOICE_BIMO` | id-ID-ArdiNeural | Suara Bimo |
| `TTS_VOICE_JAKA` | id-ID-GadisNeural | Suara Jaka |

## Pengujian

Validasi otomatis menjalankan:
- Pemeriksaan sintaks seluruh modul.
- Unit test rig, pose, acting, facial animation, timeline, dan viseme.
- Pemeriksaan komposisi SVG karakter.
- Tes render SVG menjadi urutan JPEG bernomor yang siap diproses FFmpeg.
- Validasi MP4: stream H.264/AAC, resolusi, durasi minimum, dan selisih durasi audio-video (maksimal 1 detik bila FFprobe menyediakan durasi per stream).

Tes tidak memanggil layanan TTS dan tidak membuat MP4 final.

## Batasan yang masih dikembangkan

- Aset karakter SVG dan pemetaan sendi masih tahap awal; gerakan tangan/kaki belum setara animasi 2D profesional.
- Viseme memakai waktu kata dari Edge TTS dan pemetaan teks ke bentuk mulut; belum memakai forced alignment fonem akustik.
- Materi masih berasal dari daftar topik tetap di `generate.py`.
- Belum ada editor naskah, dashboard, atau pemilihan aset visual.
- Kualitas MP4 akhir tetap perlu diperiksa secara visual dan audio melalui hasil render nyata.

## Arah pengembangan berikutnya

1. Menjalankan render MP4 penuh pertama dan memeriksa sinkronisasi audio/subtitle secara visual serta auditori.
2. Memperhalus rig karakter, ekspresi wajah, gestur, dan shot kamera.
3. Menambah variasi visual, latar, transisi, dan efek suara.
4. Membuat sistem naskah/topik yang dapat dikendalikan.
5. Menambah pemeriksaan otomatis kualitas MP4 sebelum artifact disimpan.

Integrasi YouTube dipertahankan sebagai kode terpisah untuk kemungkinan penggunaan nanti, tetapi tidak dipanggil oleh workflow produksi saat ini.

### Character eye animation

Bimo and Jaka use deterministic periodic blinking in the SVG renderer. Blink timing is repeatable for identical timestamps (no random jitter), with a short smooth close/open cycle and a per-character phase offset. Pass `facial_state={"eye_open": 1.0}` to keep eyes open or `0.0` to force a closed-eye pose; values between 0 and 1 control eyelid openness.
