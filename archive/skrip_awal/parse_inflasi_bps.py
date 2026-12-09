"""
Parse file CSV Inflasi Tahunan (Y-on-Y) 38 Provinsi (2022=100) dari BPS
menjadi format panjang.

Format sumber: baris = provinsi, kolom = bulan, sel terakhir = "Tahunan" (kosong).
Baris terakhir "INDONESIA" = nasional, dipakai untuk validasi silang dengan BRS.

Output: data/processed/inflasi_provinsi_yoy_bps.csv
Kolom : periode, provinsi, inflasi_yoy_pct, sumber_file
"""
import glob
import os
import re
import datetime as dt
import pandas as pd

RAW_GLOB = "data/raw/Inflasi_Tahunan*.csv"
OUT = "data/processed/inflasi_provinsi_yoy_bps.csv"
NASIONAL_REF = "data/processed/inflasi_nasional_yoy_bps.csv"  # dari BRS Okt 2025

BULAN = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11,
    "desember": 12,
}


# Nama BPS -> nama yang dipakai di data OJK (lpbbti_latest.csv).
# Ejaan OJK dipertahankan supaya join langsung berjalan.
NAME_MAP = {
    "Aceh": "Nangroe Aceh Darussalam",
    "Dki Jakarta": "DKI Jakarta",
    "Di Yogyakarta": "DI Yogyakarta",
    "Kepulauan Bangka Belitung": "Kepualauan Bangka Belitung",
}


def clean_name(raw):
    """'PROV SUMATERA UTARA' -> 'Sumatera Utara', lalu disamakan dengan ejaan OJK."""
    s = str(raw).strip()
    s = re.sub(r"^PROV\s+", "", s, flags=re.I)
    s = s.title()
    return NAME_MAP.get(s, s)


def parse_file(path):
    # Baca mentah, tanpa header otomatis, karena file punya judul di atas
    raw = pd.read_csv(path, header=None, encoding="utf-8-sig", dtype=str)

    # Cari baris tahun (mis. ',2024,,,') dan baris header bulan
    tahun = None
    header_row = None
    for i, row in raw.iterrows():
        cell = str(row[1]).strip()
        if tahun is None and re.fullmatch(r"20\d{2}", cell):
            tahun = int(cell)
        if str(row[1]).strip().lower() == "januari":
            header_row = i
            break
    if tahun is None or header_row is None:
        raise ValueError(f"{os.path.basename(path)}: tahun atau header bulan tidak ditemukan")

    bulan_cols = {}
    for c in range(1, raw.shape[1]):
        name = str(raw.iat[header_row, c]).strip().lower()
        if name in BULAN:
            bulan_cols[c] = BULAN[name]

    rows = []
    for i in range(header_row + 1, raw.shape[0]):
        label = str(raw.iat[i, 0]).strip()
        if not label or label.lower() == "nan":
            continue
        for c, m in bulan_cols.items():
            v = str(raw.iat[i, c]).strip()
            val = None if v in ("", "-", "nan") else float(v)
            rows.append({
                "periode": dt.date(tahun, m, 1).isoformat(),
                "provinsi": clean_name(label),
                "inflasi_yoy_pct": val,
                "sumber_file": os.path.basename(path),
            })
    return pd.DataFrame(rows)


def main():
    files = sorted(glob.glob(RAW_GLOB))
    if not files:
        raise SystemExit("Tidak ada file di data/raw/")

    df = pd.concat([parse_file(f) for f in files], ignore_index=True)

    # Validasi 1: jumlah provinsi per periode harus 38 (+ satu baris nasional = 39 label)
    per_periode = df[df.provinsi != "Indonesia"].groupby("periode").provinsi.nunique()
    print("provinsi per periode:", per_periode.value_counts().to_dict())

    # Validasi 2: nilai nasional dari BPS harus sama dengan BRS Oktober 2025 (2024-2025)
    nas = df[df.provinsi == "Indonesia"][["periode", "inflasi_yoy_pct"]]
    if os.path.exists(NASIONAL_REF):
        ref = pd.read_csv(NASIONAL_REF)[["periode", "inflasi_yoy_pct"]]
        cek = nas.merge(ref, on="periode", suffixes=("_tabel", "_brs"))
        selisih = (cek.inflasi_yoy_pct_tabel - cek.inflasi_yoy_pct_brs).abs()
        print(f"cocok dengan BRS: {int((selisih < 0.005).sum())} dari {len(cek)} bulan")
        print(cek[selisih >= 0.005].to_string(index=False) or "semua cocok")

    # Validasi 3: nilai kosong (selain kolom Tahunan yang memang kosong)
    print("nilai kosong:", int(df.inflasi_yoy_pct.isna().sum()))

    df.to_csv(OUT, index=False)
    print(f"baris: {len(df)} | periode: {df.periode.min()} s.d. {df.periode.max()} | provinsi: {df[df.provinsi!='Indonesia'].provinsi.nunique()}")


if __name__ == "__main__":
    main()
