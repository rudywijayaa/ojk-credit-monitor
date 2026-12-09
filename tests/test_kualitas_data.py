"""
Uji kualitas data dan karakterisasi hasil.
Membaca output di data/processed dan reports/. Lewati jika pipeline belum dijalankan.
Angka di sini dikunci dari hasil yang sudah diverifikasi sebelum refactor.
"""
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
LATEST = PROC / "lpbbti_latest.csv"
T6 = PROC / "lpbbti_t6_long.csv"
T9 = PROC / "lpbbti_t9_long.csv"
KUNCI = ["periode", "lokasi", "pulau_grup", "jenis_baris"]
SELISIH_FEB_2023 = 38.15  # miliar Rp, sudah dicatat di README (catatan 5)


def _ada(*paths):
    return all(p.exists() for p in paths)


@unittest.skipUnless(_ada(LATEST), "lpbbti_latest.csv belum dibuat")
class DataLatest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_csv(LATEST)

    def test_jumlah_baris_dan_periode(self):
        self.assertEqual(len(self.df), 1885)
        self.assertEqual(self.df.periode.nunique(), 49)
        self.assertEqual(self.df.periode.min(), "2021-12-01")
        self.assertEqual(self.df.periode.max(), "2025-12-01")

    def test_tidak_ada_duplikat_kunci(self):
        self.assertEqual(int(self.df.duplicated(KUNCI).sum()), 0)

    def test_jumlah_provinsi_mengikuti_pemekaran_papua(self):
        n = self.df[self.df.jenis_baris == "provinsi"].groupby("periode").lokasi.nunique()
        self.assertTrue((n[n.index < "2024-07-01"] == 34).all())
        self.assertTrue((n[n.index >= "2024-07-01"] == 38).all())

    def test_twp90_dalam_rentang_wajar(self):
        t = self.df.twp90.dropna()
        self.assertTrue(((t >= 0) & (t <= 1)).all())

    def test_juni_2024_memakai_rilis_terbaru(self):
        # Keputusan D-01: nilai dari rilis terbaru (lihat docs/keputusan.md)
        nas = self.df[(self.df.periode == "2024-06-01") & (self.df.lokasi == "JUMLAH")]
        self.assertAlmostEqual(float(nas.rekening.iloc[0]), 18215713.0)

    def test_tidak_ada_nilai_kosong_di_nasional(self):
        nas = self.df[self.df.lokasi == "JUMLAH"]
        self.assertEqual(int(nas[["rekening", "outstanding", "twp90"]].isna().sum().sum()), 0)


@unittest.skipUnless(_ada(T6, T9), "tabel long belum dibuat")
class RekonsiliasiPerRilis(unittest.TestCase):
    """Total nasional = jumlah provinsi, untuk setiap rilis dan setiap periode."""

    @classmethod
    def setUpClass(cls):
        cls.t6 = pd.read_csv(T6)
        cls.t9 = pd.read_csv(T9)

    def _selisih(self, df, kolom):
        out = []
        for (rilis, periode), g in df.groupby(["rilis", "periode"]):
            prov = g[g.jenis_baris == "provinsi"][kolom].sum()
            nas = g[g.jenis_baris == "total"][kolom]
            if nas.isna().all():
                continue
            out.append((rilis, periode, float(nas.sum() - prov)))
        return out

    def test_rekening_dan_penerima_cocok_semua_rilis(self):
        for rilis, periode, d in self._selisih(self.t9, "rekening"):
            self.assertLessEqual(abs(d), 1, f"rekening {rilis} {periode}")
        for rilis, periode, d in self._selisih(self.t6, "penerima"):
            self.assertLessEqual(abs(d), 1, f"penerima {rilis} {periode}")

    def test_penyaluran_cocok_semua_rilis(self):
        for rilis, periode, d in self._selisih(self.t6, "penyaluran"):
            self.assertLessEqual(abs(d), 1, f"penyaluran {rilis} {periode}")

    def test_outstanding_hanya_gagal_di_februari_2023(self):
        gagal = {(r, p): d for r, p, d in self._selisih(self.t9, "outstanding") if abs(d) > 1}
        self.assertTrue(gagal, "pengecualian Februari 2023 seharusnya masih terdeteksi")
        for (rilis, periode), d in gagal.items():
            self.assertEqual(periode, "2023-02-01", "hanya Februari 2023 yang boleh gagal")
            self.assertAlmostEqual(abs(d), SELISIH_FEB_2023, places=1)


@unittest.skipUnless(_ada(REPORTS / "q0_audit.csv"), "laporan belum dibuat")
class LaporanQuery(unittest.TestCase):
    def test_audit_maksimal_selisih_hanya_februari_2023(self):
        q0 = pd.read_csv(REPORTS / "q0_audit.csv")
        besar = q0[q0.selisih_outstanding.abs() > 1]
        self.assertEqual(besar.periode.tolist(), ["2023-02-01"])

    def test_jumlah_baris_laporan(self):
        ukuran = {
            "q0_audit": 49, "q1_pulau": 98, "q2_kontribusi": 10, "q3_mom": 20,
            "q4_yoy": 38, "q5_ranking": 38, "q6_top5_frekuensi": 17, "q7_growth_vs_twp90": 38,
        }
        for nama, n in ukuran.items():
            self.assertEqual(len(pd.read_csv(REPORTS / f"{nama}.csv")), n, nama)


if __name__ == "__main__":
    unittest.main()
