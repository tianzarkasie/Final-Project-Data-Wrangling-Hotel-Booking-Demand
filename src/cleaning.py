import re

import numpy as np
import pandas as pd

SEED = 42

bulan = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
         'August', 'September', 'October', 'November', 'December']
bulan_ke_angka = {b: i for i, b in enumerate(bulan, start=1)}
hari = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

kolom_kategori = ['hotel', 'meal', 'country', 'market_segment', 'distribution_channel',
                  'reserved_room_type', 'assigned_room_type', 'deposit_type',
                  'customer_type', 'reservation_status']
kolom_kategori_spasi = kolom_kategori + ['arrival_date_month', 'reservation_status_date']

tipe_data_target = {kolom: 'category' for kolom in kolom_kategori + ['arrival_date_month']}
tipe_data_target.update({'children': 'int64', 'agent': 'string',
                         'reservation_status_date': 'datetime64', 'has_company': 'int64'})

# Kode negara ISO alpha-2 -> ISO alpha-3
kode_negara = {'CN': 'CHN'}

# Batas nilai error (dibuktikan di C2.3)
batas_adr = 1000 # adr di atas ini dianggap salah input
rasio_bayi = 2 # maksimal 2 bayi per 1 orang dewasa (misalnya kembar)

batas_lead_time = [-1, 7, 30, 90, 180, 365, np.inf]
label_lead_time = ['0-7', '8-30', '31-90', '91-180', '181-365', '>365']


# Menggabungkan arrival_date_year, arrival_date_month (nama bulan), dan arrival_date_day_of_month
# menjadi satu kolom tanggal kedatangan (datetime). Tanggal yang tidak valid menjadi NaT.
def buat_tanggal_kedatangan(df):
  tanggal = pd.to_datetime(pd.DataFrame({
    'year': df['arrival_date_year'].to_numpy(),
    'month': df['arrival_date_month'].astype(str).map(bulan_ke_angka).to_numpy(),
    'day': df['arrival_date_day_of_month'].to_numpy()
  }), errors='coerce')
  # Pasang ulang index asli df, supaya bisa dibandingkan/digabung dengan kolom lain di df
  return pd.Series(tanggal.to_numpy(), index=df.index)


# Mengecek setiap baris terhadap 6 aturan error (R1-R6).
# Hasilnya tabel True/False: True = baris melanggar aturan tersebut.
# Dipakai untuk menghitung pelanggaran (C0.2, C6.1) dan memisahkan baris error ke file karantina (C2.3).
def aturan_invalid(df):
  jumlah_anak = df['children'].fillna(0) + df['babies']
  total_tamu = df['adults'] + jumlah_anak
  total_malam = df['stays_in_weekend_nights'] + df['stays_in_week_nights']
  tanggal_datang = buat_tanggal_kedatangan(df).to_numpy()
  tanggal_status = pd.to_datetime(df['reservation_status_date'], errors='coerce').to_numpy()
  tanggal_checkout = tanggal_datang + pd.to_timedelta(total_malam, unit='D').to_numpy()
  is_checkout = df['reservation_status'].astype(str) == 'Check-Out'
  return pd.DataFrame({
    'R1_total_tamu_0': total_tamu == 0,
    'R2_anak_tanpa_dewasa': (df['adults'] == 0) & (jumlah_anak > 0),
    'R3_adr_negatif': df['adr'] < 0,
    'R4_adr_ekstrem': df['adr'] > batas_adr,
    'R5_bayi_tidak_realistis': (df['adults'] > 0) & (df['babies'] > rasio_bayi * df['adults']),
    'R6_tgl_checkout_tidak_konsisten': is_checkout & (tanggal_status != tanggal_checkout),
  }, index=df.index)


# Menyederhanakan nama tipe data: 'datetime64[ns]' / 'datetime64[us]' -> 'datetime64'
# supaya pengecekan tipe data tidak salah hanya karena beda versi pandas.
def tipe_sederhana(dtype):
  teks = str(dtype)
  return 'datetime64' if teks.startswith('datetime64') else teks


