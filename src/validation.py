import numpy as np
import pandas as pd

import cleaning as pp
from cleaning import (aturan_invalid, tipe_sederhana, bulan, bulan_ke_angka, batas_adr, rasio_bayi,
                      batas_lead_time, label_lead_time)
from transformation import jalankan_pipeline, baca_data_bersih

# Kolom asli hotels.csv (urutan sesuai Task A)
kolom_asli = ['hotel', 'is_canceled', 'lead_time', 'arrival_date_year', 'arrival_date_month',
              'arrival_date_week_number', 'arrival_date_day_of_month', 'stays_in_weekend_nights',
              'stays_in_week_nights', 'adults', 'children', 'babies', 'meal', 'country', 'market_segment',
              'distribution_channel', 'is_repeated_guest', 'previous_cancellations',
              'previous_bookings_not_canceled', 'reserved_room_type', 'assigned_room_type', 'booking_changes',
              'deposit_type', 'agent', 'company', 'days_in_waiting_list', 'customer_type', 'adr',
              'required_car_parking_spaces', 'total_of_special_requests', 'reservation_status',
              'reservation_status_date']

# Kolom wajib di data bersih: kolom asli tanpa company, ditambah has_company (C1) dan 12 fitur (C3)
kolom_fitur = ['tanggal_kedatangan', 'bulan_kedatangan_angka', 'tahun_bulan_kedatangan', 'hari_kedatangan',
               'hari_status_sebelum_kedatangan', 'total_malam', 'total_tamu', 'membawa_anak', 'kamar_berubah',
               'adr_nol', 'nilai_booking', 'kelompok_lead_time']
kolom_wajib = [k for k in kolom_asli if k != 'company'] + ['has_company'] + kolom_fitur
kolom_flag_karantina = ['index_baris_raw', 'is_invalid', 'jumlah_pelanggaran', 'kode_pelanggaran', 'detail_pelanggaran']

# Domain kategori (expected values, sama dengan Task B.5)
domain_kategori = {
  'hotel': {'Resort Hotel', 'City Hotel'},
  'arrival_date_month': set(bulan),
  'meal': {'BB', 'HB', 'FB', 'SC'},
  'market_segment': {'Online TA', 'Offline TA/TO', 'Groups', 'Direct', 'Corporate', 'Complementary', 'Aviation'},
  'distribution_channel': {'TA/TO', 'Direct', 'Corporate', 'GDS'},
  'deposit_type': {'No Deposit', 'Non Refund', 'Refundable'},
  'customer_type': {'Transient', 'Transient-Party', 'Contract', 'Group'},
  'reservation_status': {'Check-Out', 'Canceled', 'No-Show'},
}

# Target tipe data (sama dengan target_dtype Task B.2; company diganti has_company setelah C1)
target_tipe_asli = {
  'hotel': 'category', 'is_canceled': 'int64', 'lead_time': 'int64', 'arrival_date_year': 'int64',
  'arrival_date_month': 'category', 'arrival_date_week_number': 'int64', 'arrival_date_day_of_month': 'int64',
  'stays_in_weekend_nights': 'int64', 'stays_in_week_nights': 'int64', 'adults': 'int64', 'children': 'int64',
  'babies': 'int64', 'meal': 'category', 'country': 'category', 'market_segment': 'category',
  'distribution_channel': 'category', 'is_repeated_guest': 'int64', 'previous_cancellations': 'int64',
  'previous_bookings_not_canceled': 'int64', 'reserved_room_type': 'category', 'assigned_room_type': 'category',
  'booking_changes': 'int64', 'deposit_type': 'category', 'agent': 'string', 'company': 'string',
  'days_in_waiting_list': 'int64', 'customer_type': 'category', 'adr': 'float64',
  'required_car_parking_spaces': 'int64', 'total_of_special_requests': 'int64',
  'reservation_status': 'category', 'reservation_status_date': 'datetime64',
}
target_tipe_fitur = {
  'tanggal_kedatangan': 'datetime64', 'bulan_kedatangan_angka': 'int64', 'tahun_bulan_kedatangan': 'object',
  'hari_kedatangan': 'category', 'hari_status_sebelum_kedatangan': 'int64', 'total_malam': 'int64',
  'total_tamu': 'int64', 'membawa_anak': 'int64', 'kamar_berubah': 'int64', 'adr_nol': 'int64',
  'nilai_booking': 'float64', 'kelompok_lead_time': 'category',
}

