# **DOKUMEN RANCANGAN SOLUSI DAN DATA (MILESTONE 2)**

## **Simulasi Navigasi Robot Gudang AutoStore/Forklift (Single-Carry) untuk Antrean Multi-Pesanan Menggunakan Sequential A\* dan LLM**

**Mata Kuliah:** Kecerdasan Artifisial (52336, 2 sks)  
**Program Studi:** Ilmu Komputer – Fakultas Sains dan Ilmu Komputer, Universitas Pertamina  
**Dosen Pengampu:** Ade Irawan, Ph.D.  
**Topik:** Topik 4 – Robot Gudang Pengambil Barang  
**Kelompok:** F  

**Anggota Kelompok:**
1. Ayra Amara Putri Samma (105225020) – *Ethics and Documentation*
2. Chaisey Ahmat Sutra (105225024) – *LLM Engineer & Data and Evaluation*
3. Fakhri Arrazi (105225012) – *Algorithm Engineer*

**Tautan Repositori Git:** https://github.com/stujashi/Robot-gudang-TA

---

## **1. Diagram Arsitektur Sistem**

Sistem simulasi *single-agent* berkapasitas angkut tunggal (**kapasitas $= 1$**, meniru sistem *cube-storage* **AutoStore** atau **forklift/AGV** pembawa 1 muatan per *trip*) pada grid 2D statis ($15 \times 15$ hingga $20 \times 20$) dibagi menjadi empat komponen utama: **Masukan Data Skenario & Antrean Pesanan**, **Mesin Pencarian (*Sequential Single-Item A\** dan *Baseline* UCS/BFS)**, **Visualisasi Grid 2D & Pencatat Metrik Multi-Trip**, serta **Asisten Pelaporan & Diagnosa Berbasis LLM**.

```mermaid
flowchart TD
    A["Dataset Skenario Gudang (JSON: Grid, Rintangan, Depot, Kapasitas=1, Antrean 1–5+ Item)"] --> B["Parser Peta & Penjadwal Antrean Trip (Sequential Single-Item)"]
    B --> C["Algoritma Inti: A* per Trip (Status carrying, Heuristik Manhattan)"]
    B --> D["Baseline Pembanding: UCS / BFS per Trip"]

    C --> E["Agregasi Rute & Pencatat Metrik Multi-Trip"]
    D --> E

    E --> F["Visualisasi Grid 2D (Peta, Jalur Pergi & Kembali per Item)"]
    E --> G["JSON Log Agregat Harian + Konteks Spasial Anomali (Detour / Unreachable)"]
    G --> H["Komponen LLM AutoStore/Forklift (Laporan Harian, Rekomendasi Slotting, Diagnosa Rute)"]
```

