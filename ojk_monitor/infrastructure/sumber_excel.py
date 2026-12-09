"""
Pembaca file Excel OJK (Tabel 6 dan Tabel 9) dan file CSV BPS.
Semua detail format sumber ada di sini; domain tidak tahu tentang sel atau sheet.
"""
import datetime as dt
import re
from pathlib import Path

import openpyxl

from ojk_monitor.domain.aturan import BULAN, Baris, klasifikasi_label


def _periode_dari_sel(nilai):
    """Terima datetime, teks ISO, atau teks seperti '*Jan-22'. Kembalikan date atau None."""
    if isinstance(nilai, dt.datetime):
        return nilai.date().replace(day=1)
    if isinstance(nilai, str):
        s = nilai.strip().lstrip("*").strip()
        if re.match(r"\d{4}-\d{2}-\d{2}", s):
            return dt.date.fromisoformat(s[:10]).replace(day=1)
        m = re.match(r"([A-Za-z]{3,9})-(\d{2})$", s)
        if m and m.group(1).lower() in BULAN:
            return dt.date(2000 + int(m.group(2)), BULAN[m.group(1).lower()], 1)
    return None


def _angka(nilai):
    if nilai is None or nilai == "" or nilai == "-":
        return None
    try:
        return float(nilai)
    except (TypeError, ValueError):
        return None


def _cari_sheet_tabel(wb, nomor: int):
    """Sheet dicari dari judul A1 ('Tabel 6 ...'), karena nama sheet tidak seragam."""
    for ws in wb.worksheets:
        m = re.match(r"\s*Tabel\s+(\d+)", str(ws["A1"].value or ""), re.IGNORECASE)
        if m and int(m.group(1)) == nomor:
            return ws
    raise ValueError(f"Sheet Tabel {nomor} tidak ditemukan")


def _baca_sheet(ws, nama_kolom: tuple, rilis: str) -> list[dict]:
    periode_kolom = []
    for sel in ws[2]:
        p = _periode_dari_sel(sel.value)
        if p is not None:
            periode_kolom.append((sel.column, p))
    if not periode_kolom:
        raise ValueError(f"{ws.title}: tidak ada periode di baris 2")

    hasil = []
    pulau_aktif = ""
    for r in range(4, ws.max_row + 1):
        label_sel = ws.cell(r, 1).value or ws.cell(r, 2).value
        if label_sel is None:
            continue
        label = str(label_sel).strip()
        if label.lower().startswith(("catatan", "note")):
            break
        baris = klasifikasi_label(label)
        if baris is None:
            continue
        if baris.jenis == "subtotal":
            pulau_aktif = baris.nama
            pulau = baris.pulau
        elif baris.jenis == "total":
            pulau = "Nasional"
        else:
            pulau = pulau_aktif
        for kolom_awal, periode in periode_kolom:
            nilai = {
                nama: _angka(ws.cell(r, kolom_awal + i).value)
                for i, nama in enumerate(nama_kolom)
            }
            hasil.append({
                "rilis": rilis,
                "periode": periode.isoformat(),
                "lokasi": baris.nama,
                "pulau_grup": pulau,
                "jenis_baris": baris.jenis,
                **nilai,
            })
    return hasil


def baca_berkas_lpbbti(path: Path, rilis: str, kolom_t6: tuple, kolom_t9: tuple):
    """Kembalikan (baris_tabel_6, baris_tabel_9) untuk satu berkas rilis."""
    wb = openpyxl.load_workbook(path, data_only=True)
    t6 = _baca_sheet(_cari_sheet_tabel(wb, 6), kolom_t6, rilis)
    t9 = _baca_sheet(_cari_sheet_tabel(wb, 9), kolom_t9, rilis)
    return t6, t9
