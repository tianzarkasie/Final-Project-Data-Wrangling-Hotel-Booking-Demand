import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))

import pandas as pd

from transformation import (gabung_sumber, jalankan_pipeline, buat_profil_negara,
                            buat_profil_bulanan)
from validation import validasi_hasil_pipeline

LOKASI_DATA = ROOT / 'data' / 'raw'
REPORTS = ROOT / 'reports'
PARAMETER_FINAL = dict(hapus_duplikat=False, strategi_country='unknown', metode_outlier_adr='pertahankan')


def main():
  parser = argparse.ArgumentParser(description="Pipeline preprocessing + validasi Hotel Booking")
  parser.add_argument('--output', default='data/processed', help="folder output (relatif terhadap root repository)")
  args = parser.parse_args()
  folder_output = ROOT / args.output
  folder_output.mkdir(parents=True, exist_ok=True)

  df_hotels = pd.read_csv(LOKASI_DATA / 'hotels.csv')
  df_raw = gabung_sumber(LOKASI_DATA / 'H1.csv', LOKASI_DATA / 'H2.csv')

  df_akhir, df_invalid, log_langkah = jalankan_pipeline(df_raw, **PARAMETER_FINAL)
  profil_negara, booking_per_negara, _, _ = buat_profil_negara(df_akhir)
  profil_bulanan, permintaan_bulanan, _, _ = buat_profil_bulanan(df_akhir)

  df_akhir.to_csv(folder_output / 'hotels_clean.csv', index=False)
  df_invalid.to_csv(folder_output / 'hotels_invalid_flagged.csv', index=False)
  profil_negara.to_csv(folder_output / 'profil_negara.csv', index=False)
  profil_bulanan.to_csv(folder_output / 'profil_bulanan.csv', index=False)
  log_langkah.to_csv(folder_output / 'log_langkah_preprocessing.csv', index=False)

  hasil = validasi_hasil_pipeline(df_raw, df_hotels, df_akhir, df_invalid, profil_negara, booking_per_negara,
                                  profil_bulanan, permintaan_bulanan, folder_output / 'hotels_clean.csv')
  folder_laporan = REPORTS if args.output == 'data/processed' else folder_output
  folder_laporan.mkdir(parents=True, exist_ok=True)
  hasil.to_csv(folder_laporan / 'hasil_validasi.csv', index=False)

  print(f"Raw {df_raw.shape} -> bersih {df_akhir.shape} + karantina {df_invalid.shape}")
  print(f"Output disimpan di: {folder_output.relative_to(ROOT)}/")
  print()
  for _, baris in hasil.iterrows():
    print(f"[{baris['status']}] {baris['kode']} {baris['check']}: {baris['detail']}")
  jumlah_fail = int((hasil['status'] == 'FAIL').sum())
  print(f"\n{len(hasil) - jumlah_fail}/{len(hasil)} check PASS")
  return 0 if jumlah_fail == 0 else 1


if __name__ == '__main__':
  sys.exit(main())
