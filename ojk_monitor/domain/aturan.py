"""
Aturan domain murni: tidak boleh mengimpor pandas, openpyxl, atau sqlite.
Semua fungsi di sini bisa diuji tanpa file sumber.
"""
import math
import re
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional

BULAN = {
    "jan": 1, "januari": 1,
    "feb": 2, "februari": 2,
    "mar": 3, "maret": 3,
    "apr": 4, "april": 4,
    "mei": 5, "may": 5,
    "jun": 6, "juni": 6, "june": 6,
    "jul": 7, "juli": 7, "july": 7,
    "agu": 8, "agustus": 8, "aug": 8, "august": 8, "ags": 8,
    "sep": 9, "sept": 9, "september": 9,
    "okt": 10, "oktober": 10, "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "des": 12, "desember": 12, "dec": 12, "december": 12,
}

LABEL_JENIS_JAWA = "Jawa"
LABEL_JENIS_LUAR_JAWA = "Luar Jawa"
LABEL_NASIONAL = "JUMLAH"


@dataclass(frozen=True)
class Baris:
    """Satu baris data pada Tabel 6 atau 9, setelah label dikenali."""
    jenis: str     # "provinsi", "subtotal", atau "total"
    nama: str      # nama provinsi atau nama agregat
    pulau: str     # "Jawa", "Luar Jawa", atau "Nasional"


def bulan_dari_nama_berkas(nama_berkas: str) -> date:
    """
    Ambil bulan dan tahun rilis dari nama file.
    Contoh: 'Statistik_LPBBTI_Juni_2024.xlsx' -> 2024-06-01.
    """
    teks = nama_berkas.lower()
    kata = re.findall(r"[a-z]+", teks)
    tahun = re.search(r"(20\d{2})", teks)
    bulan = next((BULAN[k] for k in kata if k in BULAN), None)
    if bulan is None or tahun is None:
        raise ValueError(f"Nama berkas tidak dikenali: {nama_berkas}")
    return date(int(tahun.group(1)), bulan, 1)


def klasifikasi_label(label: str) -> Optional[Baris]:
    """
    Kenali label baris sumber. Kembalikan None untuk baris yang bukan data.
    'a. Jawa' -> subtotal Jawa, 'b. Luar Jawa' -> subtotal luar Jawa,
    'JUMLAH' -> total nasional, '12. Papua' -> provinsi Papua.
    """
    s = label.strip()
    if re.fullmatch(r"a\.\s*Jawa", s, re.IGNORECASE):
        return Baris("subtotal", LABEL_JENIS_JAWA, LABEL_JENIS_JAWA)
    if re.fullmatch(r"b\.\s*Luar Jawa", s, re.IGNORECASE):
        return Baris("subtotal", LABEL_JENIS_LUAR_JAWA, LABEL_JENIS_LUAR_JAWA)
    if s.upper() == LABEL_NASIONAL:
        return Baris("total", LABEL_NASIONAL, "Nasional")
    m = re.match(r"^\d+\.\s*(.+)$", s)
    if m:
        return Baris("provinsi", m.group(1).strip(), "")  # pulau diisi dari konteks
    return None


def _kosong(v) -> bool:
    """None atau NaN dianggap kosong. Dipakai juga untuk NaN dari pandas."""
    return v is None or (isinstance(v, float) and math.isnan(v))


def pilih_nilai_terbaru(
    baris: Iterable[dict],
    kunci: tuple,
    kolom_nilai: tuple,
) -> list[dict]:
    """
    Dedup per kunci dan per kolom.

    Untuk setiap kunci dan kolom, nilai non-kosong dari rilis paling baru dipakai.
    Baris tanpa nilai sama sekali dibuang dulu.
    rilis_terakhir = rilis terbaru yang memberi nilai apa pun untuk kunci itu.

    Rilis dibandingkan sebagai teks ISO (YYYY-MM-DD), jadi urutan leksikografis = urutan waktu.
    """
    terurut = sorted(
        (b for b in baris if any(not _kosong(b.get(c)) for c in kolom_nilai)),
        key=lambda b: b["rilis"],
    )
    hasil: dict[tuple, dict] = {}
    for b in terurut:
        k = tuple(b[f] for f in kunci)
        entri = hasil.setdefault(k, {f: b[f] for f in kunci})
        for c in kolom_nilai:
            if not _kosong(b.get(c)):
                entri[c] = b[c]
        entri["rilis_terakhir"] = b["rilis"]
    for entri in hasil.values():
        for c in kolom_nilai:
            if _kosong(entri.get(c)):
                entri[c] = None
    return list(hasil.values())


def selisih_nasional_vs_provinsi(provinsi_nilai: list[float], nilai_nasional: float) -> float:
    """Selisih total nasional dikurangi jumlah provinsi. Harus nol atau dicatat."""
    return nilai_nasional - sum(provinsi_nilai)