# Menentukan target tipe data sesuai kolom yang ada di df:
# data mentah memakai company (string), data bersih memakai has_company (int64) + tipe kolom fitur C3.
def target_tipe(df):
  target = dict(target_tipe_asli)
  if 'company' not in df.columns:
    target.pop('company')
    target['has_company'] = 'int64'
  target.update({k: v for k, v in target_tipe_fitur.items() if k in df.columns})
  return target


# Menyamakan penulisan tipe data antar versi pandas: datetime64[ns]/[us] -> 'datetime64',
# 'str' (teks bawaan pandas 3) -> 'object'.
def tipe_ringkas(dtype):
  teks = tipe_sederhana(dtype)
  return 'object' if teks == 'str' else teks


# Menyusun daftar contoh nilai/kolom yang gagal menjadi teks singkat untuk kolom 'detail'.
def ringkas(daftar, maks=4):
  daftar = list(daftar)
  teks = ', '.join(map(str, daftar[:maks]))
  return teks + (f", ... (+{len(daftar) - maks} lainnya)" if len(daftar) > maks else '')

# V01 - Seluruh kolom wajib tersedia di data.
def cek_kolom_wajib(df, daftar_kolom=None):
  daftar_kolom = kolom_wajib if daftar_kolom is None else daftar_kolom
  hilang = [k for k in daftar_kolom if k not in df.columns]
  return len(hilang) == 0, ('semua kolom ada' if not hilang else f"{len(hilang)} kolom tidak ada: {ringkas(hilang)}")


# V02 - Tipe data setiap kolom sesuai target (data dictionary Task A / target Task B.2).
def cek_tipe_data(df):
  target = target_tipe(df)
  salah = {k: f"{tipe_ringkas(df[k].dtype)}->{t}" for k, t in target.items()
           if k in df.columns and tipe_ringkas(df[k].dtype) != t}
  return len(salah) == 0, (f"{len(target)} kolom sesuai" if not salah
                           else f"{len(salah)} kolom tidak sesuai: {ringkas(f'{k} ({v})' for k, v in salah.items())}")


# V03 - Tidak ada nilai kosong (NaN) di kolom data.
def cek_tidak_ada_missing(df):
  kosong = df.isna().sum()
  kosong = kosong[kosong > 0]
  return len(kosong) == 0, ('0 sel kosong' if kosong.empty
                            else f"{int(kosong.sum())} sel kosong: {ringkas(f'{k}={v}' for k, v in kosong.items())}")


# V04 - Nilai kolom kategorikal hanya berisi kategori yang diizinkan (expected values).
def cek_domain_kategori(df):
  masalah = []
  for kolom, domain in domain_kategori.items():
    nilai = df[kolom].dropna().astype(str)
    di_luar = sorted(set(nilai.unique()) - domain)
    if di_luar:
      masalah.append(f"{kolom}: {int((~nilai.isin(domain)).sum())} baris {di_luar}")
  for kolom in ['reserved_room_type', 'assigned_room_type']:
    salah = (~df[kolom].astype(str).str.fullmatch(r'[A-Z]')).sum()
    if salah:
      masalah.append(f"{kolom}: {int(salah)} baris bukan 1 huruf kapital")
  return len(masalah) == 0, ('semua kategori sesuai domain' if not masalah else '; '.join(masalah))


