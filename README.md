# PromptVideo-Auto

Generator video vertikal otomatis berbasis Python, Edge TTS, Pillow, dan FFmpeg.

## Mesin render saat ini
- Output default 1080x1920 (9:16), 24 FPS.
- Durasi target 30 detik; video otomatis diperpanjang bila narasi lebih panjang agar ucapan tidak terpotong.
- Empat scene ilustrasi 2D dengan dua sahabat kartun berulang (kepala besar, tubuh kecil), pakaian lusuh, variasi pose, judul, dan caption.
- Gerak kamera halus (zoom perlahan) agar scene tidak terasa seperti slideshow yang benar-benar diam.
- Dialog empat giliran antara Bimo dan Jaka, dengan dua suara Edge TTS berbeda (Bimo: `id-ID-ArdiNeural`, Jaka: `id-ID-GadisNeural`).
- Subtitle dialog otomatis dibuat dan dibakar ke dalam video mengikuti durasi tiap giliran bicara.
- Musik latar sintetis dengan volume lebih rendah dari narasi.
- MP4 memakai H.264, AAC, dan `faststart` agar lebih mudah diputar/diunggah.
- Artifact GitHub Actions disimpan selama 7 hari.

## Jadwal otomatis
Workflow dijadwalkan pukul 06.00, 12.00, 16.00, dan 19.00 WIB.
GitHub Actions memakai UTC; waktu mulai aktual dapat sedikit terlambat.

## Menjalankan manual
1. Buka tab **Actions** → **PromptVideo Auto** → **Run workflow**.
2. Pilih slot 1 sampai 4.
3. Setelah selesai, unduh artifact `promptvideo-...`.

## Pengaturan melalui environment
| Variabel | Default | Keterangan |
|---|---:|---|
| `VIDEO_WIDTH` | 1080 | Lebar video |
| `VIDEO_HEIGHT` | 1920 | Tinggi video |
| `VIDEO_FPS` | 24 | Frame per detik |
| `VIDEO_DURATION` | 30 | Durasi target dalam detik |
| `VIDEO_SLOT` | 1 | Pilihan materi slot 1–4 |
| `TTS_VOICE` | id-ID-ArdiNeural | Suara cadangan Edge TTS untuk Bimo |\n| `TTS_VOICE_BIMO` | id-ID-ArdiNeural | Suara tokoh Bimo |\n| `TTS_VOICE_JAKA` | id-ID-GadisNeural | Suara tokoh Jaka |

## Integrasi YouTube
Upload masih menggunakan secret `YOUTUBE_OAUTH_JSON`. Jika konfigurasi OAuth tidak valid, langkah upload dilaporkan gagal tetapi artifact MP4 tetap disimpan untuk diunduh dan diperiksa. Status unggahan saat ini masih private untuk pengujian.

## Batasan yang diketahui
- Dialog dan subtitle sudah sinkron berdasarkan durasi audio; gerak tubuh/lipsync per frame belum tersedia.
- Materi masih berasal dari daftar topik tetap di `generate.py`.
- Belum ada dashboard, penyimpanan permanen, Facebook Page, atau TikTok.
- Edge TTS memerlukan koneksi internet saat render.

## Pengembangan berikutnya
1. Uji kualitas output 1080x1920 dan sinkronisasi audio.
2. Bangun aset karakter tetap dan sistem pose/ekspresi.
3. Tambahkan generator naskah dialog dua tokoh.
4. Tambahkan gerakan, subtitle, efek suara, dan transisi.
5. Perkuat publikasi dan penyimpanan video.


## Sistem animasi karakter (pengembangan)

