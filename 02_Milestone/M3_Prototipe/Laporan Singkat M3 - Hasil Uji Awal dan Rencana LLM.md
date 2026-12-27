# **LAPORAN SINGKAT MILESTONE 3 (PROTOTIPE TEKNIK INTI)**

## **Simulasi Navigasi Robot Gudang AutoStore/Forklift (Single-Carry) Menggunakan Sequential A\* dan Antarmuka Web Grid 2D Interaktif**

**Mata Kuliah:** Kecerdasan Artifisial (52336, 2 sks)  
**Topik:** Topik 4 – Robot Gudang Pengambil Barang  
**Kelompok:** F  
**Anggota Kelompok:**
1. Ayra Amara Putri Samma (105225020) – *Ethics and Documentation*
2. Chaisey Ahmat Sutra (105225024) – *LLM Engineer & Data and Evaluation*
3. Fakhri Arrazi (105225012) – *Algorithm Engineer*

**Tautan Repositori Git:** https://github.com/stujashi/Robot-gudang-TA

---

## **1. Ringkasan Prototipe Versi 1**

Prototipe v1 telah diimplementasikan menggunakan **Python 3** (*standard library*, tanpa dependensi eksternal) dan mencakup:
1. **Mesin Pencarian Inti (`src/search.py`):** Implementasi **Sequential Single-Item A\*** dengan *state* $s_k = ((x, y), \text{carrying})$ dan heuristik jarak Manhattan *admissible*, serta algoritma *baseline* **UCS**.
2. **Dataset 5 Skenario Uji (`data/scenarios/`):** Menggunakan variasi ukuran grid dari $8 \times 8$ hingga $20 \times 20$ yang mencakup gudang lorong standar ($15 \times 15$), rintangan bentuk U ($10 \times 10$), gudang padat untuk uji skalabilitas ($20 \times 20$), *edge case* barang tepat di sebelah *drop-off* ($8 \times 8$), serta *edge case* barang terblokir/*unreachable* ($8 \times 8$).
3. **Antarmuka Web Visualisasi Grid 2D Interaktif (`app.py` & `web/index.html`):** Visualisasi denah gudang berbasis HTML5 Canvas dengan animasi pergerakan robot (pergi kosong vs kembali membawa barang), filter per *trip*, tampilan area ekspansi *node*, perbandingan metrik A\* vs UCS, tombol uji batch 5 kasus, serta pratinjau JSON untuk input LLM (M4).

---

## **2. Hasil Uji Awal (5 Kasus Uji M3)**

Pengujian dijalankan melalui `python main.py` (hasil tersimpan di `results/m3_hasil_uji_awal.json`) untuk memverifikasi optimalitas *path cost* A\* terhadap *baseline* UCS, efisiensi ekspansi *node*, serta penanganan kasus batas (*edge cases*).

| ID Skenario | Grid & Item | Expected Reachable | Total Path Cost (A\* = UCS) | Node Diekspansi (A\*) | Node Diekspansi (UCS) | Penghematan Node | Rata-rata Detour | Status Uji |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `S01_lorong_15x15_5item` | 15×15 (5 item) | `true` | 152 | 206 | 1.514 | **86,4%** | 1,00× | **BERHASIL** |
| `S02_rintangan_U_10x10_3item` | 10×10 (3 item) | `true` | 112 | 280 | 454 | **38,3%** | 2,17× | **BERHASIL** |
| `S03_gudang_padat_20x20_6item` | 20×20 (6 item) | `true` | 258 | 592 | 2.954 | **80,0%** | 1,00× | **BERHASIL** |
| `S04_edge_sebelah_dropoff_8x8_2item` | 8×8 (2 item) | `true` | 30 | 60 | 122 | **50,8%** | 1,00× | **BERHASIL** |
| `S05_edge_unreachable_8x8_3item` | 8×8 (3 item) | `false` | 34 *(2/3 item)* | 92 | 204 | **54,9%** | 1,00× | **BERHASIL** |

### **Analisis Singkat Hasil Uji Awal**
- **Tingkat Keberhasilan:** **5/5 kasus uji (100%) BERHASIL** sesuai ekspektasi.
- **Optimalitas:** Pada seluruh skenario, *total path cost* A\* **100% identik** dengan *baseline* UCS, membuktikan secara empiris bahwa heuristik $h(s_k)$ yang dirancang bersifat *admissible*.
- **Efisiensi & Skalabilitas Pencarian:** A\* memangkas jumlah *node* yang diekspansi rata-rata sebesar **62,08%** dibandingkan UCS. Terlihat pola skalabilitas yang jelas: penghematan meningkat dari **50,8%–54,9%** pada grid kecil ($8 \times 8$) menjadi **80,0%–86,4%** pada grid lebih besar ($15 \times 15$ dan $20 \times 20$).
- **Deteksi Anomali & Edge Case:** Pada `S02` ($10 \times 10$), rintangan bentuk U meningkatkan *detour ratio* rata-rata menjadi **2,17×**. Pada `S05` ($8 \times 8$), item ke-2 di `[4, 4]` yang terkurung penuh oleh tembok berhasil dideteksi sebagai `unreachable` secara aman tanpa menghentikan pengiriman 2 item lainnya.

---

## **3. Rencana Peran Komponen LLM (Integrasi Milestone 4)**

Pada Milestone 4, komponen *Generative AI* (LLM) akan diintegrasikan sebagai **Asisten Pelaporan Operasional & Diagnosa Navigasi Gudang** dengan pendekatan *grounded* (seluruh metrik numerik dihitung oleh Python terlebih dahulu, lalu dikirim ke LLM dalam format JSON agregat seperti yang sudah tersedia pada tab *Preview JSON untuk LLM* di antarmuka web).

### **Alur Integrasi M4**
1. **Ekspansi Skenario Uji ($\ge 20$ Kasus):** Menambahkan minimal 15 skenario variasi baru (kepadatan rak berbeda, variasi jumlah pesanan, lorong sempit, dan anomali `unreachable`) untuk evaluasi kinerja menyeluruh.
2. **Integrasi API LLM (`src/llm_reporter.py`):** Menghubungkan *output* JSON agregat Python ke API LLM (mis. Gemini API / OpenAI-compatible API) melalui *prompt template* terstruktur yang memaksa LLM hanya mengutip angka dan koordinat dari JSON.
3. **Keluaran Laporan Harian Otomatis (Bahasa Indonesia):**
   - **Ringkasan Eksekutif:** total pesanan selesai, total langkah bolak-balik, dan persentase penghematan *node* A\* vs UCS.
   - **Analisis *Round-Trip* & Rekomendasi *Slotting*:** menyoroti item dengan *path cost* atau *detour ratio* tertinggi serta memberi saran relokasi rak lebih dekat ke *drop-off*.
   - **Diagnosa Anomali:** menjelaskan penyebab rute memutar pada lorong bentuk U (`S02`) atau item `unreachable` (`S05`) beserta saran tindak lanjut bagi operator gudang.
4. **Validasi & Evaluasi Halusinasi LLM:** Membuat skrip pemeriksa otomatis untuk memverifikasi apakah angka/koordinat yang disebut LLM sesuai dengan JSON sumber, serta mencatat setiap kegagalan atau halusinasi yang ditemukan.