# V05 - Nilai numerik berada di rentang yang masuk akal (data dictionary + aturan C2.3).
def cek_domain_numerik(df):
  aturan = {
    'is_canceled {0,1}': df['is_canceled'].isin([0, 1]),
    'is_repeated_guest {0,1}': df['is_repeated_guest'].isin([0, 1]),
    'lead_time >= 0': df['lead_time'] >= 0,
    'arrival_date_year 2015-2017': df['arrival_date_year'].isin([2015, 2016, 2017]),
    'week_number 1-53': df['arrival_date_week_number'].between(1, 53),
    'day_of_month 1-31': df['arrival_date_day_of_month'].between(1, 31),
    'stays >= 0': (df['stays_in_weekend_nights'] >= 0) & (df['stays_in_week_nights'] >= 0),
    'adults >= 1': df['adults'] >= 1,
    'children >= 0': df['children'].isna() | (df['children'] >= 0),   # NaN sudah diperiksa di V03
    'babies <= 2 x adults': (df['babies'] >= 0) & (df['babies'] <= rasio_bayi * df['adults'].clip(lower=1)),
    f'adr 0-{batas_adr}': df['adr'].between(0, batas_adr),
    'hitungan lain >= 0': (df[['previous_cancellations', 'previous_bookings_not_canceled', 'booking_changes',
                               'days_in_waiting_list', 'required_car_parking_spaces',
                               'total_of_special_requests']] >= 0).all(axis=1),
  }
  if 'has_company' in df.columns:
    aturan['has_company {0,1}'] = df['has_company'].isin([0, 1])
  gagal = {nama: int((~lolos).sum()) for nama, lolos in aturan.items() if (~lolos).sum() > 0}
  return len(gagal) == 0, (f"{len(aturan)} aturan terpenuhi" if not gagal
                           else f"{len(gagal)} aturan dilanggar: {ringkas(f'{k} ({v} baris)' for k, v in gagal.items())}")


# V06 - country berupa kode ISO 3 huruf kapital (atau 'Unknown'), agent berupa kode angka (atau 'No Agent').
def cek_format_kode(df):
  country = df['country'].astype('string')
  agent = df['agent'].astype('string').str.replace(r'\.0$', '', regex=True)
  salah_country = country.isna() | ~country.str.fullmatch(r'[A-Z]{3}|Unknown').fillna(False)
  salah_agent = agent.isna() | ~agent.str.fullmatch(r'\d+|No Agent').fillna(False)
  masalah = []
  if salah_country.sum():
    contoh = country[salah_country].fillna('<NaN>').value_counts().head(3).to_dict()
    masalah.append(f"country: {int(salah_country.sum())} baris {contoh}")
  if salah_agent.sum():
    masalah.append(f"agent: {int(salah_agent.sum())} baris kosong/tidak valid")
  return len(masalah) == 0, ('format country dan agent sesuai' if not masalah else '; '.join(masalah))


# V07 - Lolos seluruh business rules yang dinilai error: R1-R6 (C2.3), BR1 (status sejalan is_canceled),
# dan BR7 (pembatalan tidak terjadi setelah tanggal kedatangan).
def cek_aturan_bisnis(df):
  pelanggaran = aturan_invalid(df)
  tanggal_datang = pp.buat_tanggal_kedatangan(df)
  tanggal_status = pd.to_datetime(df['reservation_status_date'], errors='coerce')
  status = df['reservation_status'].astype(str)
  pelanggaran['BR1_status_vs_is_canceled'] = (status == 'Check-Out') != (df['is_canceled'] == 0)
  pelanggaran['BR7_batal_setelah_datang'] = (status == 'Canceled') & (tanggal_status > tanggal_datang)
  jumlah = pelanggaran.sum()
  jumlah = jumlah[jumlah > 0]
  return len(jumlah) == 0, (f"{pelanggaran.shape[1]} aturan terpenuhi" if jumlah.empty
                            else f"{int(pelanggaran.any(axis=1).sum())} baris melanggar: {ringkas(f'{k}={v}' for k, v in jumlah.items())}")

