# Final Report: Data Wrangling Hotel Booking Demand

**Final Project Data Wrangling - Sains Data ITS**
Christian Zarkasie (5052251002) & Clifton Pratomo (5052251005)

---

## 1. Pendahuluan

Data booking hotel mentah tidak dapat langsung dianalisis karena mengandung nilai kosong, baris duplikat, kategori yang tidak konsisten, nilai yang melanggar logika bisnis, dan tipe data yang salah. Proyek ini membangun pipeline data wrangling yang terdokumentasi, tervalidasi otomatis, dan dapat dijalankan ulang dari data asli, lalu memakai hasilnya untuk menjawab tiga analytical questions (AQ):

1. **AQ1:** Faktor apa yang mempengaruhi tingginya tingkat pembatalan booking, dan apakah polanya berbeda antara City Hotel dan Resort Hotel?
2. **AQ2:** Bagaimana pola musiman ADR sepanjang tahun, dan apakah berbeda antara City Hotel dan Resort Hotel?
3. **AQ3:** Segmen pasar dan negara asal mana saja yang paling banyak booking yang tidak dibatalkan, dan berapa lama menginapnya?

## 2. Data (Task A)

Dataset berasal dari Antonio, de Almeida, & Nunes (2019), terdiri dari `H1.csv` (Resort Hotel, Algarve, 40.060 baris) dan `H2.csv` (City Hotel, Lisbon, 79.330 baris). Gabungan keduanya diverifikasi identik dengan `hotels.csv` (119.390 baris × 32 kolom), sehingga pipeline dimulai dari data paling mentah (H1 dan H2).

- **Unit observasi:** 1 baris = 1 booking, tanggal kedatangan Juli 2015 - Agustus 2017.
- **Identifier:** tidak ada `booking_id`. Hal ini menjadi limitasi utama dalam menangani duplikat.
- Seluruh variabel didokumentasikan di `reports/data_dictionary.csv`, termasuk tipe target dan nilai yang diharapkan.

## 3. Data Quality Assessment (Task B)

Pemeriksaan mencakup 7 kategori dan menghasilkan **31 isu** di `reports/quality_issue_log.csv`: 16 error, 11 valid tetapi tidak biasa, dan 4 tidak ditemukan.

