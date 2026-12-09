"""Satu tempat untuk path dan konstanta sumber. Tidak ada logika di sini."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"
LOG_DIR = ROOT / "logs"
DB_PATH = PROCESSED_DIR / "warehouse.sqlite"

# Kolom nilai pada Tabel 6 dan Tabel 9 (urutan sama dengan kolom di sumber)
KOLOM_TABEL_6 = ("penerima", "penyaluran")
KOLOM_TABEL_9 = ("rekening", "outstanding", "twp90")
KOLOM_NILAI = ("penerima", "penyaluran", "rekening", "outstanding", "twp90")
KUNCI_BARIS = ("periode", "lokasi", "pulau_grup", "jenis_baris")