**Alur Kerja Sistem:**
1. **Parser Peta & Penjadwal Antrean Trip:** Membaca file skenario JSON (ukuran grid, rintangan, posisi *drop-off*, kapasitas $= 1$, dan daftar antrean barang pesanan $B_{\text{sisa}}$ misalnya 5 item), lalu memecahnya menjadi antrean *trip* berurutan (1 barang per *trip*).
2. **Mesin Pencarian (*Sequential Single-Item*):** Menjalankan algoritma **A\*** (teknik inti) dan **UCS/BFS** (*baseline*) pada setiap *trip* ke-$k$ dengan *state* $s_k = ((x, y), \text{carrying})$: berangkat dari posisi saat ini ke item $b_k$, mengambil barang (`carrying = b_k`), lalu mengantarkannya ke titik *drop-off* (`carrying = None`) sebelum melanjutkan ke barang berikutnya.
3. **Visualisasi & Agregasi Metrik:** Menampilkan denah grid 2D beserta rute pergi–pulang tiap *trip*, serta mengagregasi metrik kumulatif (*total path cost*, *round-trip cost* per item, rasio memutar/*detour ratio*, jumlah *node* diekspansi, dan waktu komputasi).
4. **Komponen *Generative AI* (LLM):** Menerima JSON log agregat lintas skenario (yang seluruh angkanya sudah dihitung oleh Python) beserta konteks spasial kasus anomali untuk menghasilkan laporan kinerja harian AutoStore/forklift berbahasa Indonesia, analisis efisiensi *round-trip* & rekomendasi penataan rak (*slotting*), serta diagnosa rute memutar/`unreachable` (detail *prompt* dan evaluasi LLM akan diimplementasikan pada M4).

---

## **2. Pemilihan Teknik AI Inti dan Justifikasi**

### **2.1 Teknik Inti: *Sequential Single-Item A\** dengan Status `carrying`**
Berdasarkan karakteristik lingkungan di M1 (*Fully Observable, Deterministic, Sequential, Static, Discrete, Single-Agent*) serta pembaruan batasan **kapasitas angkut $= 1$ (*single-carry*)**, *state space* formal masalah ini adalah $s = ((x, y), \text{carrying}, B_{\text{sisa}})$.

Karena setiap barang harus diantar satu per satu ke *drop-off* sebelum mengambil barang berikutnya, dan apabila posisi awal sama dengan titik *drop-off* (`start == goal == Depot`), maka total biaya perjalanan untuk $n$ barang memenuhi:
$$\text{Total Biaya} = \sum_{i=1}^{n} \Big(\text{dist}_{\text{grid}}(\text{Depot}, b_i) + \text{dist}_{\text{grid}}(b_i, \text{Depot})\Big) = 2 \sum_{i=1}^{n} \text{dist}_{\text{grid}}(\text{Depot}, b_i)$$
Artinya, pada kondisi `start == goal`, **urutan pengambilan antrean tidak mengubah total *path cost*** (sedangkan jika `start != goal`, cukup memilih item pertama yang meminimalkan langkah awal). Oleh karena itu, pencarian didekomposisi menjadi **antrean *trip* berurutan (*sequential single-item A\**)** dengan *state* per *trip*:
$$s_k = ((x, y), \text{carrying}), \quad \text{carrying} \in \{\text{None}, b_k\}$$
Setiap langkah pada A\* dievaluasi dengan:
$$f(n) = g(n) + h(n)$$
- $g(n)$: biaya langkah aktual dari posisi awal *trip* ke *node* $n$ (setiap gerak ortogonal bernilai $1$; aksi `Ambil_Barang()` dan `Taruh_Barang()` bernilai $0$).
- $h(n)$: estimasi biaya heuristik jarak Manhattan menuju penyelesaian *trip* $k$.

### **2.2 Perbandingan dengan Algoritma Alternatif (UCS / BFS)**
Sesuai tujuan pada Proposal M1, *sequential single-item A\** dibandingkan dengan **Uniform Cost Search (UCS)** (yang ekuivalen dengan BFS karena biaya gerak seragam $= 1$ dan aksi ambil/taruh $= 0$):

| Aspek | **UCS / BFS (*Baseline*)** | **Sequential Single-Item A\* (Teknik Inti)** |
| :--- | :--- | :--- |
| **Pendekatan** | *Uninformed search* (tanpa heuristik) | *Informed search* ($f(n) = g(n) + h(n)$) |
| **Kelengkapan** | Lengkap (menemukan solusi jika item terjangkau) | Lengkap (dengan *closed set* dan biaya langkah $\ge 1$) |
| **Optimalitas** | **Selalu optimal** per *trip* maupun total kumulatif | **Selalu optimal** selama $h(s_k)$ *admissible* |
| **Efisiensi Pencarian** | **Rendah** (ekspansi melebar ke semua arah pada setiap *trip*) | **Lebih tinggi** (pencarian terarah oleh $h(s_k)$ sehingga *node* diekspansi jauh lebih sedikit saat menempuh banyak *trip*) |
| **Skalabilitas Multi-Pesanan** | Boros memori/waktu saat antrean pesanan bertambah (mis. 5 item = 5 *trip*) | Tetap cepat untuk 1–5+ item karena dekomposisi per *trip* menghindari ledakan kombinasi $2^{\|B\|}$ |

**Justifikasi Pemilihan:** Pada skenario 5 pesanan *single-carry*, robot melakukan 5 kali perjalanan pulang-pergi (*round-trip*). Jika memakai UCS, ekspansi *node* yang boros terjadi berulang kali di setiap *trip*. Dengan **Sequential Single-Item A\*** dan status `carrying`, sistem menjamin rute terpendek yang sama persis dengan UCS, memangkas ekspansi *node* di tiap *trip*, sekaligus menjaga kompleksitas tetap ringan tanpa ledakan eksponensial $2^{|B|}$.

---

## **3. Rancangan Heuristik dan Pembuktian *Admissibility***

### **3.1 Perbaikan Penulisan Rumus Jarak Manhattan**
Memperbaiki penulisan rumus pada Proposal M1 (`|X sekarang| - |X tujuan| + |y sekarang - y tujuan|`), definisi jarak Manhattan antara dua titik $p = (x_1, y_1)$ dan $q = (x_2, y_2)$ adalah:
$$d_M(p, q) = |x_1 - x_2| + |y_1 - y_2|$$

### **3.2 Definisi Heuristik $h(s_k)$ untuk *Single-Carry Trip* dengan Status `carrying`**
Pada *trip* ke-$k$ untuk mengambil barang target $b_k$ dan mengantarkannya ke titik *drop-off* $g = (x_{\text{goal}}, y_{\text{goal}})$, *state* robot adalah $s_k = ((x, y), \text{carrying})$. Fungsi heuristik didefinisikan berdasarkan status muatan robot:

$$
h(s_k) =
\begin{cases}
d_M\big((x, y), b_k\big) + d_M(b_k, g), & \text{jika } \text{carrying} = \text{None} \\
d_M\big((x, y), g\big), & \text{jika } \text{carrying} = b_k
\end{cases}
$$

### **3.3 Pembuktian *Admissibility* ($0 \le h(s_k) \le h^*(s_k)$)**
Suatu heuristik bersifat *admissible* jika untuk setiap *state* $s_k$, nilai $h(s_k)$ tidak pernah melebihi biaya jalur optimal sebenarnya $h^*(s_k)$ untuk menyelesaikan *trip* ke-$k$ hingga barang $b_k$ ditaruh di $g$.

1. **Non-negativitas:** Karena $d_M(p, q) \ge 0$, maka $h(s_k) \ge 0$.
2. **Batas Bawah Gerak Grid:** Robot hanya bergerak secara ortogonal (biaya $= 1$) dan tidak memotong rintangan. Pada grid kosong, jarak terpendek dua titik sama dengan $d_M$; adanya rintangan hanya bisa membuat jalur aktual lebih jauh atau sama, sehingga $\text{dist}_{\text{grid}}(p, q) \ge d_M(p, q)$.
3. **Kasus `carrying = b_k` (Sedang Membawa Barang):** Robot sudah mengambil $b_k$ dan tinggal menuju titik *drop-off* $g$, sehingga biaya aktual minimal memenuhi:
   $$h^*(s_k) = \text{dist}_{\text{grid}}\big((x, y), g\big) \ge d_M\big((x, y), g\big) = h(s_k)$$
4. **Kasus `carrying = None` (Menuju Barang Target):** Robot wajib bergerak dari $(x, y)$ ke posisi $b_k$ terlebih dahulu untuk melakukan `Ambil_Barang()`, lalu bergerak dari $b_k$ menuju $g$ untuk melakukan `Taruh_Barang()`. Karena kedua segmen tersebut berada pada grid berintangan, biaya aktual optimal memenuhi:
   $$h^*(s_k) = \text{dist}_{\text{grid}}\big((x, y), b_k\big) + \text{dist}_{\text{grid}}(b_k, g) \ge d_M\big((x, y), b_k\big) + d_M(b_k, g) = h(s_k)$$

Terbukti **$h(s_k) \le h^*(s_k)$** untuk semua *state* $s_k$, sehingga heuristik **admissible** dan setiap *trip* A\* dijamin menghasilkan *path cost* optimal. Karena pada kondisi `start == goal` total biaya merupakan jumlah dari masing-masing *round-trip* yang independen, penjumlahan seluruh *trip* A\* juga tetap **optimal secara global**.

---

## **4. Sumber Data dan Skenario Uji**

Data berupa **peta grid sintetis** berformat `.json` yang disimpan pada direktori `data/scenarios/` di repositori GitHub.

**Contoh Format Skenario (`scenario_01.json`):**
```json
{
  "scenario_id": "S01_lorong_15x15_5item",
  "width": 15,
  "height": 15,
  "robot_capacity": 1,
  "start": [0, 0],
  "goal": [0, 0],
  "obstacles": [[2, 2], [2, 3], [2, 4], [5, 2], [5, 3], [5, 4]],
  "items": [[3, 4], [6, 5], [10, 8], [11, 3], [13, 12]],
  "expected_reachable": true
}
```

**Distribusi Skenario Uji (5 kasus untuk M3, dikembangkan menjadi $\ge 20$ kasus untuk M4):**
1. **Gudang Terbuka & Lorong Standar ($15 \times 15$):** Kepadatan rak rendah–sedang dengan 1–5 pesanan *single-carry* untuk uji dasar *sequential trip*.
2. **Rintangan Memutar / Bentuk U ($15 \times 15$ & $20 \times 20$):** Lorong sempit dan jalan buntu untuk menguji navigasi memutar serta menganalisis kenaikan *detour ratio*.
3. **Gudang Padat Banyak Pesanan ($20 \times 20$):** Kepadatan rak tinggi dengan 5+ pesanan tersebar untuk menguji efisiensi ekspansi *node* A\* terhadap *baseline* serta beban *round-trip* AutoStore/forklift.
4. **Kasus Batas (*Edge Cases*):** Barang tepat di sebelah *drop-off*, serta kasus salah satu barang dalam antrean terblokir penuh (*unreachable*, `expected_reachable: false`) untuk memastikan algoritma mendeteksi kegagalan per *trip* secara aman tanpa mengganggu laporan.

---

## **5. Rencana Metrik Evaluasi dan *Baseline***

- ***Baseline* Pembanding:** **UCS / BFS** per *trip* untuk memvalidasi bahwa *path cost* A\* sama optimalnya dengan *uninformed search* sekaligus mengukur penghematan ekspansi *node*.
- **Metrik Evaluasi Kuantitatif (Pencarian Rute):**
  1. **Total *Path Cost* Kumulatif:** Total jumlah langkah seluruh *trip* pulang-pergi dari pesanan pertama hingga pesanan terakhir selesai diantar ke *drop-off*.
  2. ***Round-Trip Cost* & *Detour Ratio* per Item:** Jumlah langkah pulang-pergi untuk tiap pesanan $b_k$ beserta rasio pemanjangan jalur akibat rintangan ($\text{actual\_cost} / (2 \cdot d_M(g, b_k))$).
  3. **Jumlah *Node* Diekspansi:** Total *state* yang diproses dari *frontier* selama seluruh *trip* (A\* vs UCS/BFS).
  4. **Waktu Komputasi:** Durasi eksekusi pencarian (ms/detik).
  5. ***Success Rate*:** Persentase skenario dan *trip* yang berhasil menemukan solusi optimal (atau mendeteksi item *unreachable* dengan tepat).

---

## **6. Rancangan Komponen LLM (Konteks AutoStore / Forklift *Single-Carry*)**

Karena robot beroperasi dengan pola **1 barang per *trip*** (seperti *AutoStore* atau *forklift*), skrip Python terlebih dahulu menghitung seluruh metrik numerik dan mengekstrak konteks spasial untuk dikirim ke LLM. Hal ini mencegah halusinasi hitungan oleh LLM dan membuat perannya konkret (bukan sekadar tempelan).

| Komponen | Rancangan untuk Sistem AutoStore / Forklift (*Single-Carry*) |
| :--- | :--- |
| **Peran** | **Asisten Pelaporan Operasional & Diagnosa Navigasi:** mengubah log agregat banyak *trip* harian menjadi laporan manajemen, analisis pemborosan *round-trip*/*slotting*, dan diagnosa rute anomali. |
| **Input** | **JSON Agregat Harian + Konteks Anomali** (dihitung oleh Python): statistik global (total skenario & *trip*, sukses vs `unreachable`, rata-rata penghematan *node* A\* vs UCS), rincian *round-trip cost* per pesanan, `detour_ratio`, serta posisi rintangan di sekitar jalur untuk kasus memutar/`unreachable`. |
| **Proses** | 1. Python menjalankan simulasi multi-skenario A\* & UCS, menghitung metrik agregat dan menyaring skenario anomali (*detour* tertinggi & `unreachable`).<br>2. Data JSON dimasukkan ke *prompt template* dengan aturan *grounded* (wajib hanya mengutip angka/koordinat dari JSON).<br>3. LLM menyintesis pola lintas *trip* dan menyusun rekomendasi.<br>4. *(M4)* Skrip validator memeriksa kesesuaian angka output LLM terhadap JSON sumber. |
| **Output** | **Laporan Kinerja Harian Terstruktur (Bahasa Indonesia)** memuat:<br>1. **Ringkasan Eksekutif:** total pesanan selesai, total langkah bolak-balik, dan efisiensi A\* vs UCS.<br>2. **Analisis *Round-Trip* & Rekomendasi *Slotting*:** identifikasi item berbiaya langkah tertinggi beserta saran relokasi rak lebih dekat ke *drop-off* atau evaluasi kebutuhan *multi-carry batching*.<br>3. **Diagnosa Anomali:** penjelasan mengapa rute memutar pada lorong bentuk U atau penyebab item `unreachable` beserta saran tindak lanjut bagi operator gudang. |