# Menghitung jumlah setiap masalah kualitas data (missing, duplikat, kategori tidak konsisten,
# pelanggaran R1-R6, kondisi valid V1-V3, dan kolom dengan tipe data salah).
# Dijalankan pada data mentah (C0.2) dan data bersih (C6.1) untuk membuktikan perbaikan.
def profil_kualitas(df):
  pelanggaran = aturan_invalid(df)
  total_malam = df['stays_in_weekend_nights'] + df['stays_in_week_nights']
  tanggal_datang = buat_tanggal_kedatangan(df)
  country = df['country'].astype(str)
  tipe_tidak_sesuai = sum(1 for kolom, target in tipe_data_target.items()
                          if kolom not in df.columns or tipe_sederhana(df[kolom].dtype) != target)
  profil = {
    'Missing children': df['children'].isna().sum(),
    'Missing country': df['country'].isna().sum(),
    'Missing agent': df['agent'].isna().sum(),
    'Missing company (kolom tersedia)': df['company'].isna().sum() if 'company' in df.columns else 0,
    'Exact duplicates': df.duplicated().sum(),
    "meal = 'Undefined'": (df['meal'].astype(str) == 'Undefined').sum(),
    "market_segment = 'Undefined'": (df['market_segment'].astype(str) == 'Undefined').sum(),
    "distribution_channel = 'Undefined'": (df['distribution_channel'].astype(str) == 'Undefined').sum(),
    "country bukan kode 3 huruf": (df['country'].notna() & ~country.str.fullmatch(r'[A-Z]{3}|Unknown')).sum(),
  }
  profil.update(pelanggaran.sum().to_dict())
  profil.update({
    'V1_adr_0_non_complementary': ((df['adr'] == 0) & (df['market_segment'].astype(str) != 'Complementary')).sum(),
    'V2_checkout_0_malam': ((df['reservation_status'].astype(str) == 'Check-Out') & (total_malam == 0)).sum(),
    'V3_week_number_beda_ISO': (tanggal_datang.dt.isocalendar().week.astype(float).to_numpy()
                                != df['arrival_date_week_number'].to_numpy()).sum(),
    'Kolom dengan tipe data tidak sesuai target': tipe_tidak_sesuai,
  })
  return pd.Series(profil, name='jumlah').astype('int64')


# Mengisi country yang kosong dengan salah satu dari 3 strategi:
# 'unknown'-> diisi label 'Unknown'
# 'modus'-> diisi negara terbanyak di seluruh data
# 'modus_grup'-> diisi negara terbanyak di kelompok hotel x market_segment x distribution_channel yang sama (jika kelompoknya tidak punya data, pakai modus global)
def isi_missing_country(df, strategi='unknown', kolom_grup=('hotel', 'market_segment', 'distribution_channel')):
  hasil = df.copy()
  kosong = hasil['country'].isna()
  if kosong.sum() == 0:
    return hasil
  modus_global = hasil['country'].mode().iloc[0]

  if strategi == 'unknown':
    hasil.loc[kosong, 'country'] = 'Unknown'
  elif strategi == 'modus':
    hasil.loc[kosong, 'country'] = modus_global
  elif strategi == 'modus_grup':
    kolom = list(kolom_grup)
    modus_per_grup = (hasil.loc[~kosong].groupby(kolom, observed=True)['country']
                      .agg(lambda s: s.mode().iloc[0]).rename('country_isi').reset_index())
    isian = hasil.loc[kosong, kolom].merge(modus_per_grup, on=kolom, how='left')['country_isi']
    hasil.loc[kosong, 'country'] = isian.fillna(modus_global).to_numpy()
  else:
    raise ValueError(f"strategi tidak dikenal: {strategi}")
  return hasil


# Menangani missing di semua kolom sekaligus:
# children -> modus (0), agent -> 'No Agent' (tipe string),
# company -> diganti indikator has_company lalu di-drop, country -> sesuai strategi hasil C1.
def tangani_missing(df, strategi_country='unknown'):
  hasil = df.copy()
  # children: isi modus (0)
  hasil['children'] = hasil['children'].fillna(hasil['children'].mode().iloc[0])
  # agent: structural missing -> label 'No Agent'
  hasil['agent'] = hasil['agent'].astype('Int64').astype('string').fillna('No Agent')
  # company: structural missing -> 0 = tidak ada, 1 = ada
  hasil['has_company'] = hasil['company'].notna().astype('int64')
  hasil = hasil.drop(columns='company')
  # country: strategi hasil perbandingan C1
  hasil = isi_missing_country(hasil, strategi=strategi_country)
  return hasil


# Menangani exact duplicates. Default dipertahankan (dianggap booking rombongan).
def tangani_duplikat(df, hapus_duplikat=False):
  return df.drop_duplicates(keep='first').copy() if hapus_duplikat else df.copy()