# V08 - Seluruh variabel turunan C3 konsisten dengan kolom asalnya (dihitung ulang lalu dibandingkan).
def cek_variabel_turunan(df):
  tanggal = pp.buat_tanggal_kedatangan(df)
  aturan = {
    'total_malam': df['total_malam'] == df['stays_in_weekend_nights'] + df['stays_in_week_nights'],
    'total_tamu': df['total_tamu'] == df['adults'] + df['children'] + df['babies'],
    'membawa_anak': df['membawa_anak'] == ((df['children'] + df['babies']) > 0).astype('int64'),
    'kamar_berubah': df['kamar_berubah'] == (df['reserved_room_type'].astype(str) != df['assigned_room_type'].astype(str)).astype('int64'),
    'adr_nol': df['adr_nol'] == (df['adr'] == 0).astype('int64'),
    'nilai_booking': pd.Series(np.isclose(df['nilai_booking'], df['adr'] * df['total_malam']), index=df.index),
    'tanggal_kedatangan': df['tanggal_kedatangan'] == tanggal,
    'bulan_kedatangan_angka': df['bulan_kedatangan_angka'] == df['arrival_date_month'].astype(str).map(bulan_ke_angka),
    'tahun_bulan_kedatangan': df['tahun_bulan_kedatangan'] == tanggal.dt.strftime('%Y-%m'),
    'hari_kedatangan': df['hari_kedatangan'].astype(str) == tanggal.dt.day_name(),
    'hari_status_sebelum_kedatangan': df['hari_status_sebelum_kedatangan'] == (tanggal - df['reservation_status_date']).dt.days,
    'kelompok_lead_time': df['kelompok_lead_time'].astype(str) == pd.cut(df['lead_time'], bins=batas_lead_time, labels=label_lead_time).astype(str),
  }
  gagal = {k: int((~v).sum()) for k, v in aturan.items() if (~v).sum() > 0}
  return len(gagal) == 0, (f"{len(aturan)} fitur konsisten" if not gagal
                           else f"{len(gagal)} fitur tidak konsisten: {ringkas(f'{k} ({v} baris)' for k, v in gagal.items())}")


# V09 - Identifier yang harus unik benar-benar unik:
# index_baris_raw di karantina, country di profil_negara, hotel + tahun_bulan_kedatangan di profil_bulanan.
def cek_identifier_unik(df_invalid, profil_negara, profil_bulanan):
  kunci = {
    'karantina.index_baris_raw': df_invalid['index_baris_raw'].duplicated().sum(),
    'profil_negara.country': profil_negara['country'].duplicated().sum(),
    'profil_bulanan.(hotel, tahun_bulan_kedatangan)': profil_bulanan.duplicated(['hotel', 'tahun_bulan_kedatangan']).sum(),
  }
  dobel = {k: int(v) for k, v in kunci.items() if v > 0}
  return len(dobel) == 0, ("3 identifier unik" if not dobel else f"kunci dobel: {dobel}")


# V10 - Tidak ada baris yang hilang tanpa tercatat: jumlah data bersih + karantina = data mentah,
# dan setiap index_baris_raw benar-benar berasal dari data mentah.
def cek_konservasi_baris(df_raw, df_akhir, df_invalid):
  total = len(df_akhir) + len(df_invalid)
  asal_valid = df_invalid['index_baris_raw'].isin(df_raw.index).all()
  lolos = (total == len(df_raw)) and asal_valid
  return lolos, f"bersih {len(df_akhir):,} + karantina {len(df_invalid):,} = {total:,} | raw {len(df_raw):,}"