- Modul baru `character_animation.py` menghitung state animasi Bimo dan Jaka secara terpisah dari proses gambar/video.
- Setiap giliran dialog menentukan ekspresi dan pose dasar: penasaran, menjelaskan, bereaksi, dan memberi semangat.
- State juga menyediakan isyarat gerak badan, gestur, arah kepala, kedipan, dan mulut untuk karakter yang sedang berbicara.
- Pengujian unit berjalan tanpa membuat audio, gambar, atau MP4. Workflow validasi kode saat ini sengaja tidak menjalankan proses render sampai tahap pengembangan animasi siap.
- Sinkronisasi mulut masih berupa gerak ritmis berdasarkan waktu dialog, bukan lipsync fonem.


## Character Rig Blueprint

- `character_rig.py` mendefinisikan kerangka karakter 2D berbasis bagian terpisah: kepala, badan, lengan atas/bawah, paha, betis, alis, dan mulut.
- Bimo dan Jaka memakai struktur rig yang sama, tetapi palet pakaian berbeda agar identitas visual konsisten.
- Library pose awal: idle, questioning, explaining, listening, encouraging, dan walking.
- Pose menggunakan keyframe sudut sendi yang dapat diinterpolasi dan di-loop.
- Preset ekspresi mencakup neutral, curious, concerned, surprised, encouraging, sad, dan happy.
- Semua ini masih berupa blueprint data dan fungsi matematika; belum dihubungkan ke renderer dan tidak menghasilkan gambar atau video.


## Character Asset Manifest

- `character_assets.py` menetapkan daftar layer PNG transparan yang dibutuhkan untuk Bimo dan Jaka, termasuk urutan gambar dari belakang ke depan.
- Setiap layer memiliki titik pivot dan nama anchor untuk penyambungan ke rig.
- Kepala, mata, alis, mulut, rambut, badan, lengan, kaki, dan sandal direncanakan sebagai layer terpisah.
- Folder aset dipisahkan per karakter; warna baju Bimo dan Jaka dikunci melalui palet masing-masing.
- Manifest divalidasi otomatis. File PNG final belum dibuat dan renderer belum diubah.


## SVG Character Asset Builder

- `build_character_assets.py` membangun setiap bagian karakter menjadi file SVG transparan berukuran 1000×1000.
- Layer dibuat terpisah sehingga mata, alis, mulut, kepala, badan, lengan, kaki, dan sandal dapat diolah secara independen.
- Bimo dan Jaka menggunakan bentuk dasar konsisten, tetapi warna baju mengikuti palet karakter masing-masing.
- Jalankan `python build_character_assets.py --character all` untuk membuat aset di `assets/characters/bimo` dan `assets/characters/jaka`.
- Pengujian memeriksa struktur SVG tanpa membuat video. Aset belum dihubungkan ke renderer utama.


## Character Composer

- `character_composer.py` menyusun transformasi setiap bagian tubuh berdasarkan hierarki parent-child dari Character Rig.
- Mendukung pose `idle`, `questioning`, `explaining`, `listening`, `encouraging`, dan `walking`.
- Mendukung ekspresi wajah terpisah: `neutral`, `curious`, `concerned`, `surprised`, `encouraging`, `sad`, dan `happy`.
- Hasilnya berupa data komposisi: urutan layer, pivot, palet, serta transformasi SVG untuk tiap bagian.
- Modul ini belum menggabungkan aset menjadi gambar final dan belum terhubung ke proses render video.


## Dialogue Timeline Engine

- `timeline_engine.py` memvalidasi urutan giliran dialog, rentang waktu, nama pembicara, dan teks.
- Fungsi `frame_at()` menggabungkan state animasi Bimo/Jaka dengan Character Composer pada timestamp dan FPS tertentu.
- Hasilnya menyediakan state bicara, ekspresi, pose, serta transformasi setiap bagian tubuh untuk kedua karakter.
- Modul ini hanya menghasilkan data timeline; tidak membuat gambar, audio, atau video.
- Pengujian otomatis mencakup validasi dialog, pergantian pembicara, jeda, dan komposisi karakter.


## Scene Director