# menghapus spasi di awal/akhir semua kolom teks dan mengubah country serta kode kamar menjadi huruf kapital.
# Pengaman jika data dibaca dari H1/H2 yang masih punya trailing space.
def normalisasi_teks(df):
  hasil = df.copy()
  for kolom in kolom_kategori_spasi:
    if kolom in hasil.columns:
      hasil[kolom] = hasil[kolom].where(hasil[kolom].isna(), hasil[kolom].astype(str).str.strip())
  for kolom in ['country', 'reserved_room_type', 'assigned_room_type']:
    hasil[kolom] = hasil[kolom].where(hasil[kolom].isna(), hasil[kolom].astype(str).str.upper())
  return hasil


# meal 'Undefined' -> 'SC', country 'CN' -> 'CHN',
# mengeluarkan baris market_segment 'Undefined' (dicatat sebagai R7 dan masuk file karantina di bersihkan_data),
# dan mengisi distribution_channel 'Undefined' dengan modus di market_segment yang sama.
def standarisasi_kategori(df):
  hasil = normalisasi_teks(df)
  hasil['meal'] = hasil['meal'].replace('Undefined', 'SC')
  hasil['country'] = hasil['country'].replace(kode_negara)
  # market_segment Undefined: tidak ada dasar imputasi -> dikeluarkan (masuk karantina sebagai R7)
  hasil = hasil[hasil['market_segment'] != 'Undefined'].copy()
  # distribution_channel Undefined: modus per market_segment
  undefined = hasil['distribution_channel'] == 'Undefined'
  modus_channel = (hasil.loc[~undefined].groupby('market_segment')['distribution_channel']
                   .agg(lambda s: s.mode().iloc[0]))
  hasil.loc[undefined, 'distribution_channel'] = hasil.loc[undefined, 'market_segment'].map(modus_channel)
  return hasil


# Membentuk tabel karantina: mengambil baris yang melanggar dari data asli (nilai mentah, sebelum
# standardisasi/imputasi), lalu menambahkan kolom flag audit:
# index_baris_raw, is_invalid, jumlah_pelanggaran, kode_pelanggaran (mis. 'R1;R6'), detail_pelanggaran.
# pelanggaran = tabel True/False (baris x aturan) dengan index yang sama seperti df_asli.
def buat_tabel_karantina(df_asli, pelanggaran):
  flag = pelanggaran.loc[pelanggaran.any(axis=1)]
  karantina = df_asli.loc[flag.index].copy()
  kode_aturan = [kolom.split('_')[0] for kolom in flag.columns]
  nama_aturan = list(flag.columns)

  karantina.insert(0, 'index_baris_raw', karantina.index)
  karantina['is_invalid'] = True
  karantina['jumlah_pelanggaran'] = flag.sum(axis=1).astype('int64')
  karantina['kode_pelanggaran'] = [';'.join(k for k, f in zip(kode_aturan, baris) if f) for baris in flag.to_numpy()]
  karantina['detail_pelanggaran'] = [';'.join(n for n, f in zip(nama_aturan, baris) if f) for baris in flag.to_numpy()]
  return karantina.sort_index()


# Menandai (flag) baris yang melanggar minimal satu aturan error R1-R6, lalu memisahkannya:
# - df_valid    : baris yang lolos seluruh aturan (lanjut ke data analisis utama)
# - df_invalid  : baris yang melanggar, dalam bentuk tabel karantina (nilai dari df_asli + kolom flag)
# - pelanggaran : tabel True/False lengkap per aturan (dipakai untuk log dan untuk digabung dengan R7)
# df_asli diisi data mentah supaya file karantina berisi nilai asli; jika kosong, dipakai df itu sendiri.
def flag_dan_pisah_invalid(df, df_asli=None):
  pelanggaran = aturan_invalid(df)
  df_valid = df.loc[~pelanggaran.any(axis=1)].copy()
  df_invalid = buat_tabel_karantina(df if df_asli is None else df_asli, pelanggaran)
  return df_valid, df_invalid, pelanggaran


# Menghitung batas atas outlier adr per hotel dengan metode IQR (Q3 + 1.5 x IQR).
# Dihitung per hotel karena harga City Hotel dan Resort Hotel berbeda.
def batas_atas_adr(df, k=1.5):
  kuartil = df.groupby('hotel', observed=True)['adr'].quantile([0.25, 0.75]).unstack()
  return kuartil[0.75] + k * (kuartil[0.75] - kuartil[0.25])