# V11 - Isi karantina tepat: baris karantina = persis baris mentah yang melanggar R1-R6 atau
# market_segment 'Undefined' (R7), nilainya sama dengan data mentah, dan kode pelanggarannya benar.
def cek_karantina(df_raw, df_invalid):
  pelanggaran = aturan_invalid(df_raw)
  pelanggaran['R7_market_segment_undefined'] = df_raw['market_segment'].astype(str).str.strip() == 'Undefined'
  harusnya = pelanggaran.index[pelanggaran.any(axis=1)]
  ada = pd.Index(df_invalid['index_baris_raw'])
  kode_harusnya = pelanggaran.loc[harusnya].apply(
    lambda b: ';'.join(k.split('_')[0] for k, f in b.items() if f), axis=1)
  masalah = []
  if set(harusnya) != set(ada):
    masalah.append(f"{len(set(harusnya) - set(ada))} pelanggar tidak dikarantina, {len(set(ada) - set(harusnya))} dikarantina tanpa alasan")
  else:
    isi_karantina = df_invalid.set_index('index_baris_raw')[df_raw.columns].sort_index()
    if not isi_karantina.equals(df_raw.loc[harusnya].sort_index()):
      masalah.append("nilai di karantina berbeda dengan data mentah")
    if not (df_invalid.set_index('index_baris_raw')['kode_pelanggaran'].sort_index() == kode_harusnya.sort_index()).all():
      masalah.append("kode_pelanggaran tidak sesuai")
  if not df_invalid['is_invalid'].all():
    masalah.append("ada baris karantina dengan is_invalid = False")
  return len(masalah) == 0, (f"{len(ada)} baris karantina tepat dan berisi nilai asli" if not masalah else '; '.join(masalah))


# V12 - Merge tabel turunan (C4) mempertahankan struktur: jumlah baris tabel kiri tetap,
# total agregat sama dengan data level booking.
def cek_struktur_merge(df_akhir, profil_negara, booking_per_negara, profil_bulanan, permintaan_bulanan):
  tanpa_unknown = df_akhir[df_akhir['country'].astype(str) != 'Unknown']
  aturan = {
    'profil_negara: baris = booking_per_negara': len(profil_negara) == len(booking_per_negara),
    'profil_negara: total booking = data booking': profil_negara['jumlah_booking'].sum() == len(tanpa_unknown),
    'profil_negara: menginap + batal = booking': (profil_negara['jumlah_menginap'] + profil_negara['jumlah_batal']
                                                  == profil_negara['jumlah_booking']).all(),
    'profil_bulanan: baris = permintaan_bulanan': len(profil_bulanan) == len(permintaan_bulanan),
    'profil_bulanan: total booking = data booking': profil_bulanan['jumlah_booking'].sum() == len(df_akhir),
    'profil_bulanan: tanpa ADR kosong': profil_bulanan['rata2_adr'].notna().all(),
  }
  gagal = [k for k, v in aturan.items() if not v]
  return len(gagal) == 0, (f"{len(aturan)} aturan struktur terpenuhi" if not gagal else ringkas(gagal))


# V13 - Gabungan H1 + H2 (dibaca ulang dari file asli) identik dengan hotels.csv.
def cek_integrasi_sumber(df_sumber, df_hotels):
  sama_kolom = list(df_sumber.columns) == list(df_hotels.columns)
  sama_isi = sama_kolom and df_sumber.astype(df_hotels.dtypes.to_dict()).equals(df_hotels)
  return sama_isi, (f"{df_sumber.shape} identik dengan hotels.csv" if sama_isi
                    else f"berbeda (kolom sama: {sama_kolom}, ukuran {df_sumber.shape} vs {df_hotels.shape})")


# Membandingkan dua DataFrame isi dan tipenya; kategori dibandingkan nilainya (bukan urutan kategorinya).
def sama_persis(a, b):
  try:
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True),
                                  check_categorical=False, check_dtype=False)
    return True
  except AssertionError:
    return False


# V14 - File hotels_clean.csv bisa dibaca ulang (baca_data_bersih) dengan isi dan tipe data yang sama.
def cek_round_trip(lokasi_file, df_akhir):
  df_baca = baca_data_bersih(lokasi_file)
  tipe_sama = (df_baca.dtypes.map(tipe_ringkas) == df_akhir.dtypes.map(tipe_ringkas)).all()
  isi_sama = sama_persis(df_baca, df_akhir)
  return bool(tipe_sama and isi_sama), f"tipe sama: {bool(tipe_sama)}, isi sama: {isi_sama}"


