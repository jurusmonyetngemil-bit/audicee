---
name: audicee-editor
description: "Panduan paling cepat bagi AI untuk merakit, menginspeksi, mengonversi, dan mengedit proyek audio multitrack Audicee (https://as.broacee.my.id) secara native tanpa browser automation maupun Puter Cloud."
version: 1.0.0
author: Hermes
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Audio, Audicee, Multitrack, asesx, MCP, Native, gdrive, bfm]
    related_skills: [audio-editing, audio-studio-editor, puter-audio-studio]
---

# Audicee Multitrack Editor — Panduan Kerja Cepat untuk AI

**Audicee** (`https://as.broacee.my.id`) adalah DAW / multitrack editor visual berbasis web yang berjalan **native standalone** di VPS (`as-standalone.service`, port `127.0.0.1:8791`, folder `/opt/as-standalone`). Seluruh kontainer Docker Puter sudah dimatikan; AI **wajib** memakai jalur file lokal & MCP `puter-studio` (mode native Audicee).

---

## 1. Peta Sistem & Pemetaan Folder (Wajib Hafal)

| Konteks | Path / URL | Keterangan |
|---|---|---|
| **Web UI Audicee** | `https://as.broacee.my.id` | Login dengan akun `admin` (`broacee.my.id`). Buka sesi langsung via `?session=<nama_sesi>`. |
| **Paket Sesi Audicee** | `/opt/as-standalone/sessions/` | Berisi `<nama>.zip` (paket `<nama>.asesx` + `<nama>_Media/*.wav`) dan `<nama>.meta.json`. |
| **Virtual Mount `/gdrive`** | `/mnt/gdrive` | Penyimpanan utama Google Drive (VO, rekaman mentah, hasil produksi). |
| **Virtual Mount `/bfm`** | `/root/.hermes/bfm` | Aset siaran BFM 104.6 FM Belitung (bumper, bed musik, arsip WAV pagi/petang, New Entry, Selaras). |
| **Virtual Mount `/audio-studio`** | `/root/.hermes/audio-studio` | Proyek JSON & hasil render Audio Studio v2 (`audio-studio-editor.service`, port `8790`). **Jangan diubah/dimatikan.** |
| **MCP Server Audicee** | `/root/.hermes/mcp/puter-studio/server.py` | Terdaftar di Hermes & Gemini sebagai `puter-studio` (sudah mode native lokal). |

---

## 2. Daftar Tool MCP Native Audicee (`puter-studio`)

Gunakan 8 tool ringkas berikut—jangan pernah memanggil API Puter lama:

1. **`audicee_list_sessions()`**
   Melihat daftar sesi `.zip` yang sudah ada di `/opt/as-standalone/sessions/` beserta durasi, jumlah track/klip, dan URL siap klik.
2. **`audicee_inspect_session(session_name, include_fx=False)`**
   Membaca struktur sesi `.asesx`: daftar track, `id`, `name`, `start_s`, `end_s`, `offset_s`, `duration_s`, `gain_db`, `fade_in_s`, `fade_out_s`, `loop`, dan `markers`. Set `include_fx=True` jika ingin memeriksa FX/EQ track dan master.
3. **`audicee_build_from_json(json_path, session_name="", bit_depth=16)`**
   Mengonversi file proyek JSON Audio Studio v2 (`beeonline-*.json`) menjadi paket `.asesx` + `.zip` Audicee secara presisi (otomatis menghitung `auto_trim`, `tail_trim`, `loop_to`, kurva volume *ducking*, dan `markers`).
4. **`audicee_build_session(session_name, tracks, sample_rate=48000, bit_depth=16, auto_crossfade=True, markers=None, template_asesx=None)`**
   Merakit sesi multitrack baru dari daftar file audio lokal (`gdrive:/...`, `/mnt/gdrive/...`, `/root/.hermes/bfm/...`). Otomatis mengonversi sumber ke PCM WAV `48000 Hz` stereo dan mengemasnya jadi `.zip`. Isi `template_asesx` untuk mewarisi fader/FX/master chain dari template yang sudah di-tuning user.
