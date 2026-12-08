<p align="center">
  <img src="icon-512.png" alt="Audicee Logo" width="128" />
</p>

<h1 align="center">Audicee — Native Standalone Web DAW &amp; AI-Ready Multitrack Audio Editor</h1>

<p align="center">
  <strong>DAW &amp; Multitrack Audio Editor Berbasis Web yang Super Ringan, Native Standalone (Tanpa Docker!), dan Siap Dikontrol Langsung oleh AI via MCP (Model Context Protocol).</strong><br/>
  Rekam · Edit Waveform · Susun Multitrack · Restorasi Audio · Mixing · Mastering — langsung dari browser, ditenagai WebAssembly DSP &amp; Web Audio Worklet.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Mode-Native%20Standalone-10B981?style=for-the-badge" alt="Native Standalone" />
  <img src="https://img.shields.io/badge/Footprint-Ultra%20Light%20(~3MB)-06B6D4?style=for-the-badge" alt="Ultra Light" />
  <img src="https://img.shields.io/badge/AI%20Ready-MCP%20Support-F59E0B?style=for-the-badge" alt="MCP Support" />
  <img src="https://img.shields.io/badge/Engine-WebAssembly%20DSP-8B5CF6?style=for-the-badge" alt="WebAssembly DSP" />
  <img src="https://img.shields.io/badge/PWA-Installable-3B82F6?style=for-the-badge" alt="PWA Ready" />
</p>

---

## Kenapa Audicee?

Kebanyakan DAW web membutuhkan stack kontainer berat, cloud pihak ketiga, atau biaya langganan tinggi. **Audicee** memangkas semua beban itu menjadi satu paket **Native Standalone** yang brutal cepatnya, hemat RAM, dan bisa langsung diajak kerja sama oleh **AI Agent**:

- **100% Native Standalone — Tanpa Docker, Tanpa Cloud Vendor Lock-in**  
  Cukup jalankan satu file server Python bawaan (`server.py`, tanpa framework web berat) di VPS, mini PC, atau localhost. RAM nyaris nol, startup instan dalam hitungan milidetik.
- **Sangat Ringan & Berperforma Kelas Studio**  
  Total aset frontend hanya sekitar **~3 MB** dengan mesin **WebAssembly DSP (`dsp.wasm`)**, **AudioWorklet** untuk capture & realtime mixer, serta worker terpisah untuk efek & ekspor — tetap mulus bahkan di perangkat spesifikasi rendah.
- **Native MCP Support (Model Context Protocol)**  
  Dirancang agar AI Agent (**Claude, Gemini, Hermes Agent, Cursor, Windsurf**, dll.) dapat merakit, menginspeksi, memotong, menggeser klip, mengatur *fade*, *ducking*, *gain*, dan *marker* proyek multitrack `.asesx` secara **presisi matematis** tanpa simulasi klik browser yang rapuh.
- **Fitur DAW Lengkap di Satu Tab Browser**  
  - **Waveform & Multitrack Timeline** (non-destructive clip editing, snapping, looping, crossfade, automation, markers).
  - **Restorasi & Efek Profesional**: Parametric EQ, Compressor/Limiter, Spectral Frequency Display, Noise Print & Noise Reduction, Click/Pop Removal, Normalize, Fade In/Out, Invert, Reverse.
  - **Ekspor Multi-Format**: WAV (PCM), MP3 (`lamejs`), FLAC — langsung diproses di sisi klien.
  - **Hybrid Storage (VPS Cloud-FS + Local Save)**: Buka & simpan proyek langsung di server via Virtual Mounts, atau unduh proyek multitrack ke komputer lokal kapan saja.
  - **PWA Installable & Dark/Light Mode**: Bisa di-install layaknya aplikasi desktop/mobile.

---

## Arsitektur & Integrasi MCP (AI-Native Workflow)

Audicee mendukung alur kerja **AI-Assisted Audio Production** melalui **Model Context Protocol (MCP)** menggunakan format proyek terbuka `.asesx` + paket `.zip` media PCM 48 kHz:

| Tool MCP | Fungsi Utama |
|---|---|
| `audicee_list_sessions` | Menampilkan daftar sesi multitrack `.zip` lengkap dengan jumlah track, klip, durasi, dan tautan buka langsung (`/?session=<slug>`). |
| `audicee_inspect_session` | Membaca struktur lengkap proyek `.asesx` (track, `clip_id`, `start_s`, `end_s`, `offset_s`, `gain_db`, `fade`, `loop`, `markers`, dan rantai FX/EQ). |
| `audicee_build_session` | Merakit sesi multitrack baru dari kumpulan file audio lokal/cloud, otomatis konversi ke PCM WAV 48 kHz stereo dan mendukung `template_asesx`. |
| `audicee_build_from_json` | Mengonversi blueprint produksi JSON menjadi sesi `.asesx` lengkap dengan *auto-trim*, *tail-trim*, *looping bed*, *volume ducking*, dan *markers*. |
| `audicee_edit_clips` | Menerapkan revisi batch dalam satu panggilan (`move`, `trim`, `fade`, `gain`, `track_volume`, `add_clip`, `remove_clip`, `set_markers`). |
| `storage_list` | Menjelajahi direktori penyimpanan audio virtual (cloud/lokal/arsip produksi). |
| `audio_analyze` | Menganalisis durasi akurat, deteksi titik hening (*silence detection*), segmen aktif, dan loudness (`LUFS` / `dBTP`). |
| `audio_process` | Pemrosesan audio cepat via FFmpeg (potong hening, normalisasi LUFS, fade, konversi format). |

Panduan lengkap integrasi AI Agent tersedia di [AI_SKILL.md](AI_SKILL.md).

---

## Cara Menjalankan (Quick Start)

### Persyaratan
- Python **3.10+**
- Opsional: `bcrypt` (jika menggunakan autentikasi berbasis hash bcrypt)

### Menjalankan Server Standalone
```bash
git clone https://github.com/jurusmonyetngemil-bit/audicee.git
cd audicee

# Jalankan di localhost port 8791
python3 server.py --host 127.0.0.1 --port 8791
```

Buka di browser:
```
http://127.0.0.1:8791
```

### Konfigurasi Opsional (Environment Variable)
- `AS_PUBLIC_ORIGIN`: Origin publik server Anda (contoh: `https://audicee.domainanda.com`) untuk generasi URL sesi otomatis (`/?session=<nama_sesi>`).

### Menjalankan sebagai Systemd Service (Linux VPS)
```ini
[Unit]
Description=Audicee Standalone Web & Session Server
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/as-standalone
ExecStart=/usr/bin/python3 /opt/as-standalone/server.py --host 127.0.0.1 --port 8791
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

---

## Struktur Direktori

```text
audicee/
├── index.html             # Entry point PWA & Web DAW
├── manifest.json          # Konfigurasi PWA & ikon aplikasi
├── server.py              # Native Standalone HTTP, Auth & Cloud-FS API server
├── native-bridge.js       # Bridge Cloud-FS, Local Save & Session Loader
├── sw.js                  # Service Worker
├── assets/                # Bundle UI, WebAssembly DSP & Audio Worklets
├── AI_SKILL.md            # Panduan alur kerja MCP untuk AI Agent
├── third-party/           # Lisensi library pihak ketiga
└── *.png / favicon.ico    # Aset ikon & branding Audicee
```

---

## Kredit & Kode Sumber Upstream

Frontend editor audio pada **Audicee** dibangun berbasis dan terinspirasi dari proyek open-source luar biasa milik **Puter**:
- **Kode Sumber Upstream**: [https://github.com/heyputer/puter](https://github.com/heyputer/puter) (serta ekosistem aplikasi [HeyPuter/everything](https://github.com/HeyPuter/everything))
- **Ikon UI**: [Lucide Icons](third-party/lucide-LICENSE.txt)

Audicee mengemasnya ulang menjadi varian **Native Standalone** ultra-ringan dengan jembatan Cloud-FS mandiri (`server.py` + `native-bridge.js`), branding baru, serta dukungan penuh **MCP (Model Context Protocol)** untuk otomasi produksi audio bersama AI.