# Menangani outlier adr yang valid dengan 3 pilihan metode:
# pertahankan-> tidak diubah (default, karena harga musim ramai itu nyata)
# capping-> nilai di atas batas diganti dengan nilai batas
# hapus-> baris di atas batas dihapus
# Pilihan selain default dipakai untuk pembanding di sensitivity analysis (C5).
def tangani_outlier_adr(df, metode='pertahankan', k=1.5):
  hasil = df.copy()
  if metode == 'pertahankan':
    return hasil
  batas = hasil['hotel'].map(batas_atas_adr(hasil, k)).astype(float)
  if metode == 'capping':
    hasil['adr'] = hasil['adr'].where(hasil['adr'] <= batas, batas)
  elif metode == 'hapus':
    hasil = hasil[hasil['adr'] <= batas].copy()
  else:
    raise ValueError(f"metode tidak dikenal: {metode}")
  return hasil


# Mengubah tipe data sesuai data dictionary: tanggal status -> datetime, children -> int64,
# agent -> string, 10 kolom kategorikal -> category, bulan -> category berurutan (Jan-Des).
def konversi_tipe(df):
  hasil = df.copy()
  hasil['reservation_status_date'] = pd.to_datetime(hasil['reservation_status_date'], format='%Y-%m-%d')
  hasil['children'] = hasil['children'].astype('int64')
  hasil['agent'] = hasil['agent'].astype('string')
  for kolom in kolom_kategori:
    hasil[kolom] = hasil[kolom].astype('category')
  hasil['arrival_date_month'] = pd.Categorical(hasil['arrival_date_month'], categories=bulan, ordered=True)
  return hasil


# Menjalankan seluruh langkah cleaning secara berurutan dan mencatat jumlah baris tiap langkah.
# Baris yang melanggar aturan (R1-R6 dan R7 market_segment Undefined) tidak dihapus permanen,
# tetapi dikumpulkan ke df_invalid (tabel karantina berisi nilai asli + kolom flag).
# Mengembalikan: data bersih, data karantina, dan log langkah.
def bersihkan_data(df_raw, hapus_duplikat=False, strategi_country='unknown', metode_outlier_adr='pertahankan'):
  log = []
  # Fungsi bantu: mencatat jumlah baris sebelum/sesudah setiap langkah ke dalam log
  def catat(langkah, sebelum, sesudah, keterangan=''):
    log.append({'langkah': langkah, 'baris_sebelum': sebelum, 'baris_sesudah': sesudah,
                'baris_dikeluarkan': sebelum - sesudah, 'keterangan': keterangan})

  df = df_raw.copy()
  n = len(df); df = tangani_duplikat(df, hapus_duplikat)
  catat('1. Duplikat', n, len(df), 'dihapus (skenario C5)' if hapus_duplikat else 'dipertahankan (booking rombongan)')

  n = len(df); df_sebelum = df
  df = standarisasi_kategori(df)
  idx_segmen_undefined = df_sebelum.index.difference(df.index)      # baris market_segment 'Undefined' (R7)
  catat('2. Standarisasi kategori', n, len(df),
        f"meal Undefined->SC, CN->CHN, market_segment Undefined dipisah ke karantina (R7={len(idx_segmen_undefined)})")

  n = len(df); df = tangani_missing(df, strategi_country)
  catat('3. Missing values', n, len(df), f"children->0, agent->'No Agent', company->has_company, country={strategi_country}")

  n = len(df); df, _, pelanggaran = flag_dan_pisah_invalid(df)
  jumlah_invalid = pelanggaran.sum()
  catat('4. Invalid values (flag & karantina)', n, len(df),
        'Dipisah ke file karantina: ' + '; '.join(f"{k}={v}" for k, v in jumlah_invalid.items() if v > 0))

  # Gabungkan pelanggaran R1-R6 dengan R7, lalu bentuk tabel karantina dari nilai asli df_raw
  pelanggaran = pelanggaran.reindex(pelanggaran.index.union(idx_segmen_undefined), fill_value=False)
  pelanggaran['R7_market_segment_undefined'] = pelanggaran.index.isin(idx_segmen_undefined)
  df_invalid = buat_tabel_karantina(df_raw, pelanggaran)

  n = len(df); df = tangani_outlier_adr(df, metode_outlier_adr)
  catat('5. Outlier adr', n, len(df), metode_outlier_adr)

  n = len(df); df = konversi_tipe(df)
  catat('6. Konversi tipe data', n, len(df), 'datetime, int64, string, category')

  return df.reset_index(drop=True), df_invalid.reset_index(drop=True), pd.DataFrame(log)
