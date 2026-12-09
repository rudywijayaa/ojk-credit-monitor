"""
Parse Tabel 6 (penyaluran) dan Tabel 9 (outstanding + TWP90) dari file
STATISTIK LPBBTI / Fintech Lending / P2P Lending bulanan OJK.

Versi 2: mendukung format lama (2022-2023) dan baru (2023-2025).
- Sheet dicari dari judul A1 ("Tabel 6", "Tabel 9"), bukan nama sheet.
- Periode dibaca dari baris 2 (tanggal asli atau teks "*Jan-22").
- Jumlah periode per file boleh berbeda (12, 13, 14, 20 bulan).

Output: data/processed/lpbbti_t6_long.csv dan lpbbti_t9_long.csv
"""
import re
import sys
import glob
import os
import datetime as dt
import warnings
import openpyxl
import pandas as pd

warnings.filterwarnings("ignore")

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

RAW_DIR = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
LOG_PATH = "logs/parse_lpbbti.log"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

log_lines = []


def log(msg):
    print(msg)
    log_lines.append(msg)


def release_from_filename(path):
    """Ambil bulan dan tahun rilis dari nama file, mis. Okt_2022_v3, Juni_2024."""
    name = os.path.basename(path).lower()
    tokens = re.findall(r"[a-z]+", name)
    year = re.search(r"(20\d{2})", name)
    month = None
    for t in tokens:
        if t in BULAN:
            month = BULAN[t]
            break
    if not month or not year:
        raise ValueError(f"Nama file tidak dikenali: {path}")
    return dt.date(int(year.group(1)), month, 1)


def parse_period(v):
    """Terima datetime, string ISO, atau teks seperti '*Jan-22'. Kembalikan date atau None."""
    if isinstance(v, dt.datetime):
        return v.date().replace(day=1)
    if isinstance(v, str):
        s = v.strip().lstrip("*").strip()
        if re.match(r"\d{4}-\d{2}-\d{2}", s):
            return dt.date.fromisoformat(s[:10]).replace(day=1)
        m = re.match(r"([A-Za-z]{3,9})-(\d{2})$", s)
        if m and m.group(1).lower() in BULAN:
            return dt.date(2000 + int(m.group(2)), BULAN[m.group(1).lower()], 1)
    return None


def find_periods(ws):
    """Kembalikan list (kolom_awal, tanggal) dari baris 2."""
    out = []
    for c in ws[2]:
        p = parse_period(c.value)
        if p is not None:
            out.append((c.column, p))
    return out


def find_table_sheet(wb, number):
    """Cari sheet berdasarkan judul A1, misalnya 'Tabel 6 ...'."""
    for ws in wb.worksheets:
        a1 = str(ws["A1"].value or "")
        m = re.match(r"\s*Tabel\s+(\d+)", a1, re.I)
        if m and m.group(1) == str(number):
            return ws
    raise ValueError(f"Sheet Tabel {number} tidak ditemukan")


def to_num(v):
    if v is None or v == "" or v == "-":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse_sheet(ws, metric_names, release):
    periods = find_periods(ws)
    if not periods:
        raise ValueError(f"{ws.title}: tidak ada periode di baris 2")

    rows = []
    section = None
    for r in range(4, ws.max_row + 1):
        label_cell = ws.cell(r, 1).value or ws.cell(r, 2).value
        if label_cell is None:
            continue
        label = str(label_cell).strip()
        if label.lower().startswith(("catatan", "note")):
            break
        if re.fullmatch(r"a\.\s*Jawa", label, re.I):
            section, kind, name = "Jawa", "subtotal", "Jawa"
        elif re.fullmatch(r"b\.\s*Luar Jawa", label, re.I):
            section, kind, name = "Luar Jawa", "subtotal", "Luar Jawa"
        elif label.upper() == "JUMLAH":
            section, kind, name = "Nasional", "total", "JUMLAH"
        else:
            m = re.match(r"^\d+\.\s*(.+)$", label)
            if not m:
                continue
            kind, name = "provinsi", m.group(1).strip()
        for col_start, periode in periods:
            vals = {}
            for i, metric in enumerate(metric_names):
                vals[metric] = to_num(ws.cell(r, col_start + i).value)
            rows.append({
                "rilis": release.isoformat(),
                "periode": periode.isoformat(),
                "lokasi": name,
                "pulau_grup": section,
                "jenis_baris": kind,
                **vals,
            })
    return len(periods), rows


def process_file(path):
    release = release_from_filename(path)
    wb = openpyxl.load_workbook(path, data_only=True)
    n6, t6 = parse_sheet(find_table_sheet(wb, 6), ["penerima", "penyaluran"], release)
    n9, t9 = parse_sheet(find_table_sheet(wb, 9), ["rekening", "outstanding", "twp90"], release)
    # Jumlah periode T6 dan T9 boleh berbeda (contoh: file April 2024 punya
    # Maret 2023 di T6 saja). Setiap tabel diproses sendiri.
    return (n6, n9), t6, t9


def main():
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.xlsx")))
    if not files:
        log(f"Tidak ada file xlsx di {RAW_DIR}")
        sys.exit(1)

    all6, all9 = [], []
    errors = []
    for f in files:
        try:
            n, t6, t9 = process_file(f)
            all6 += t6
            all9 += t9
            log(f"OK  {os.path.basename(f)}  periode(t6,t9)={n}  t6={len(t6)}  t9={len(t9)}")
        except Exception as e:
            errors.append((os.path.basename(f), str(e)))
            log(f"GAGAL {os.path.basename(f)}: {e}")

    if errors:
        log(f"Ada {len(errors)} file gagal. Output tidak ditulis.")
        with open(LOG_PATH, "w") as fh:
            fh.write("\n".join(log_lines) + "\n")
        sys.exit(1)

    df6 = pd.DataFrame(all6)
    df9 = pd.DataFrame(all9)
    df6.to_csv(os.path.join(OUT_DIR, "lpbbti_t6_long.csv"), index=False)
    df9.to_csv(os.path.join(OUT_DIR, "lpbbti_t9_long.csv"), index=False)
    log(f"Total file: {len(files)}")
    log(f"Tabel 6 total baris: {len(df6)}")
    log(f"Tabel 9 total baris: {len(df9)}")

    with open(LOG_PATH, "w") as fh:
        fh.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()