# Mengubah daftar check (kode, nama, jenis, fungsi tanpa argumen) menjadi tabel PASS/FAIL.
# Check yang error saat dijalankan otomatis dianggap FAIL dan pesan errornya dicatat.
def jalankan_validasi(daftar_cek):
  hasil = []
  for kode, nama, jenis, fungsi in daftar_cek:
    try:
      lolos, detail = fungsi()
    except Exception as e:
      lolos, detail = False, f"ERROR: {type(e).__name__}: {e}"
    hasil.append({'kode': kode, 'check': nama, 'jenis': jenis,
                  'status': 'PASS' if lolos else 'FAIL', 'detail': detail})
  return pd.DataFrame(hasil)


# Daftar check level data (V01-V07) untuk satu DataFrame; dipakai untuk data bersih dan data mentah (D3).
def daftar_cek_data(df, kolom=None):
  return [
    ('V01', 'Kolom wajib tersedia', 'Struktur', lambda: cek_kolom_wajib(df, kolom)),
    ('V02', 'Tipe data sesuai target', 'Tipe data', lambda: cek_tipe_data(df)),
    ('V03', 'Tidak ada missing value', 'Kelengkapan', lambda: cek_tidak_ada_missing(df)),
    ('V04', 'Nilai kategori sesuai domain', 'Domain', lambda: cek_domain_kategori(df)),
    ('V05', 'Nilai numerik sesuai domain', 'Domain', lambda: cek_domain_numerik(df)),
    ('V06', 'Format kode country dan agent', 'Domain', lambda: cek_format_kode(df)),
    ('V07', 'Lolos business rules (R1-R6, BR1, BR7)', 'Konsistensi antar kolom', lambda: cek_aturan_bisnis(df)),
  ]


# Seluruh check V01-V14 untuk hasil pipeline (dipakai notebook ini dan run_pipeline.py).
def validasi_hasil_pipeline(df_raw, df_hotels, df_akhir, df_invalid, profil_negara, booking_per_negara,
                            profil_bulanan, permintaan_bulanan, lokasi_clean_csv):
  daftar = daftar_cek_data(df_akhir) + [
    ('V08', 'Variabel turunan konsisten', 'Konsistensi internal', lambda: cek_variabel_turunan(df_akhir)),
    ('V09', 'Identifier unik', 'Identifier', lambda: cek_identifier_unik(df_invalid, profil_negara, profil_bulanan)),
    ('V10', 'Tidak ada baris hilang tanpa tercatat', 'Konservasi data', lambda: cek_konservasi_baris(df_raw, df_akhir, df_invalid)),
    ('V11', 'Isi karantina tepat dan berisi nilai asli', 'Karantina', lambda: cek_karantina(df_raw, df_invalid)),
    ('V12', 'Merge mempertahankan struktur', 'Integrasi', lambda: cek_struktur_merge(df_akhir, profil_negara, booking_per_negara,
                                                                                    profil_bulanan, permintaan_bulanan)),
    ('V13', 'Gabungan H1 + H2 identik dengan hotels.csv', 'Integrasi sumber', lambda: cek_integrasi_sumber(df_raw, df_hotels)),
    ('V14', 'File output bisa dibaca ulang tanpa perubahan', 'Reproducibility', lambda: cek_round_trip(lokasi_clean_csv, df_akhir)),
  ]
  return jalankan_validasi(daftar)

# V15 - Pipeline deterministik: dijalankan dua kali dari data asli menghasilkan output yang identik.
def cek_determinisme(df_raw, df_akhir, df_invalid, parameter):
  akhir_2, invalid_2, _ = jalankan_pipeline(df_raw, **parameter)
  lolos = sama_persis(akhir_2, df_akhir) and sama_persis(invalid_2, df_invalid)
  return lolos, f"run ke-2: bersih identik = {sama_persis(akhir_2, df_akhir)}, karantina identik = {sama_persis(invalid_2, df_invalid)}"