| Temuan utama | Keterangan |
|---|---|
| Missing values | `company` 94,31% dan `agent` 13,69% merupakan structural missing (tidak berlaku). `country` (488 baris) benar-benar hilang dan bersifat **MAR**: lebih sering kosong di Resort Hotel (1,16%) daripada City Hotel (0,03%), tetapi hubungannya lemah (Cramér's V < 0,12). |
| Hidden missing | `meal` = 'Undefined' (1.169 baris, sama dengan 'SC'), `market_segment` (2) dan `distribution_channel` (5) = 'Undefined'. |
| Duplicates | 31.994 baris (26,80%) identik. Terkonsentrasi di segmen Groups (41,61% vs 16,59% di seluruh data), grup terbesar 180 baris, dan lebih sering batal (58,39% vs 37,04%). |
| Invalid values | Booking tanpa tamu, anak tanpa dewasa, `adr` negatif, `adr` 5.400 Euro, jumlah bayi tidak realistis, dan tanggal check-out tidak konsisten. |
| Data types | Type conformity hanya 53,12%: tanggal tersimpan sebagai teks, ID sebagai angka desimal, kategori sebagai teks biasa. |

Indikator kualitas baseline: completeness 96,61%, row completeness 0,18%, uniqueness 73,20%, validity 97,61%, consistency 99,83%, type conformity 53,12%.

## 4. Cleaning dan Transformation (Task C)

### 4.1 Missing data (C1)
Tiga strategi pengisian `country` dibandingkan dengan **controlled masking experiment**: nilai yang terisi dihilangkan mengikuti pola MAR, diisi dengan tiap strategi, lalu diukur akurasinya (20 ulangan, seed 42).

| Strategi | Akurasi |
|---|---|
| S1 - Modus global | 64,55% |
| S2 - `'Unknown'` | tidak menebak |
| S3 - Modus per kelompok | 61,64% |

Kedua strategi tebakan berada di bawah ambang 80% yang ditetapkan sebelum eksperimen, sehingga dipilih **`'Unknown'`**.

### 4.2 Keputusan cleaning (C2)

| Masalah | Keputusan | Alasan |
|---|---|---|
| Duplikat | Dipertahankan | Tanpa `booking_id`, polanya konsisten dengan booking rombongan banyak kamar |
| `agent` / `company` kosong | `'No Agent'` / kolom `has_company` | Structural missing |
| `children` kosong (4 baris) | Diisi 0 | Jumlah sangat kecil |
| `meal` 'Undefined', `country` 'CN' | 'SC', 'CHN' | Standardisasi kategori |
| `distribution_channel` 'Undefined' | Modus per `market_segment` | Jalur booking ditentukan oleh segmen |
| Pelanggaran R1-R7 (435 baris) | Di-flag dan dipisahkan ke `hotels_invalid_flagged.csv` | Tidak ada data yang hilang tanpa jejak |
| Outlier `adr` yang valid | Dipertahankan | Harga musim ramai / kamar premium |

### 4.3 Transformasi dan integrasi (C3-C4)
Tujuh operasi transformasi menghasilkan 13 kolom baru, antara lain `tanggal_kedatangan`, `total_malam`, `total_tamu`, `kelompok_lead_time`, dan `nilai_booking`. Integrasi menggabungkan H1 + H2 serta membentuk dua tabel turunan, `profil_negara` (AQ3) dan `profil_bulanan` (AQ2), dengan merge yang divalidasi 1:1.

### 4.4 Sensitivity analysis (C5)
- **S-DUP:** jika duplikat dihapus, tingkat pembatalan turun dari 37,08% menjadi 27,51%.
- **S-ADR:** capping outlier `adr` hanya sedikit menurunkan rata-rata ADR dan tidak mengubah bulan puncak harga.

Hasil akhir: **118.955 baris bersih** dan **435 baris karantina**.

## 5. Validation dan Reproducibility (Task D)

Lima belas automated checks (`src/validation.py`) mencakup struktur, tipe data, missing values, domain kategori dan numerik, format kode, business rules, konsistensi variabel turunan, keunikan identifier, konservasi baris, isi karantina, struktur merge, integrasi sumber, round-trip file, dan determinisme. Hasilnya **15/15 PASS**, dan uji sisip 8 kesalahan membuktikan check benar-benar mendeteksi masalah (8/8 terdeteksi).

| Indikator | Sebelum | Sesudah |
|---|---|---|
| Completeness (sel) | 96,61% | 100% |
| Row completeness | 0,18% | 100% |
| Validity | 97,61% | 100% |
| Consistency | 99,83% | 100% |
| Type conformity | 53,12% | 100% |
| Uniqueness | 73,20% | 73,12% (duplikat sengaja dipertahankan) |

Seluruh pipeline dapat dijalankan dengan `python run_pipeline.py` dari data mentah dengan path relatif. Output skrip identik dengan output notebook (hash SHA-256), dan pipeline menghasilkan output yang sama setiap kali dijalankan.

## 6. Exploratory Data Analysis (Task E)

### AQ1: Faktor pembatalan
- Tiga faktor dengan hubungan terkuat adalah `deposit_type` (Cramér's V 0,519 City / 0,323 Resort), `lead_time` (0,324 / 0,289), dan `market_segment` (0,293 / 0,253).
- Pembatalan naik seiring `lead_time`: City Hotel dari 12,17% (0-7 hari) ke 71,10% (>365 hari), Resort Hotel dari 6,51% ke 46,62%.
- City Hotel lebih sering batal daripada Resort Hotel di setiap kelompok `lead_time` (keseluruhan 41,80% vs 27,78%).
- Seperempat pembatalan terjadi 18 hari atau kurang sebelum kedatangan di City Hotel (16 hari di Resort Hotel). Inilah pembatalan yang paling sulit digantikan tamu lain dan menjadi dasar strategi overbooking.

### AQ2: Pola musiman ADR
- Resort Hotel sangat musiman: ADR tertinggi di Agustus (183,72 Euro) dan terendah di November (50,15 Euro), sekitar 3,66 kali.
- City Hotel stabil: ADR tertinggi di Mei (123,18 Euro) dan terendah di Januari (84,72 Euro), sekitar 1,45 kali.
- Harga City Hotel mengikuti permintaan (korelasi 0,80), sedangkan harga Resort Hotel lebih ditentukan musim liburan (korelasi 0,27).
- Pada bulan yang sama, ADR naik 12-23% per tahun.

### AQ3: Segmen dan negara asal
- Online TA mencakup 47,50% booking tidak batal.
- Portugal adalah negara asal terbanyak (20.937 booking, 2,50 malam), disusul Inggris (9.650 booking, 4,97 malam), Prancis, Spanyol, dan Jerman.
- Tamu Inggris dan Irlandia menginap paling lama, terutama di Resort Hotel (sekitar 6 malam). Walaupun jumlah booking GBR kurang dari setengah PRT, nilai bookingnya mencapai hampir tiga perempat PRT (4,10 vs 5,53 juta Euro).

### Pengaruh preprocessing terhadap hasil
- **Duplikat:** jika dihapus, pembatalan City Hotel turun dari 41,80% menjadi 30,07%, dan selisih City vs Resort menyusut dari 14,02 menjadi 6,57 poin persen. Kekuatan `deposit_type` juga turun drastis (Cramér's V 0,519 → 0,187 di City Hotel), karena porsi `Non Refund` di baris duplikat hampir 3 kali lipat dibanding seluruh data (35,64% vs 12,22%). Sebaliknya, `lead_time` dan `market_segment` tetap kuat. Jadi arah kesimpulan AQ1 tetap, tetapi besar angkanya bergantung pada keputusan duplikat.
- **`adr = 0`:** mengeluarkan booking gratis menaikkan rata-rata ADR sekitar 2 Euro.
- **Capping outlier:** tidak mengubah bulan puncak ADR, sehingga kesimpulan AQ2 tidak bergantung pada keputusan ini.

## 7. Limitasi dan Potensi Bias

1. Tidak adanya `booking_id` membuat status duplikat tidak dapat dipastikan.
2. Pola `Non Refund` yang hampir 100% batal kemungkinan artefak pencatatan dari baris duplikat, bukan hubungan sebab-akibat.
3. `country` booking batal kemungkinan diisi Portugal secara default (PRT 62,3% dari booking batal tetapi hanya 28,0% dari booking tidak batal).
4. Data hanya mencakup 2 hotel di Portugal selama Juli 2015 - Agustus 2017, dan Juli-Agustus muncul 3 kali sementara bulan lain 2 kali.
5. Bias preprocessing: 435 baris dikarantina, `country` kosong diisi `'Unknown'` dan dikeluarkan dari ranking negara, serta `adr = 0` dikeluarkan dari analisis harga.
6. Analisis bersifat deskriptif; semua hubungan adalah asosiasi, bukan sebab-akibat.

## 8. Kesimpulan

Pipeline data wrangling berhasil mengubah 119.390 baris data mentah menjadi 118.955 baris data bersih yang lolos seluruh 15 validation checks, dengan seluruh keputusan terdokumentasi dan dapat dijalankan ulang dengan satu perintah. Analisis menunjukkan bahwa pembatalan terutama berkaitan dengan `lead_time` dan segmen pasar, harga Resort Hotel didorong musim sedangkan harga City Hotel didorong permintaan, dan tamu Inggris serta Irlandia memberi lama menginap paling panjang. Uji dampak preprocessing menunjukkan bahwa arah kesimpulan stabil, tetapi besar angka pembatalan dan kekuatan `deposit_type` bergantung pada cara duplikat diperlakukan.

## Referensi

Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief, 22*, 41-49. https://doi.org/10.1016/j.dib.2018.11.126

## Pernyataan Penggunaan AI

Proyek ini menggunakan bantuan AI (Claude, Anthropic) untuk membantu struktur susunan notebook dan perbaikan kode yang salah (proses eksekusi code), serta penyusunan dokumentasi & publikasi. Seluruh ide dan arah kerja berasal dari anggota kelompok, tetapi untuk kelengkapannya dibantu disempurnakan oleh AI. Kemudian, seluruh kode telah dijalankan, diperiksa, dan dipahami oleh anggota kelompok, dan semua hasil analisis berasal dari output notebook yang dijalankan dengan data asli.
