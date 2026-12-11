import re

import numpy as np
import pandas as pd

from cleaning import *

kolom_onehot = ['hotel', 'meal', 'market_segment', 'distribution_channel', 'deposit_type', 'customer_type']
kolom_skala = ['lead_time', 'adr']


# Menambahkan kolom fitur baru (feature construction & date/time transformation):
# tanggal_kedatangan, bulan/tahun-bulan/hari kedatangan, jarak hari pembatalan ke kedatangan,
# total_malam, total_tamu, membawa_anak, kamar_berubah, adr_nol, nilai_booking, kelompok_lead_time.
def tambah_fitur(df):
  hasil = df.copy()
  hasil['tanggal_kedatangan'] = buat_tanggal_kedatangan(hasil)
  hasil['bulan_kedatangan_angka'] = hasil['tanggal_kedatangan'].dt.month.astype('int64')
  hasil['tahun_bulan_kedatangan'] = hasil['tanggal_kedatangan'].dt.to_period('M').astype(str)
  hasil['hari_kedatangan'] = pd.Categorical(hasil['tanggal_kedatangan'].dt.day_name(), categories=hari, ordered=True)
  hasil['hari_status_sebelum_kedatangan'] = (hasil['tanggal_kedatangan'] - hasil['reservation_status_date']).dt.days
  hasil['total_malam'] = hasil['stays_in_weekend_nights'] + hasil['stays_in_week_nights']
  hasil['total_tamu'] = hasil['adults'] + hasil['children'] + hasil['babies']
  hasil['membawa_anak'] = ((hasil['children'] + hasil['babies']) > 0).astype('int64')
  hasil['kamar_berubah'] = (hasil['reserved_room_type'].astype(str) != hasil['assigned_room_type'].astype(str)).astype('int64')
  hasil['adr_nol'] = (hasil['adr'] == 0).astype('int64')
  hasil['nilai_booking'] = hasil['adr'] * hasil['total_malam']
  hasil['kelompok_lead_time'] = pd.cut(hasil['lead_time'], bins=batas_lead_time, labels=label_lead_time, ordered=True)
  return hasil


# Encoding & scaling: mengubah data menjadi tabel angka siap untuk korelasi/model.
# One-hot untuk kategori nominal, ordinal untuk bulan & kelompok_lead_time,
# robust scaling (x - median) / IQR untuk lead_time dan adr.
def buat_matriks_model(df):
  X = df[kolom_onehot + kolom_skala + ['arrival_date_month', 'kelompok_lead_time', 'total_malam', 'total_tamu',
         'is_repeated_guest', 'previous_cancellations', 'booking_changes', 'membawa_anak', 'has_company',
         'required_car_parking_spaces', 'total_of_special_requests', 'is_canceled']].copy()
  X['arrival_date_month'] = X['arrival_date_month'].cat.codes + 1
  X['kelompok_lead_time'] = X['kelompok_lead_time'].cat.codes
  for kolom in kolom_skala:
    iqr = X[kolom].quantile(0.75) - X[kolom].quantile(0.25)
    X[kolom + '_scaled'] = (X[kolom] - X[kolom].median()) / iqr
  X = X.drop(columns=kolom_skala)
  return pd.get_dummies(X, columns=kolom_onehot, drop_first=True, dtype='int64')


# Mengubah nama kolom dari PascalCase (format file H1/H2) ke snake_case (format hotels.csv)
def pascal_ke_snake(nama):
  return re.sub(r'(?<!^)(?=[A-Z][a-z])', '_', nama).lower()


# Membaca H1 (Resort Hotel) dan H2 (City Hotel), menggabungkan vertikal, dan menormalisasi
# format ekspor database (PascalCase -> snake_case, trailing space, teks 'NULL' -> NaN, kolom angka).
def gabung_sumber(path_h1, path_h2):
  bagian = []
  for lokasi, hotel in [(path_h1, 'Resort Hotel'), (path_h2, 'City Hotel')]:
    data = pd.read_csv(lokasi)
    data.insert(0, 'hotel', hotel)
    bagian.append(data)
  df = pd.concat(bagian, ignore_index=True)
  df.columns = [pascal_ke_snake(kolom) for kolom in df.columns]
  for kolom in df.columns:
    if not pd.api.types.is_numeric_dtype(df[kolom]):
      df[kolom] = df[kolom].astype(str).str.strip().replace({'NULL': np.nan, 'nan': np.nan})
  for kolom in ['agent', 'company', 'children']:
    df[kolom] = pd.to_numeric(df[kolom])
  return df