# Menghitung 7 indikator kualitas dengan definisi yang sama seperti Task B.10.
# Berlaku untuk data mentah (company) maupun data bersih (has_company, 'No Agent', 'Unknown').
def indikator_kualitas(df):
  kolom_data = [k for k in kolom_asli + ['has_company'] if k in df.columns]
  data = df[kolom_data]
  agent = data['agent'].astype('string')
  agent_angka = pd.to_numeric(agent, errors='coerce')
  country = data['country'].astype('string')
  kamar = lambda k: data[k].astype(str).str.fullmatch(r'[A-Z]')

  domain = {
    'is_canceled': data['is_canceled'].isin([0, 1]), 'is_repeated_guest': data['is_repeated_guest'].isin([0, 1]),
    'lead_time': data['lead_time'] >= 0, 'year': data['arrival_date_year'].isin([2015, 2016, 2017]),
    'week': data['arrival_date_week_number'].between(1, 53), 'day': data['arrival_date_day_of_month'].between(1, 31),
    'stays': (data['stays_in_weekend_nights'] >= 0) & (data['stays_in_week_nights'] >= 0),
    'adults': data['adults'] >= 1, 'children': data['children'].isna() | (data['children'] >= 0),
    'babies': data['babies'] >= 0, 'adr': data['adr'] >= 0,
    'country': country.isna() | country.str.fullmatch(r'[A-Z]{3}|Unknown').fillna(False),
    'agent': agent.isna() | (agent == 'No Agent') | (agent_angka > 0),
    'kamar': kamar('reserved_room_type') & kamar('assigned_room_type'),
    'hitungan': (data[['previous_cancellations', 'previous_bookings_not_canceled', 'booking_changes',
                       'days_in_waiting_list', 'required_car_parking_spaces', 'total_of_special_requests']] >= 0).all(axis=1),
    'status_date': pd.to_datetime(data['reservation_status_date'], errors='coerce').notna(),
  }
  domain.update({k: data[k].astype(str).isin(v) for k, v in domain_kategori.items()})
  if 'company' in data.columns:
    domain['company'] = data['company'].isna() | (data['company'] > 0)

  tanggal_datang = pp.buat_tanggal_kedatangan(data)
  tanggal_status = pd.to_datetime(data['reservation_status_date'], errors='coerce')
  total_malam = data['stays_in_weekend_nights'] + data['stays_in_week_nights']
  is_checkout = data['reservation_status'].astype(str) == 'Check-Out'
  aturan_error = {
    'BR1': is_checkout == (data['is_canceled'] == 0),
    'BR2': data['adults'] + data['children'].fillna(0) + data['babies'] >= 1,
    'BR5a': tanggal_datang.notna(),
    'BR6': ~is_checkout | (tanggal_status == tanggal_datang + pd.to_timedelta(total_malam, unit='D')),
    'BR7': (data['reservation_status'].astype(str) != 'Canceled') | (tanggal_status <= tanggal_datang),
  }
  target = target_tipe(data)
  tanpa_struktural = data.drop(columns=[k for k in ['agent', 'company'] if k in data.columns])

  return pd.Series({
    'Completeness (sel)': (1 - data.isna().sum().sum() / data.size) * 100,
    'Completeness (tanpa structural missing)': (1 - tanpa_struktural.isna().sum().sum() / tanpa_struktural.size) * 100,
    'Row completeness': data.notna().all(axis=1).mean() * 100,
    'Uniqueness': (1 - data.duplicated().mean()) * 100,
    'Validity': pd.concat(domain, axis=1).all(axis=1).mean() * 100,
    'Consistency': pd.concat(aturan_error, axis=1).all(axis=1).mean() * 100,
    'Type conformity': np.mean([tipe_ringkas(data[k].dtype) == t for k, t in target.items()]) * 100,
  }).round(2)