5. **`audicee_edit_clips(session_name, operations)`**
   Menerapkan **banyak perubahan sekaligus** (batch) pada sesi yang sudah ada dalam satu kali panggil:
   - Geser absolut/relatif: `{"op": "move", "clip_id": "c123", "start_s": 15.2}` atau `{"op": "move", "clip_id": "c123", "delta_s": -0.35}`
   - Potong/trim: `{"op": "trim", "clip_id": "c123", "offset_s": 0.2, "duration_s": 12.0}`
   - Fade: `{"op": "fade", "clip_id": "c123", "fade_in_s": 0.05, "fade_out_s": 0.5}`
   - Gain/mute klip: `{"op": "gain", "clip_id": "c123", "gain_db": -2.5, "mute": false}`
   - Volume/mute track: `{"op": "track_volume", "track": "vo", "volume_db": 0.5}`
   - Tambah klip: `{"op": "add_clip", "track": "vo", "source": "/root/.hermes/bfm/...", "name": "VO 2", "start_s": 25.0, "loop": false}`
   - Hapus klip: `{"op": "remove_clip", "clip_id": "c123"}`
   - Update marker: `{"op": "set_markers", "markers": [{"name": "Intro", "time_s": 0.0}]}`
6. **`storage_list(root="gdrive", subpath="")`**
   Menjelajahi folder `gdrive`, `bfm`, `audio-studio`, `sessions`, `internal`, atau `root`.
7. **`audio_analyze(source, detect_silence=True, silence_db=-42.0, min_silence_ms=350, measure_lufs=True)`**
   Mengukur durasi akurat, titik hening (`silences`), segmen bicara aktif (`active_segments`), dan loudness (`LUFS` / `dBTP`) sebelum memotong atau menyusun klip.
8. **`audio_process(source, output_host_path, ...)`**
   Memotong, menghilangkan hening awal/akhir (`trim_silence=True`), menormalkan loudness (`target_lufs=-16`), memberi fade, dan mengonversi audio via FFmpeg.

---

## 3. Aturan Emas Supaya Cepat & Tidak Pernah Muter-Muter

1. **Dilarang Simulasi Klik / Browser Automation di Audicee:**
   Timeline Audicee digambar di HTML5 `<canvas>`. Jangan pernah memakai Playwright/Puppeteer/screenshot untuk menggeser klip atau mencari tombol—AI pasti meleset dan terjebak *loop*. Semua penyusunan dan revisi wajib lewat tool MCP `.asesx` di atas.
2. **Inspeksi Dulu Sebelum Mengedit:**
   Selalu jalankan `audicee_inspect_session` (dan `audio_analyze` bila menambah audio baru) sebelum memanggil `audicee_edit_clips`, agar AI tahu persis `clip_id`, `start_s`, `end_s`, dan titik jeda hening.
3. **Kumpulkan Semua Edit ke Satu Batch:**
   Jika user minta *"geser VO maju 0,3 detik, kecilkan backsound 2 dB, dan tambah fade out 0,5 detik"*, kirim ketiganya sekaligus dalam **1 panggilan `audicee_edit_clips`**.
4. **Pakai Template yang Sudah Di-Tuning:**
   - Untuk program **B-Online Pagi / Petang**, jika proyek JSON v2 sudah dirakit di `/root/.hermes/audio-studio/out/...`, panggil **`audicee_build_from_json`** agar seluruh *auto-trim*, *looping bed*, *ducking automation*, dan *markers* langsung terbawa.
   - Untuk program **New Entry (Pop / Dangdut)**, gunakan `template_asesx` dari `/root/.hermes/skills/media/puter-audio-studio/templates/new_entry_pop.asesx.json` atau `new_entry_dangdut.asesx.json` agar EQ VO, fader track, dan 4-stage master chain langsung seragam.
5. **Selalu Berikan Link Langsung ke User:**
   Setiap selesai membuat atau mengedit sesi `<slug>`, tutup jawaban dengan tautan langsung:
   `https://as.broacee.my.id/?session=<slug>`

---

## 4. Alur Kerja Standar (Contoh Praktis)

### Skenario A: User Minta Cek / Revisi Sesi yang Sudah Ada
1. Panggil `audicee_inspect_session(session_name="beeonline-pagi-2026-12-08-segmen-1")`.
2. Hitung posisi baru berdasarkan `start_s` / `end_s` aktual klip.
3. Panggil `audicee_edit_clips(session_name=..., operations=[...])`.
4. Kirim link `https://as.broacee.my.id/?session=beeonline-pagi-2026-12-08-segmen-1` agar user langsung melihat hasil geseran di timeline.

### Skenario B: Merakit Sesi Baru dari File Mentah
1. Cek file sumber via `storage_list` dan ukur durasi + jeda hening tiap file via `audio_analyze`.
2. Susun timeline multitrack dalam satu kali panggil `audicee_build_session` (semua audio otomatis dikonversi ke WAV `48000 Hz` stereo agar bebas *MP3 encoder padding drift*).
3. Kirim link `https://as.broacee.my.id/?session=<nama_sesi>` ke user.

Detail skema internal `.asesx` dan daftar template tersedia di `references/asesx-schema.md`.
