<p align="center">
  <img src="icon-512.png" alt="Audicee Logo" width="128" />
</p>

<h1 align="center">Audicee — Native Standalone Web DAW &amp; AI-Ready Multitrack Audio Editor</h1>

<p align="center">
  <a href="#english"><strong>English</strong></a> · <a href="#bahasa-indonesia"><strong>Bahasa Indonesia</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Mode-Native%20Standalone-10B981?style=for-the-badge" alt="Native Standalone" />
  <img src="https://img.shields.io/badge/Footprint-Ultra%20Light%20(~3MB)-06B6D4?style=for-the-badge" alt="Ultra Light" />
  <img src="https://img.shields.io/badge/AI%20Ready-MCP%20Support-F59E0B?style=for-the-badge" alt="MCP Support" />
  <img src="https://img.shields.io/badge/Engine-WebAssembly%20DSP-8B5CF6?style=for-the-badge" alt="WebAssembly DSP" />
  <img src="https://img.shields.io/badge/PWA-Installable-3B82F6?style=for-the-badge" alt="PWA Ready" />
</p>

---

<a id="english"></a>

## English

> **Ultra-lightweight, Zero-Docker Native Standalone Web DAW & Multitrack Audio Editor — engineered with WebAssembly DSP, AudioWorklet, and first-class MCP (Model Context Protocol) support so AI Agents can build, trim, mix, and edit multitrack sessions natively.**

### Why Audicee?

Most web-based DAWs demand heavy container stacks, third-party cloud lock-in, or pricey subscriptions. **Audicee** strips all that bloat away into a razor-sharp **Native Standalone** package that boots in milliseconds, sips RAM, and pairs seamlessly with **AI Agents**:

- **100% Native Standalone — Zero Docker, Zero Cloud Lock-in**  
  Runs on a single lightweight Python HTTP server (`server.py`, zero heavy web frameworks) on any VPS, mini PC, or localhost. Negligible memory footprint, instant startup.
- **Ultra-Light & Studio-Grade Performance (~3 MB)**  
  The entire frontend bundle weighs only **~3 MB** yet packs a **WebAssembly DSP engine (`dsp.wasm`)**, dedicated **AudioWorklets** for live capture & realtime mixing, and background workers for effects and export — smooth even on modest hardware.
- **Native MCP Support (Model Context Protocol)**  
  Built for **AI-Native Audio Production**. AI Agents (**Claude, Gemini, Hermes Agent, Cursor, Windsurf**, etc.) can programmatically assemble, inspect, move, trim, fade, duck, and master `.asesx` multitrack timelines with sample-accurate precision — no fragile browser-click automation required.
- **Full-Featured DAW in One Browser Tab**  
  - **Waveform & Multitrack Timeline**: non-destructive clip editing, snapping, looping, crossfades, volume automation, and markers.
  - **Pro Restoration & Effects**: Parametric EQ, Compressor/Limiter, Spectral Frequency Display, Noise Print & Noise Reduction, Click/Pop Removal, Normalize, Fade In/Out, Invert, Reverse.
  - **Multi-Format Client-Side Export**: WAV (PCM), MP3 (`lamejs`), and FLAC.
  - **Hybrid Storage (VPS Cloud-FS + Local Save)**: open and save projects directly on your server via Virtual Mounts, or download multitrack projects locally anytime.
  - **Installable PWA & Dark/Light Theme**: installable as a desktop or mobile app.

### MCP Architecture & AI-Native Tools

Audicee works with **Model Context Protocol (MCP)** servers using the open `.asesx` multitrack session format + 48 kHz PCM `.zip` media bundles:

| MCP Tool | Purpose |
|---|---|
| `audicee_list_sessions` | Lists available `.zip` multitrack sessions with track/clip counts, duration, and direct launch URLs (`/?session=<slug>`). |
| `audicee_inspect_session` | Reads the complete `.asesx` structure (tracks, `clip_id`, `start_s`, `end_s`, `offset_s`, `gain_db`, fades, loops, markers, and FX/EQ chains). |
| `audicee_build_session` | Assembles a new multitrack session from local/cloud audio files, auto-converting to 48 kHz stereo PCM WAV with optional `template_asesx` inheritance. |
| `audicee_build_from_json` | Converts JSON production blueprints into `.asesx` sessions with automatic trimming, looping beds, volume ducking automation, and markers. |
| `audicee_edit_clips` | Applies batched edits in a single call (`move`, `trim`, `fade`, `gain`, `track_volume`, `add_clip`, `remove_clip`, `set_markers`). |
| `storage_list` | Browses virtual audio storage directories (cloud/local/broadcast archives). |
| `audio_analyze` | Measures exact duration, silence points, active speech segments, and loudness (`LUFS` / `dBTP`). |
| `audio_process` | Fast FFmpeg audio processing (silence trimming, LUFS normalization, fades, format conversion). |

