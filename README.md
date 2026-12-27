# Simulasi Navigasi Robot Gudang AutoStore/Forklift (Single-Carry) — Sequential A* & LLM

**Mata Kuliah:** Kecerdasan Artifisial (52336, 2 sks) – Semester Ganjil 2026/2027  
**Program Studi:** Ilmu Komputer – Fakultas Sains dan Ilmu Komputer, Universitas Pertamina  
**Dosen Pengampu:** Ade Irawan, Ph.D.  
**Topik:** Topik 4 – Robot Gudang Pengambil Barang  
**Kelompok:** F (Ayra Amara Putri Samma, Chaisey Ahmat Sutra, Fakhri Arrazi)

---

## Deskripsi Singkat (Prototipe v1 – Milestone 3)

Prototipe v1 mengimplementasikan mesin pencarian rute **Sequential Single-Item A\*** (dengan status muatan `carrying` dan heuristik jarak Manhattan *admissible*) beserta *baseline* **UCS** untuk robot gudang berkapasitas angkut tunggal (`robot_capacity = 1`). Prototipe dilengkapi **Antarmuka Web Visualisasi Grid 2D Interaktif** (berbasis HTML5 Canvas + server lokal Python tanpa dependensi eksternal) serta *CLI batch test runner*.

## Persyaratan Sistem

- **Python 3.9+** (telah diuji pada Python 3.14).
- **Tanpa instalasi library tambahan** (*zero external dependencies* — hanya menggunakan *standard library* Python).

## Cara Menjalankan Prototipe

### 1. Menjalankan Uji Batch (CLI) pada 5 Kasus Uji M3
```bash
python main.py
```
Perintah ini akan menjalankan algoritma **Sequential A\*** dan *baseline* **UCS** pada seluruh skenario di folder `data/scenarios/`, menampilkan tabel ringkasan hasil uji (Cost, Node Diekspansi, Penghematan Node, Detour Ratio, dan Status BERHASIL/GAGAL), serta menyimpan log JSON ke `results/m3_hasil_uji_awal.json`.

### 2. Menjalankan Antarmuka Web Visualisasi Grid 2D Interaktif
```bash
python main.py --web
```
atau:
```bash
python app.py
```
Server lokal akan berjalan di `http://127.0.0.1:8000` dan otomatis membuka browser.

**Fitur Antarmuka Web Interaktif:**
- Memilih 5 skenario uji M3 dan melihat deskripsi grid.
- Memilih algoritma (**Sequential A\*** atau **UCS**) dan membandingkan metrik A\* vs UCS secara langsung.
- Visualisasi Grid 2D interaktif dengan animasi langkah robot (**Play / Pause / Step / Reset** + pengatur kecepatan), pembedaan warna rute pergi (kosong) dan rute pulang (membawa barang), serta tampilan area *node* diekspansi.
- Filter tampilan per *trip* atau seluruh *trip* berurutan.
- Tombol **Uji Semua (5 Kasus)** untuk melihat tabel hasil uji batch langsung di browser.
- Tab **Preview JSON untuk LLM (M4)** untuk melihat struktur data agregat yang disiapkan bagi integrasi LLM di Milestone 4.

---

## Struktur Direktori

```text
.
├── main.py                              # CLI test runner & launcher (--web)
├── app.py                               # Server web lokal (http.server) & API JSON
├── web/
│   └── index.html                       # Antarmuka web visualisasi Grid 2D interaktif
├── src/
│   ├── __init__.py
│   ├── models.py                        # Model data Scenario, TripResult, SimulationResult
│   └── search.py                        # Implementasi Sequential A* dan UCS
├── data/
│   └── scenarios/                       # 5 kasus uji JSON untuk M3 (variasi 8x8 s.d. 20x20)
│       ├── S01_lorong_15x15_5item.json
│       ├── S02_rintangan_U_10x10_3item.json
│       ├── S03_gudang_padat_20x20_6item.json
│       ├── S04_edge_sebelah_dropoff_8x8_2item.json
│       └── S05_edge_unreachable_8x8_3item.json
├── results/
│   └── m3_hasil_uji_awal.json           # Output hasil uji awal M3
└── 02_Milestone/
    ├── M1_Proposal/
    ├── M2_Rancangan/
    └── M3_Prototipe/
        └── Laporan Singkat M3 - Hasil Uji Awal dan Rencana LLM.md
```