- scene_director.py membuat rencana shot dari timeline dialog.
- Mendukung two-shot, speaker close-up, dan reaction shot untuk Bimo/Jaka.
- camera_at() menghitung skala dan posisi kamera dengan transisi easing menuju shot berikutnya.
- Seluruh keluaran berupa metadata; tidak ada proses render gambar, audio, atau video.
- Pengujian otomatis memeriksa urutan shot, fokus karakter, lookup waktu, dan interpolasi kamera.


## Emotion & Acting Engine

- `acting_engine.py` membaca isyarat sederhana pada dialog bahasa Indonesia/Inggris untuk mengenali tawa, sedih, terkejut, berpikir, menyemangati, menjelaskan, dan bertanya.
- Setiap giliran dialog menghasilkan arahan akting terpisah untuk pembicara dan pendengar: emosi, pose, gestur, arah pandang, serta intensitas.
- Gestur mencakup telapak tangan bertanya/terbuka, sapuan tangan saat menjelaskan, sentuhan dagu, reaksi mundur, dan pantulan bahu saat tertawa.
- Intensitas gerak masuk dan keluar secara bertahap agar pergantian akting tidak terasa mendadak.
- Klasifikasi berbasis kata kunci adalah fondasi awal, bukan pemahaman emosi otomatis yang sempurna.
- Seluruhnya berupa metadata dan unit test; workflow validasi tidak membuat gambar, audio, atau MP4.


## Integrasi Acting ke Timeline dan Character Rig

- `timeline_engine.py` kini membaca rencana akting dari `acting_engine.py` untuk setiap timestamp.
- State hasil timeline memuat arahan akting pembicara dan pendengar, termasuk emosi, pose, gestur, arah pandang, dan intensitas.
- Composer memilih ekspresi dan pose rig berdasarkan arahan akting; pose baru `thinking` dan `laughing` ditambahkan ke `character_rig.py`.
- Tes timeline memeriksa bahwa dialog penjelasan menghasilkan gestur sapuan tangan dan pose explaining, serta jeda mengembalikan karakter ke keadaan idle.
- Integrasi ini masih menghasilkan metadata transformasi; belum menggambar aset SVG dan belum menjalankan render video.


## SVG Renderer Engine

- `svg_renderer.py` menggabungkan layer SVG hasil Character Asset Builder menjadi satu dokumen SVG karakter.
- Setiap layer ditempatkan sesuai urutan z-index dan diberi transformasi dari Character Composer, mengikuti pose serta ekspresi pada timestamp yang diminta.
- Layer tubuh dipetakan ke sendi rig terdekat; pemetaan ini merupakan tahap awal dan belum memisahkan seluruh segmen anatomi secara sempurna.
- Jalankan `python build_character_assets.py --character all` terlebih dahulu, lalu gunakan fungsi `render_svg("BIMO", "explaining", 0.5, "happy")` untuk memperoleh teks SVG.
- Renderer hanya menyusun SVG dan membaca aset lokal. Tidak membuat PNG, audio, atau MP4; pengujian memakai folder sementara.


## Phase 17 — Motion Refinement

- Interpolasi antar-keyframe memakai smoothstep agar perpindahan pose memiliki awal/akhir gerak yang lebih lembut.
- Secondary motion menambahkan ayunan kecil dan deterministik pada kepala, lengan, siku, dan kaki sesuai profil pose.
- Intensitas gerak mengikuti nilai acting intensity dari Dialogue Timeline; saat intensitas nol, komposisi kembali ke pose utama tanpa secondary motion.
- Profil idle, questioning, explaining, listening, encouraging, thinking, laughing, dan walking memiliki pola gerak berbeda.
- Perubahan ini hanya menghasilkan transformasi rig. Tidak membuat gambar, audio, atau video.


## Phase 18 — Facial Animation Engine