See [AI_SKILL.md](AI_SKILL.md) for the complete AI Agent workflow guide.

### Quick Start

#### Requirements
- Python **3.10+**
- Optional: `bcrypt` (if enabling bcrypt-hashed authentication)

#### Run Standalone Server
```bash
git clone https://github.com/jurusmonyetngemil-bit/audicee.git
cd audicee

# Start on localhost port 8791
python3 server.py --host 127.0.0.1 --port 8791
```

Open in your browser:
```text
http://127.0.0.1:8791
```

Optional environment variable:
- `AS_PUBLIC_ORIGIN` — Your public origin (e.g., `https://audicee.yourdomain.com`) for generating direct session URLs (`/?session=<slug>`).

#### Run as a Systemd Service (Linux VPS)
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

### Upstream Source Code & Credits

The core web audio editor frontend in **Audicee** is built upon and inspired by the awesome open-source work of **Puter**:
- **Upstream Source Code**: [https://github.com/heyputer/puter](https://github.com/heyputer/puter) (and [HeyPuter/everything](https://github.com/HeyPuter/everything))
- **UI Icons**: [Lucide Icons](third-party/lucide-LICENSE.txt)

Audicee packages it as an ultra-lightweight **Native Standalone** edition with an independent Cloud-FS bridge (`server.py` + `native-bridge.js`), fresh branding, and full **MCP (Model Context Protocol)** AI production workflows.

---

<a id="bahasa-indonesia"></a>

## Bahasa Indonesia

> **DAW & Multitrack Audio Editor Berbasis Web yang Super Ringan, Native Standalone (Tanpa Docker!), dan Siap Dikontrol Langsung oleh AI via MCP (Model Context Protocol).**  
> Rekam · Edit Waveform · Susun Multitrack · Restorasi Audio · Mixing · Mastering — langsung dari browser, ditenagai WebAssembly DSP & Web Audio Worklet.

### Kenapa Audicee?

Kebanyakan DAW web membutuhkan stack kontainer berat, cloud pihak ketiga, atau biaya langganan tinggi. **Audicee** memangkas semua beban itu menjadi satu paket **Native Standalone** yang brutal cepatnya, hemat RAM, dan bisa langsung diajak kerja sama oleh **AI Agent**:

- **100% Native Standalone — Tanpa Docker, Tanpa Cloud Vendor Lock-in**  
  Cukup jalankan satu file server Python bawaan (`server.py`, tanpa framework web berat) di VPS, mini PC, atau localhost. RAM nyaris nol, startup instan dalam hitungan milidetik.
- **Sangat Ringan & Berperforma Kelas Studio (~3 MB)**  
  Total aset frontend hanya sekitar **~3 MB** dengan mesin **WebAssembly DSP (`dsp.wasm`)**, **AudioWorklet** untuk capture & realtime mixer, serta worker terpisah untuk efek & ekspor — tetap mulus bahkan di perangkat spesifikasi rendah.
- **Native MCP Support (Model Context Protocol)**  
  Dirancang agar AI Agent (**Claude, Gemini, Hermes Agent, Cursor, Windsurf**, dll.) dapat merakit, menginspeksi, memotong, menggeser klip, mengatur *fade*, *ducking*, *gain*, dan *marker* proyek multitrack `.asesx` secara **presisi matematis** tanpa simulasi klik browser yang rapuh.
- **Fitur DAW Lengkap di Satu Tab Browser**  
  - **Waveform & Multitrack Timeline**: editing klip non-destruktif, snapping, looping, crossfade, automation, dan markers.
  - **Restorasi & Efek Profesional**: Parametric EQ, Compressor/Limiter, Spectral Frequency Display, Noise Print & Noise Reduction, Click/Pop Removal, Normalize, Fade In/Out, Invert, Reverse.
  - **Ekspor Multi-Format**: WAV (PCM), MP3 (`lamejs`), FLAC — langsung diproses di sisi klien.
  - **Hybrid Storage (VPS Cloud-FS + Local Save)**: buka & simpan proyek langsung di server via Virtual Mounts, atau unduh proyek multitrack ke komputer lokal kapan saja.
  - **PWA Installable & Dark/Light Mode**: bisa di-install layaknya aplikasi desktop/mobile.

### Arsitektur & Integrasi MCP (AI-Native Workflow)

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

### Struktur Direktori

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

### Kredit & Kode Sumber Upstream

Frontend editor audio pada **Audicee** dibangun berbasis dan terinspirasi dari proyek open-source luar biasa milik **Puter**:
- **Kode Sumber Upstream**: [https://github.com/heyputer/puter](https://github.com/heyputer/puter) (serta ekosistem aplikasi [HeyPuter/everything](https://github.com/HeyPuter/everything))
- **Ikon UI**: [Lucide Icons](third-party/lucide-LICENSE.txt)