# Mengecek hasil merge: keunikan kunci, jumlah baris, dan pasangan left/right.
def cek_merge(hasil_merge, tabel_kiri, kunci, how='left'):
  cek = {
    'kunci unik di hasil merge': not hasil_merge.duplicated(kunci).any(),
    'jumlah baris = tabel kiri': len(hasil_merge) == len(tabel_kiri) if how == 'left' else True,
    'tidak ada kunci yang hanya ada di tabel kanan': (hasil_merge['_merge'] == 'right_only').sum() == 0,
  }
  cek['baris tanpa pasangan (left_only)'] = int((hasil_merge['_merge'] == 'left_only').sum())
  return pd.Series(cek, name='hasil')


# Membuat profil negara dengan menggabungkan (merge 1:1) statistik seluruh booking dan statistik menginap.
def buat_profil_negara(df, minimal_booking=100):
  data = df[df['country'].astype(str) != 'Unknown']
  booking_per_negara = (data.groupby('country', observed=True)
                        .agg(jumlah_booking=('is_canceled', 'size'), jumlah_batal=('is_canceled', 'sum'))
                        .reset_index())
  booking_per_negara['tingkat_batal_persen'] = booking_per_negara['jumlah_batal'] / booking_per_negara['jumlah_booking'] * 100

  menginap = data[data['is_canceled'] == 0]
  menginap_per_negara = (menginap.groupby('country', observed=True)
                         .agg(jumlah_menginap=('is_canceled', 'size'), rata2_malam=('total_malam', 'mean'),
                              rata2_adr=('adr', 'mean'), total_nilai_booking=('nilai_booking', 'sum'))
                         .reset_index())

  profil = booking_per_negara.merge(menginap_per_negara, on='country', how='left',
                                    validate='one_to_one', indicator=True)
  hasil_cek = cek_merge(profil, booking_per_negara, ['country'])
  kolom_isi = ['jumlah_menginap', 'rata2_malam', 'rata2_adr', 'total_nilai_booking']
  profil[kolom_isi] = profil[kolom_isi].fillna(0)
  profil = profil.drop(columns='_merge')
  profil['porsi_menginap_persen'] = profil['jumlah_menginap'] / profil['jumlah_menginap'].sum() * 100
  profil['ranking_menginap'] = profil['jumlah_menginap'].rank(method='min', ascending=False).astype(int)
  profil['pasar_utama'] = (profil['jumlah_booking'] >= minimal_booking).astype('int64')
  return profil.sort_values('ranking_menginap').reset_index(drop=True), booking_per_negara, menginap_per_negara, hasil_cek


# Membuat profil bulanan per hotel dengan menggabungkan (merge 1:1) permintaan bulanan dan ADR bulanan.
def buat_profil_bulanan(df):
  kunci = ['hotel', 'tahun_bulan_kedatangan']
  permintaan_bulanan = (df.groupby(kunci, observed=True)
                        .agg(arrival_date_month=('arrival_date_month', 'first'),
                             jumlah_booking=('is_canceled', 'size'), tingkat_batal=('is_canceled', 'mean'))
                        .reset_index())
  permintaan_bulanan['tingkat_batal_persen'] = permintaan_bulanan.pop('tingkat_batal') * 100

  berbayar = df[(df['is_canceled'] == 0) & (df['adr'] > 0)]
  adr_bulanan = (berbayar.groupby(kunci, observed=True)
                 .agg(rata2_adr=('adr', 'mean'), median_adr=('adr', 'median'),
                      jumlah_menginap_berbayar=('adr', 'size'))
                 .reset_index())

  profil = permintaan_bulanan.merge(adr_bulanan, on=kunci, how='left', validate='one_to_one', indicator=True)
  hasil_cek = cek_merge(profil, permintaan_bulanan, kunci)
  profil = profil.drop(columns='_merge')
  return profil, permintaan_bulanan, adr_bulanan, hasil_cek


