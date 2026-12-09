"""
Gabung Tabel 6 dan 9, lalu ambil nilai terbaru per (periode, lokasi, kolom).

Aturan:
- Rilis terbaru yang punya nilai tidak kosong untuk kolom tersebut yang dipakai.
  (groupby.last() melewati NaN per kolom.)
- rilis_terakhir = rilis terbaru yang memberi baris tersebut.

Input : data/processed/lpbbti_t6_long.csv, lpbbti_t9_long.csv
Output: data/processed/lpbbti_latest.csv
"""
import os
import pandas as pd

PROC = "data/processed"
KEY = ["periode", "lokasi", "pulau_grup", "jenis_baris"]
VALUE_COLS = ["penerima", "penyaluran", "rekening", "outstanding", "twp90"]

t6 = pd.read_csv(os.path.join(PROC, "lpbbti_t6_long.csv"))
t9 = pd.read_csv(os.path.join(PROC, "lpbbti_t9_long.csv"))

merged = t6.merge(t9, on=KEY + ["rilis"], how="outer", validate="one_to_one")

# Buang baris tanpa nilai sama sekali
merged = merged[merged[VALUE_COLS].notna().any(axis=1)]
merged = merged.sort_values("rilis")

# Nilai terbaru non-kosong per kolom
latest = merged.groupby(KEY, as_index=False)[VALUE_COLS].last()

# Rilis terbaru yang memberi baris ini
rilis_terakhir = merged.groupby(KEY, as_index=False)["rilis"].max() \
    .rename(columns={"rilis": "rilis_terakhir"})
latest = latest.merge(rilis_terakhir, on=KEY, how="left")

latest["periode"] = pd.to_datetime(latest["periode"])
latest = latest.sort_values(["periode", "pulau_grup", "lokasi"]).reset_index(drop=True)
latest.to_csv(os.path.join(PROC, "lpbbti_latest.csv"), index=False)

print("baris latest:", len(latest))
print("periode:", latest.periode.min().date(), "s.d.", latest.periode.max().date(),
      "| jumlah periode:", latest.periode.nunique())
