"""Pembaca sumber BI Rate (xlsx) dan inflasi provinsi BPS (csv)."""
import re
from pathlib import Path

import openpyxl
import pandas as pd

from ojk_monitor.domain.aturan import BULAN
from ojk_monitor.domain.nama import standarkan_nama_bps


def baca_bi_rate(path: Path) -> list[dict]:
    """Setiap baris: {'tanggal_rapat': 'YYYY-MM-DD', 'bi_rate_pct': float}."""
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    hasil = []
    for r in ws.iter_rows(values_only=True):
        if r[0] is None or not str(r[0]).strip().isdigit():
            continue
        m = re.match(r"\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", str(r[1]))
        if not m or m.group(2).lower() not in BULAN:
            raise ValueError(f"Tanggal tidak dikenali: {r[1]}")
        tanggal = pd.Timestamp(int(m.group(3)), BULAN[m.group(2).lower()], int(m.group(1)))
        persen = float(str(r[2]).replace("%", "").strip().replace(".", "").replace(",", "."))
        hasil.append({"tanggal_rapat": tanggal.strftime("%Y-%m-%d"), "bi_rate_pct": persen})
    return hasil


def baca_inflasi_provinsi(path: Path) -> pd.DataFrame:
    """Format BPS: baris provinsi, kolom bulan. Kembalikan format panjang."""
    raw = pd.read_csv(path, header=None, encoding="utf-8-sig", dtype=str)
    tahun = header_row = None
    for i, row in raw.iterrows():
        sel = str(row[1]).strip()
        if tahun is None and re.fullmatch(r"20\d{2}", sel):
            tahun = int(sel)
        if sel.lower() == "januari":
            header_row = i
            break
    if tahun is None or header_row is None:
        raise ValueError(f"{path.name}: tahun atau header bulan tidak ditemukan")

    kolom_bulan = {}
    for c in range(1, raw.shape[1]):
        nama = str(raw.iat[header_row, c]).strip().lower()
        if nama in BULAN:
            kolom_bulan[c] = BULAN[nama]

    rows = []
    for i in range(header_row + 1, raw.shape[0]):
        label = str(raw.iat[i, 0]).strip()
        if not label or label.lower() == "nan":
            continue
        for c, m in kolom_bulan.items():
            v = str(raw.iat[i, c]).strip()
            rows.append({
                "periode": f"{tahun:04d}-{m:02d}-01",
                "provinsi": standarkan_nama_bps(label) if label.upper() != "INDONESIA" else "Indonesia",
                "inflasi_yoy_pct": None if v in ("", "-", "nan") else float(v),
                "sumber_file": path.name,
            })
    return pd.DataFrame(rows)