# Menjalankan seluruh pipeline preprocessing (cleaning + karantina invalid + penambahan fitur) sekaligus.
def jalankan_pipeline(df_raw, **parameter):
  df, df_invalid_out, log = bersihkan_data(df_raw, **parameter)
  return tambah_fitur(df), df_invalid_out, log


# Menghitung metrik utama untuk AQ1, AQ2, dan AQ3 sebagai dasar pembandingan antar skenario.
def ringkasan_metrik(df):
  menginap = df[df['is_canceled'] == 0]
  berbayar = menginap[menginap['adr'] > 0]
  batal_hotel = df.groupby('hotel', observed=True)['is_canceled'].mean() * 100
  batal_deposit = df.groupby('deposit_type', observed=True)['is_canceled'].mean() * 100
  adr_per_bulan = berbayar.groupby(['hotel', 'arrival_date_month'], observed=True)['adr'].mean()
  segmen = menginap['market_segment'].value_counts(normalize=True) * 100
  negara = menginap.loc[menginap['country'].astype(str) != 'Unknown', 'country'].value_counts()
  return {
    'jumlah_baris': len(df),
    'AQ1 cancel rate total (%)': df['is_canceled'].mean() * 100,
    'AQ1 cancel rate City (%)': batal_hotel.get('City Hotel'),
    'AQ1 cancel rate Resort (%)': batal_hotel.get('Resort Hotel'),
    'AQ1 cancel rate Non Refund (%)': batal_deposit.get('Non Refund'),
    'AQ1 cancel rate No Deposit (%)': batal_deposit.get('No Deposit'),
    'AQ1 korelasi lead_time vs is_canceled': df['lead_time'].corr(df['is_canceled']),
    'AQ2 rata-rata ADR City': berbayar.loc[berbayar['hotel'] == 'City Hotel', 'adr'].mean(),
    'AQ2 rata-rata ADR Resort': berbayar.loc[berbayar['hotel'] == 'Resort Hotel', 'adr'].mean(),
    'AQ2 std ADR (semua)': berbayar['adr'].std(),
    'AQ2 bulan ADR tertinggi City': adr_per_bulan.get('City Hotel').idxmax(),
    'AQ2 bulan ADR tertinggi Resort': adr_per_bulan.get('Resort Hotel').idxmax(),
    'AQ3 segmen terbesar (menginap)': segmen.idxmax(),
    'AQ3 porsi segmen terbesar (%)': segmen.max(),
    'AQ3 porsi Groups (%)': segmen.get('Groups', 0),
    'AQ3 top-5 negara (menginap)': ', '.join(map(str, negara.head(5).index)),
    'AQ3 rata-rata total_malam (menginap)': menginap['total_malam'].mean(),
  }


# Membandingkan hasil metrik antara skenario dasar (final) dan skenario alternatif.
def bandingkan(dasar, alternatif, nama_dasar, nama_alternatif):
  tabel = pd.DataFrame({nama_dasar: dasar, nama_alternatif: alternatif})
  angka = tabel.apply(lambda r: isinstance(r.iloc[0], (int, float, np.number)) and not isinstance(r.iloc[0], bool), axis=1)
  tabel['selisih'] = None
  tabel.loc[angka, 'selisih'] = (tabel.loc[angka, nama_alternatif].astype(float)
                                 - tabel.loc[angka, nama_dasar].astype(float)).round(3)
  tabel.loc[~angka, 'selisih'] = np.where(tabel.loc[~angka, nama_dasar] == tabel.loc[~angka, nama_alternatif],
                                          'sama', 'BERUBAH')
  return tabel


# Membaca kembali hotels_clean.csv dengan tipe data yang sesuai (datetime, string, ordered category).
def baca_data_bersih(lokasi):
  df = pd.read_csv(lokasi, parse_dates=['reservation_status_date', 'tanggal_kedatangan'],
                   dtype={'agent': 'string'}, keep_default_na=False, na_values=[''])
  for kolom in kolom_kategori:
    df[kolom] = df[kolom].astype('category')
  df['arrival_date_month'] = pd.Categorical(df['arrival_date_month'], categories=bulan, ordered=True)
  df['hari_kedatangan'] = pd.Categorical(df['hari_kedatangan'], categories=hari, ordered=True)
  df['kelompok_lead_time'] = pd.Categorical(df['kelompok_lead_time'], categories=label_lead_time, ordered=True)
  return df
