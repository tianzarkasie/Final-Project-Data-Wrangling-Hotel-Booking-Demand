# Final Project Data Wrangling: Hotel Booking Demand

> Status: **Week 14 Checkpoint** (pipeline awal). Bagian bertanda *(menyusul)* akan dilengkapi setelah Task C–F selesai.

## Anggota Kelompok

| Nama | NRP | Kontribusi |
|---|---|---|
| Christian Zarkasie | 5052251002 | Task A, Task B, Task E |
| Clifton Pratomo | 5052251005 | Task A, Task C, Task D |

## Tujuan Proyek

Menyiapkan dataset Hotel Booking Demand agar siap dianalisis melalui tahapan data gathering, data understanding, data quality assessment, cleaning, transformation, dan validation, lalu menjawab tiga analytical questions:

1. Faktor apa yang mempengaruhi tingginya tingkat pembatalan booking, dan apakah polanya berbeda antara City Hotel dan Resort Hotel?
2. Bagaimana pola musiman ADR sepanjang tahun, dan apakah berbeda antara City Hotel dan Resort Hotel?
3. Segmen pasar dan negara asal mana saja yang paling banyak booking yang tidak dibatalkan, dan berapa lama menginapnya?

## Dataset

- **Sumber:** Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets*. Data in Brief.
- **File:** `H1.csv` (Resort Hotel, 40.060 baris), `H2.csv` (City Hotel, 79.330 baris), `hotels.csv` (gabungan, 119.390 baris × 32 kolom)
- **Unit observasi:** 1 baris = 1 booking, tanggal kedatangan 2015–2017
- **Data dictionary:** [`reports/data_dictionary.csv`](reports/data_dictionary.csv)

## Struktur Repository

```
final-project-data-wrangling/
├── data/
│   ├── raw/            # H1.csv, H2.csv, hotels.csv (data asli, tidak diubah)
│   ├── interim/        # data sementara antar tahap
│   └── processed/      # data hasil cleaning dan transformation
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_quality_assessment.ipynb
│   ├── 03_cleaning_transformation.ipynb
│   ├── 04_validation_eda.ipynb          (menyusul)
│   └── 05_kaggle_publication.ipynb      (menyusul)
├── src/                # fungsi preprocessing yang dapat dipakai ulang (menyusul)
├── reports/
│   ├── data_dictionary.csv
│   ├── quality_issue_log.csv
│   └── dq_indicators_before.csv
├── figures/            # grafik dan workflow diagram
├── requirements.txt
└── README.md
```

## Metodologi

![Workflow](figures/workflow_diagram.png)

1. **Data Gathering & Understanding** (`01`): verifikasi `hotels.csv` = `H1` + `H2`, profiling, data dictionary, analytical questions.
2. **Data Quality Assessment** (`02`): pemeriksaan 7 kategori isu (data types, missing values, duplicates, inconsistent categories, invalid values, outliers, structural inconsistencies). Hasil: 31 isu di `quality_issue_log.csv`.
3. **Cleaning & Transformation** (`03`): [ringkasan langkah cleaning dan transformation].
4. **Validation** (`04`): *(menyusul)*
5. **EDA** (`04`): *(menyusul)*

## Temuan Sementara

| Indikator kualitas (sebelum preprocessing) | Nilai |
|---|---|
| Completeness (sel) | 96,61% |
| Completeness (tanpa structural missing) | 99,99% |
| Uniqueness | 73,20% |
| Validity | 97,61% |
| Consistency | 99,83% |
| Type conformity | 53,12% |

- 31.994 baris duplikat (26,80%) dipertahankan karena konsisten dengan booking rombongan. Dampaknya diuji di sensitivity analysis.
- Missing `agent` dan `company` merupakan *structural missing* (kosong karena memang tidak berlaku), bukan data hilang.
- [Temuan dari notebook 03]

## Cara Menjalankan (Reproducibility)

```bash
git clone https://github.com/[username]/[nama-repo].git
cd [nama-repo]
pip install -r requirements.txt
jupyter notebook
```

Jalankan notebook secara berurutan: `01` → `02` → `03`. Semua path bersifat relatif terhadap folder `notebooks/`.

**Google Colab:**

```python
!git clone https://github.com/[username]/[nama-repo].git
%cd [nama-repo]/notebooks
```

## Publikasi Kaggle

*(menyusul)*
