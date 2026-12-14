# Final Project Data Wrangling: Hotel Booking Demand

Proyek ini menyiapkan dataset **Hotel Booking Demand** dari data mentah sampai siap dianalisis, melalui tahapan data understanding, quality assessment, cleaning, transformation, validation, dan exploratory data analysis. Seluruh proses terdokumentasi, tervalidasi otomatis, dan dapat dijalankan ulang dari data asli dengan satu perintah.

- **Kaggle Notebook:** [`Hotel Booking Demand - Data Wrangling`](https://www.kaggle.com/code/christianzarkasie/hotel-booking-demand-data-wrangling-fiks)
- **Final report:** [`reports/final_report.md`](reports/final_report.md)

## Anggota Kelompok

| Nama | NRP | Kontribusi |
|---|---|---|
| Christian Zarkasie | 5052251002 | Task A, Task B (quality assessment, issue log, indikator kualitas), Task E (EDA dan interpretasi), Task F |
| Clifton Pratomo | 5052251005 | Task A, Task C (cleaning, transformation, integrasi, sensitivity analysis), Task D (validation dan reproducibility), Task F |

## Tujuan Proyek

1. Menyiapkan data booking hotel yang berisi missing values, duplikat, kategori tidak konsisten, nilai tidak valid, dan tipe data yang salah menjadi dataset yang bersih, tervalidasi, dan terdokumentasi.
2. Memakai data hasil preprocessing untuk menjawab tiga analytical questions:

| AQ | Pertanyaan |
|---|---|
| AQ1 | Faktor apa yang mempengaruhi tingginya tingkat pembatalan booking, dan apakah polanya berbeda antara City Hotel dan Resort Hotel? |
| AQ2 | Bagaimana pola musiman ADR sepanjang tahun, dan apakah berbeda antara City Hotel dan Resort Hotel? |
| AQ3 | Segmen pasar dan negara asal mana saja yang paling banyak booking yang tidak dibatalkan, dan berapa lama menginapnya? |

## Dataset

- **Sumber:** Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief, 22*, 41–49. https://doi.org/10.1016/j.dib.2018.11.126
- **Akses data asli:** file tersedia sebagai lampiran artikel open access di atas, dan disertakan di folder [`data/raw/`](data/raw/) repository ini tanpa diubah.

| File | Isi | Ukuran |
|---|---|---|
| `H1.csv` | Resort Hotel (Algarve, Portugal) | 40.060 baris |
| `H2.csv` | City Hotel (Lisbon, Portugal) | 79.330 baris |
| `hotels.csv` | Gabungan H1 + H2 | 119.390 baris × 32 kolom |

- **Unit observasi:** 1 baris = 1 booking, tanggal kedatangan Juli 2015 – Agustus 2017.
- **Identifier:** tidak ada `booking_id`, sehingga tidak ada identifier unik per booking.
- **Data dictionary:** [`reports/data_dictionary.csv`](reports/data_dictionary.csv)

## Struktur Repository

```
Final-Project-Data-Wrangling-Hotel-Booking-Demand/
├── data/
│   ├── raw/                  # H1.csv, H2.csv, hotels.csv (data asli, tidak diubah)
│   ├── interim/              # data sementara antar tahap
│   └── processed/            # hasil pipeline: hotels_clean.csv, hotels_invalid_flagged.csv,
│                             # profil_negara.csv, profil_bulanan.csv, log_langkah_preprocessing.csv
├── notebooks/
│   ├── 01_data_understanding.ipynb       # Task A
│   ├── 02_quality_assessment.ipynb       # Task B
│   ├── 03_cleaning_transformation.ipynb  # Task C
│   ├── 04_validation_eda.ipynb           # Task D dan Task E
│   └── 05_kaggle_publication.ipynb       # Task F (versi Kaggle)
├── src/
│   ├── cleaning.py           # fungsi cleaning (Task C1–C2)
│   ├── transformation.py     # fungsi transformasi, integrasi, pipeline lengkap (Task C3–C5)
│   └── validation.py         # 15 automated validation checks dan indikator kualitas (Task D)
├── reports/
│   ├── data_dictionary.csv / .xlsx
│   ├── quality_issue_log.csv / .xlsx     # 31 isu kualitas data (Task B)
│   ├── quality_issue_log_final.csv       # issue log + keputusan final (Task C)
│   ├── dq_indicators_before.csv          # indikator kualitas sebelum preprocessing
│   ├── hasil_validasi.csv                # hasil 15 validation checks (Task D)
│   ├── quality_comparison.csv            # indikator kualitas sebelum vs sesudah
│   ├── eda_*.csv                         # tabel ringkasan Task E
│   └── final_report.md                   # laporan proyek
├── figures/                  # workflow diagram dan visualisasi
├── run_pipeline.py           # menjalankan seluruh pipeline + validasi dengan satu perintah
├── requirements.txt
└── README.md
```

## Metodologi

![Workflow](figures/workflow_diagram.png)

| Task | Notebook | Ringkasan |
|---|---|---|
| **A. Data Gathering & Understanding** | `01` | Verifikasi `H1 + H2 = hotels.csv`, identifikasi unit observasi dan tipe variabel, profiling, data dictionary, business rules, dan 3 analytical questions. |
| **B. Data Quality Assessment** | `02` | Pemeriksaan 7 kategori isu (missing values, duplicates, data types, inconsistent categories, invalid values, outliers, structural inconsistencies). Hasilnya 31 isu tercatat di issue log (16 error, 11 valid tetapi tidak biasa, 4 tidak ditemukan) dan 7 indikator kualitas baseline. Missing `country` diuji dengan Cramér's V dan bersifat MAR. |
| **C. Cleaning & Transformation** | `03` | **C1:** 3 strategi pengisian `country` dibandingkan dengan controlled masking experiment (20 ulangan); dipilih `'Unknown'` karena akurasi tebakan hanya 62–65%. **C2:** duplikat dipertahankan (konsisten dengan booking rombongan), kategori distandardisasi, tipe data dikonversi, dan 435 baris yang melanggar aturan R1–R7 di-flag dan dipisahkan ke file karantina. **C3:** 7 operasi transformasi, termasuk 13 fitur baru. **C4:** integrasi H1 + H2 dan 2 tabel turunan (`profil_negara`, `profil_bulanan`). **C5:** sensitivity analysis untuk keputusan duplikat (S-DUP) dan outlier `adr` (S-ADR). |
| **D. Validation & Reproducibility** | `04` | 15 automated checks (struktur, tipe data, domain, business rules, variabel turunan, identifier, konservasi baris, karantina, integrasi, round-trip, determinisme). Indikator kualitas dibandingkan sebelum vs sesudah. Output `run_pipeline.py` terbukti identik dengan output notebook (hash SHA-256). |
| **E. EDA & Interpretation** | `04` | Menjawab 3 AQ dengan visualisasi dan tabel ringkasan, menguji dampak keputusan preprocessing terhadap hasil, serta membahas limitasi dan bias. |
| **F. Dokumentasi & Publikasi** | `05` | Repository GitHub dan Kaggle Notebook. |

### Keputusan Utama

| Masalah | Keputusan | Alasan |
|---|---|---|
| Duplikat 31.994 baris | Dipertahankan | Tidak ada `booking_id`, dan polanya konsisten dengan booking rombongan (Groups 41,61% vs 16,59%) |
| `country` kosong (488) | Diisi `'Unknown'` | Akurasi tebakan metode lain hanya 62–65% |
| 435 baris tidak valid (R1–R7) | Dikarantina, tidak dihapus | Data asli tetap bisa ditelusuri |
| `adr = 0` | Dikeluarkan dari analisis harga | Booking gratis bukan harga sebenarnya |
| Outlier `adr` | Tidak di capping | Sensitivity analysis menunjukkan bulan puncak ADR tidak berubah |

## Hasil Validasi dan Kualitas Data

**15/15 validation checks PASS.** Perbandingan indikator kualitas:

| Indikator | Sebelum | Sesudah |
|---|---|---|
| Completeness (sel) | 96,61% | 100% |
| Completeness (tanpa structural missing) | 99,99% | 100% |
| Row completeness | 0,18% | 100% |
| Uniqueness | 73,20% | 73,12%* |
| Validity | 97,61% | 100% |
| Consistency | 99,83% | 100% |
| Type conformity | 53,12% | 100% |

\* Uniqueness sengaja tidak dinaikkan karena baris duplikat dipertahankan sebagai booking rombongan.

File lengkap: [`hasil_validasi.csv`](reports/hasil_validasi.csv) · [`quality_comparison.csv`](reports/quality_comparison.csv) · [`quality_issue_log.csv`](reports/quality_issue_log.csv)

## Temuan Utama

1. **AQ1 – Pembatalan:** pembatalan paling kuat berkaitan dengan `lead_time`, `market_segment`, dan `deposit_type`. Semakin jauh hari booking dilakukan, semakin tinggi pembatalannya (City Hotel: 12,17% untuk 0–7 hari, 71,10% untuk >365 hari). City Hotel lebih sering batal daripada Resort Hotel di setiap kelompok `lead_time` (41,80% vs 27,78%).
2. **AQ2 – Harga musiman:** ADR Resort Hotel memuncak di Agustus (183,72 Euro), sekitar 3,66 kali November (50,15 Euro). City Hotel jauh lebih stabil (Mei 123,18 vs Januari 84,72 Euro, 1,45 kali), dan harganya bergerak mengikuti permintaan (korelasi 0,80 vs 0,27 di Resort Hotel).
3. **AQ3 – Segmen dan negara:** Online TA mencakup 47,50% booking tidak batal, dan Portugal adalah negara asal terbanyak (20.937 booking, rata-rata 2,50 malam). Tamu Inggris (4,97 malam) dan Irlandia (5,27 malam) menginap paling lama.
4. **Pengaruh preprocessing:** jika duplikat dihapus, tingkat pembatalan City Hotel turun dari 41,80% menjadi 30,07%, dan kekuatan `deposit_type` turun drastis (Cramér's V 0,519 → 0,187 di City Hotel). Kesimpulan bahwa City Hotel lebih sering batal serta peran `lead_time` dan `market_segment` tetap berlaku di kedua versi.

**Limitasi utama:** tidak ada `booking_id`, sehingga duplikat tidak bisa dipastikan sebagai booking rombongan atau data dobel; pola `Non Refund` yang hampir 100% batal kemungkinan artefak pencatatan; data hanya mencakup 2 hotel di Portugal (2015–2017); dan analisis bersifat deskriptif (asosiasi, bukan sebab-akibat). Pembahasan lengkap ada di notebook `04` bagian E5–E7 dan di final report.

## Cara Menjalankan (Reproducibility)

**1. Menjalankan seluruh pipeline dengan satu perintah**

```bash
git clone https://github.com/tianzarkasie/Final-Project-Data-Wrangling-Hotel-Booking-Demand.git
cd Final-Project-Data-Wrangling-Hotel-Booking-Demand
pip install -r requirements.txt
python run_pipeline.py
```

Skrip ini membaca `data/raw/H1.csv` dan `H2.csv`, menjalankan seluruh preprocessing, menyimpan hasil ke `data/processed/`, menjalankan validation checks, dan menyimpan hasilnya ke `reports/hasil_validasi.csv`. Skrip keluar dengan kode 1 jika ada check yang FAIL.

**2. Menjalankan notebook**

Jalankan notebook di folder `notebooks/` secara berurutan: `01` → `02` → `03` → `04`. Semua path bersifat relatif terhadap folder `notebooks/` (`../data/raw`, `../reports`, `../src`).

**3. Google Colab**

Setiap notebook memiliki cell setup yang otomatis meng-clone repository dan berpindah ke folder `notebooks/` saat dijalankan di Colab. Cukup buka notebook dari GitHub lewat *File → Open notebook → GitHub*, lalu *Runtime → Run all*.

**Dependensi:** Python ≥ 3.10, pandas ≥ 2.1, numpy, matplotlib, scipy, openpyxl, jinja2 (lengkapnya di [`requirements.txt`](requirements.txt)). Diuji dengan Python 3.13 dan pandas 3.0.

## Publikasi Kaggle

Notebook ringkasan seluruh proyek dipublikasikan di Kaggle: [`Hotel Booking Demand - Data Wrangling`](https://www.kaggle.com/code/christianzarkasie/hotel-booking-demand-data-wrangling-fiks)

Versi notebooknya ada di [`notebooks/05_kaggle_publication.ipynb`](notebooks/05_kaggle_publication.ipynb).

## Pernyataan Penggunaan AI

Proyek ini menggunakan bantuan AI (Claude, Anthropic) untuk membantu struktur susunan notebook dan perbaikan kode yang salah (proses eksekusi code), serta penyusunan dokumentasi & publikasi. Seluruh ide dan arah kerja berasal dari anggota kelompok, tetapi untuk kelengkapannya dibantu disempurnakan oleh AI. Kemudian, seluruh kode telah dijalankan, diperiksa, dan dipahami oleh anggota kelompok, dan semua hasil analisis berasal dari output notebook yang dijalankan dengan data asli.