- Modul `facial_animation.py` menghitung kedipan mata deterministik, arah pandang ke lawan bicara/kamera/atas/bawah, serta gerak alis berdasarkan emosi.
- Mulut memiliki metadata bentuk `closed`, `open`, `wide`, `smile`, dan `laugh`; mulut bergerak hanya ketika karakter sedang berbicara.
- Intensitas akting mengatur kekuatan arah pandang dan ekspresi. Data wajah terintegrasi ke `timeline_engine.py` dan `character_composer.py`.
- Lipsync masih ritmis berbasis waktu dialog, bukan sinkronisasi fonem dari audio.
- Seluruh perubahan berupa metadata dan tes unit. Workflow validasi tidak membuat gambar, audio, atau MP4.


## Phase 19 — Text-timed Phoneme / Viseme Lip-Sync

- `phoneme_lipsync.py` memetakan huruf dan kelompok bunyi tulisan Indonesia menjadi pose mulut praktis: vokal A/E/I/O/U, penutupan M/B/P, FV, W, Y, serta beberapa kelompok konsonan.
- Setiap pose diberi bobot durasi lalu disebarkan sepanjang durasi giliran dialog yang sudah diketahui.
- `timeline_engine.py` memilih viseme aktif untuk pembicara dan meneruskannya ke Facial Animation Engine; pendengar tidak menerima gerakan mulut pembicara.
- Ini pendekatan grapheme-to-viseme berbasis teks, bukan deteksi fonem akustik atau alignment kata dari audio. Akurasi waktu per suku kata masih perkiraan karena timestamp kata dari TTS belum diekstrak.
- Tes memeriksa urutan pose mulut, pembagian durasi, lookup timestamp, dan integrasi timeline.
- Hanya metadata dan tes kode yang dijalankan; tidak ada gambar, audio, atau MP4 yang dibuat.


## Phase 20 — TTS Word Timing Extractor

- `tts_word_timing.py` mengubah metadata `WordBoundary` dari Edge TTS (offset/duration 100-nanosecond ticks) menjadi rentang waktu kata dalam detik.
- `generate.py` kini mengumpulkan event kata dari stream Edge TTS sambil menyimpan audio segmen, lalu menulis metadata gabungan ke `work/word_timing.json` dengan teks, pembicara, waktu mulai, dan waktu selesai.
- Waktu kata memakai timestamp dari layanan TTS, bukan pembagian rata berdasarkan panjang kalimat. Jika provider tidak mengirim event batas kata, daftar metadata bisa kosong dan perlu fallback.
- Pengujian memeriksa konversi tick, normalisasi waktu absolut antar-giliran, batas durasi segmen, deduplikasi, dan pencarian kata aktif.
- Workflow hanya memeriksa sintaks dan unit test. Tidak ada TTS yang dipanggil dan tidak ada audio/gambar/MP4 yang dibuat selama validasi.


## Phase 21 — Word-aligned Viseme Integration

- `phoneme_lipsync.py` kini menyediakan `build_viseme_timeline_from_words()` untuk membagi setiap kata menjadi urutan viseme di dalam rentang waktu kata yang diterima dari Edge TTS.
- Timestamp tetap absolut terhadap gabungan dialog, sehingga jeda antar-kata tidak dipaksa terisi gerakan mulut.
- `viseme_from_word_timeline()` memilih bentuk mulut berdasarkan waktu dan pembicara; saat berada di jeda atau pembicara tidak cocok, hasilnya adalah mulut tertutup.
- `timeline_engine.frame_at()` menerima parameter opsional `word_timeline`. Jika tersedia, timeline menggunakan waktu kata TTS; jika tidak diberikan, mekanisme teks-per-giliran sebelumnya tetap menjadi fallback.
- Pengujian mencakup pembagian viseme di dalam batas kata, jeda, identitas pembicara, dan integrasi ke frame Bimo/Jaka.
- Integrasi ini masih berupa metadata animasi. Pipeline render utama belum diubah untuk memakai data word-timing per frame, dan tidak ada MP4 yang dibuat.
