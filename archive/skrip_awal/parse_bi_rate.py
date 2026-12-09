"""
Parse BI-7Day-RR (BI Rate) dari file Excel Bank Indonesia.
Output: data/processed/bi_rate_bulanan.csv
Kolom: periode (tanggal 1 tiap bulan), bi_rate_pct, tanggal_rapat, sumber

Satu rapat per bulan. Suku bunga yang berlaku sampai rapat berikutnya.
Untuk bulan tanpa rapat, nilai diambil dari rapat terakhir sebelumnya (berlaku).
"""
import os
import re
import warnings
import openpyxl
import pandas as pd

warnings.filterwarnings("ignore")

SRC = "data/raw/BI-7Day-RR.xlsx"
OUT = "data/processed/bi_rate_bulanan.csv"

BULAN = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11,
    "desember": 12,
}


def parse_tanggal(s):
    m = re.match(r"\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", str(s))
    if not m or m.group(2).lower() not in BULAN:
        raise ValueError(f"Tanggal tidak dikenali: {s}")
    return pd.Timestamp(int(m.group(3)), BULAN[m.group(2).lower()], int(m.group(1)))


def parse_persen(s):
    v = str(s).replace("%", "").strip().replace(".", "").replace(",", ".")
    return float(v)


def main():
    wb = openpyxl.load_workbook(SRC, data_only=True)
    ws = wb.worksheets[0]

    rows = []
    for r in ws.iter_rows(values_only=True):
        if r[0] is None or not str(r[0]).strip().isdigit():
            continue
        rows.append({
            "tanggal_rapat": parse_tanggal(r[1]),
            "bi_rate_pct": parse_persen(r[2]),
        })
    rapat = pd.DataFrame(rows).sort_values("tanggal_rapat").reset_index(drop=True)

    # Validasi: satu rapat per bulan
    dup = rapat["tanggal_rapat"].dt.to_period("M").duplicated()
    if dup.any():
        raise SystemExit(f"Ada bulan dengan lebih dari satu rapat: {rapat.loc[dup, 'tanggal_rapat'].tolist()}")

    # Bulanan: setiap bulan dari awal sampai akhir, isi dengan nilai terakhir yang berlaku
    rapat["periode"] = rapat["tanggal_rapat"].dt.to_period("M").dt.to_timestamp()
    bulanan = pd.DataFrame({
        "periode": pd.date_range(rapat["periode"].min(), rapat["periode"].max(), freq="MS")
    })
    bulanan = bulanan.merge(rapat[["periode", "tanggal_rapat", "bi_rate_pct"]], on="periode", how="left")
    bulanan["sumber"] = "BI-7Day-RR (rapat bulanan)"
    bulanan.loc[bulanan["tanggal_rapat"].isna(), "sumber"] = "berlaku dari rapat sebelumnya"
    bulanan["bi_rate_pct"] = bulanan["bi_rate_pct"].ffill()
    bulanan["tanggal_rapat"] = bulanan["tanggal_rapat"].dt.strftime("%Y-%m-%d")
    bulanan["periode"] = bulanan["periode"].dt.strftime("%Y-%m-%d")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bulanan.to_csv(OUT, index=False)
    print(f"rapat: {len(rapat)} | bulanan: {len(bulanan)} | {bulanan.periode.min()} s.d. {bulanan.periode.max()}")


if __name__ == "__main__":
    main()
