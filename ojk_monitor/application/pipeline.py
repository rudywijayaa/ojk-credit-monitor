"""
Use case: menjalankan tahap pipeline dari sumber mentah ke laporan.
Modul ini mengatur urutan dan memanggil domain serta infrastructure.
Tidak berisi aturan bisnis sendiri.
"""
import logging
from pathlib import Path

import pandas as pd

from ojk_monitor import config
from ojk_monitor.domain.aturan import bulan_dari_nama_berkas, pilih_nilai_terbaru
from ojk_monitor.domain.suku_bunga import seri_bulanan
from ojk_monitor.infrastructure import penyimpanan
from ojk_monitor.infrastructure.sumber_bps_bi import (
    baca_bi_rate,
    baca_inflasi_provinsi,
)
from ojk_monitor.infrastructure.sumber_excel import baca_berkas_lpbbti

log = logging.getLogger("ojk_monitor")


def parse_lpbbti(raw_dir: Path = config.RAW_DIR, out_dir: Path = config.PROCESSED_DIR):
    """Tahap 1: baca semua xlsx mentah, tulis Tabel 6 dan 9 dalam format panjang."""
    berkas = sorted(raw_dir.glob("*.xlsx"))
    berkas = [b for b in berkas if b.name != "BI-7Day-RR.xlsx"]
    if not berkas:
        raise SystemExit(f"Tidak ada file LPBBTI di {raw_dir}")

    t6_all: list[dict] = []
    t9_all: list[dict] = []
    for path in berkas:
        rilis = bulan_dari_nama_berkas(path.name).isoformat()
        t6, t9 = baca_berkas_lpbbti(path, rilis, config.KOLOM_TABEL_6, config.KOLOM_TABEL_9)
        t6_all += t6
        t9_all += t9
        log.info("OK %s t6=%d t9=%d", path.name, len(t6), len(t9))

    df6 = pd.DataFrame(t6_all)
    df9 = pd.DataFrame(t9_all)
    penyimpanan.tulis_csv(df6, out_dir / "lpbbti_t6_long.csv")
    penyimpanan.tulis_csv(df9, out_dir / "lpbbti_t9_long.csv")
    return df6, df9


def dedup_lpbbti(df6: pd.DataFrame, df9: pd.DataFrame, out_dir: Path = config.PROCESSED_DIR) -> pd.DataFrame:
    """Tahap 2: gabung Tabel 6 dan 9, lalu nilai terbaru non-kosong per kolom."""
    gabungan = pd.concat([df6, df9], ignore_index=True)
    # Satu baris per (rilis, kunci): gabungkan kolom dari T6 dan T9
    gabungan = gabungan.groupby(list(config.KUNCI_BARIS) + ["rilis"], as_index=False).first()
    baris = gabungan.to_dict("records")

    hasil = pilih_nilai_terbaru(baris, config.KUNCI_BARIS, config.KOLOM_NILAI)
    latest = pd.DataFrame(hasil)
    # Periode tetap teks ISO (YYYY-MM-DD). Format ini dipakai SQLite untuk DATE().
    latest = latest.sort_values(["periode", "pulau_grup", "lokasi"]).reset_index(drop=True)
    kolom = list(config.KUNCI_BARIS) + list(config.KOLOM_NILAI) + ["rilis_terakhir"]
    latest = latest[kolom]
    penyimpanan.tulis_csv(latest, out_dir / "lpbbti_latest.csv")
    return latest


def parse_bi_rate(raw_path: Path = config.RAW_DIR / "BI-7Day-RR.xlsx",
                  out_dir: Path = config.PROCESSED_DIR) -> pd.DataFrame:
    rapat = baca_bi_rate(raw_path)
    seri = pd.DataFrame(seri_bulanan(rapat))
    penyimpanan.tulis_csv(seri, out_dir / "bi_rate_bulanan.csv")
    return seri


def parse_inflasi_provinsi(raw_dir: Path = config.RAW_DIR,
                           out_dir: Path = config.PROCESSED_DIR) -> pd.DataFrame:
    berkas = sorted(raw_dir.glob("Inflasi_Tahunan*.csv"))
    if not berkas:
        raise SystemExit(f"Tidak ada file inflasi BPS di {raw_dir}")
    df = pd.concat([baca_inflasi_provinsi(p) for p in berkas], ignore_index=True)
    penyimpanan.tulis_csv(df, out_dir / "inflasi_provinsi_yoy_bps.csv")
    return df


def bangun_laporan(latest: pd.DataFrame, sql_dir: Path = config.SQL_DIR,
                   db_path: Path = config.DB_PATH, report_dir: Path = config.REPORTS_DIR):
    """Tahap 3: muat ke SQLite, jalankan semua query, tulis CSV laporan."""
    penyimpanan.muat_tabel_sqlite(latest, db_path, "fact_lpbbti")
    keluaran = {}
    for sql_path in sorted(sql_dir.glob("q*.sql")):
        sql = sql_path.read_text(encoding="utf-8")
        hasil = penyimpanan.jalankan_query(db_path, sql)
        penyimpanan.tulis_csv(hasil, report_dir / f"{sql_path.stem}.csv")
        keluaran[sql_path.stem] = len(hasil)
        log.info("%s: %d baris", sql_path.stem, len(hasil))
    return keluaran


def jalankan_semua() -> dict:
    df6, df9 = parse_lpbbti()
    latest = dedup_lpbbti(df6, df9)
    parse_bi_rate()
    parse_inflasi_provinsi()
    return bangun_laporan(latest)
