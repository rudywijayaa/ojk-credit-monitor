"""Uji aturan domain. Tidak butuh file sumber."""
import unittest
from datetime import date

from ojk_monitor.domain.aturan import (
    Baris,
    bulan_dari_nama_berkas,
    klasifikasi_label,
    pilih_nilai_terbaru,
)
from ojk_monitor.domain.nama import standarkan_nama_bps
from ojk_monitor.domain.suku_bunga import seri_bulanan


class NamaBerkas(unittest.TestCase):
    def test_format_umum(self):
        self.assertEqual(bulan_dari_nama_berkas("STATISTIK_LPBBTI_Juni_2024.xlsx"), date(2024, 6, 1))

    def test_singkatan_dan_versi(self):
        self.assertEqual(bulan_dari_nama_berkas("STATISTIK_Fintech_Lending_Okt_2022_v3.xlsx"), date(2022, 10, 1))
        self.assertEqual(bulan_dari_nama_berkas("STATISTIK_Fintech_Lending_Des_2022.xlsx"), date(2022, 12, 1))

    def test_format_periode(self):
        self.assertEqual(bulan_dari_nama_berkas("Statistik_P2P_Lending_Periode_Maret_2024.xlsx"), date(2024, 3, 1))

    def test_tanpa_bulan_gagal(self):
        with self.assertRaises(ValueError):
            bulan_dari_nama_berkas("catatan.xlsx")


class KlasifikasiLabel(unittest.TestCase):
    def test_subtotal_jawa(self):
        self.assertEqual(klasifikasi_label("    a. Jawa"), Baris("subtotal", "Jawa", "Jawa"))

    def test_subtotal_luar_jawa(self):
        self.assertEqual(klasifikasi_label("b. Luar Jawa"), Baris("subtotal", "Luar Jawa", "Luar Jawa"))

    def test_total_nasional(self):
        self.assertEqual(klasifikasi_label("JUMLAH"), Baris("total", "JUMLAH", "Nasional"))

    def test_provinsi_dengan_nomor(self):
        self.assertEqual(klasifikasi_label("26. Maluku").nama, "Maluku")

    def test_bukan_data(self):
        self.assertIsNone(klasifikasi_label("Catatan : "))
        self.assertIsNone(klasifikasi_label(""))


class PilihNilaiTerbaru(unittest.TestCase):
    KUNCI = ("periode", "lokasi")
    KOLOM = ("rekening", "outstanding")

    def test_rilis_terbaru_menang(self):
        baris = [
            {"rilis": "2024-06-01", "periode": "2024-06", "lokasi": "X", "rekening": 100.0, "outstanding": 1.0},
            {"rilis": "2025-01-01", "periode": "2024-06", "lokasi": "X", "rekening": 110.0, "outstanding": 1.1},
        ]
        hasil = pilih_nilai_terbaru(baris, self.KUNCI, self.KOLOM)
        self.assertEqual(hasil[0]["rekening"], 110.0)
        self.assertEqual(hasil[0]["rilis_terakhir"], "2025-01-01")

    def test_kolom_kosong_diambil_dari_rilis_sebelumnya(self):
        baris = [
            {"rilis": "2023-03-01", "periode": "2023-03", "lokasi": "X", "rekening": 236181.0, "outstanding": 10.0},
            {"rilis": "2024-04-01", "periode": "2023-03", "lokasi": "X", "rekening": None, "outstanding": None},
        ]
        hasil = pilih_nilai_terbaru(baris, self.KUNCI, self.KOLOM)
        self.assertEqual(hasil[0]["rekening"], 236181.0)
        # Baris rilis 2024-04 tidak punya nilai sama sekali, jadi tidak dihitung sebagai rilis terakhir.
        # Perilaku ini sama dengan pipeline sebelum refactor (lihat docs/keputusan.md).
        self.assertEqual(hasil[0]["rilis_terakhir"], "2023-03-01")

    def test_nan_dianggap_kosong(self):
        nan = float("nan")
        baris = [
            {"rilis": "2023-03-01", "periode": "2023-03", "lokasi": "X", "rekening": 5.0, "outstanding": 1.0},
            {"rilis": "2024-04-01", "periode": "2023-03", "lokasi": "X", "rekening": nan, "outstanding": nan},
        ]
        hasil = pilih_nilai_terbaru(baris, self.KUNCI, self.KOLOM)
        self.assertEqual(hasil[0]["rekening"], 5.0)

    def test_baris_semua_kosong_dibuang(self):
        baris = [{"rilis": "2023-07-01", "periode": "2023-07", "lokasi": "Papua", "rekening": None, "outstanding": None}]
        self.assertEqual(pilih_nilai_terbaru(baris, self.KUNCI, self.KOLOM), [])


class SeriBulanan(unittest.TestCase):
    def test_isi_bulan_tanpa_rapat(self):
        rapat = [
            {"tanggal_rapat": "2022-01-20", "bi_rate_pct": 3.5},
            {"tanggal_rapat": "2022-03-17", "bi_rate_pct": 3.75},
        ]
        seri = seri_bulanan(rapat)
        self.assertEqual([r["periode"] for r in seri], ["2022-01-01", "2022-02-01", "2022-03-01"])
        self.assertEqual(seri[1]["bi_rate_pct"], 3.5)
        self.assertEqual(seri[1]["sumber"], "berlaku dari rapat sebelumnya")

    def test_dua_rapat_sebulan_ditolak(self):
        rapat = [
            {"tanggal_rapat": "2022-01-05", "bi_rate_pct": 3.5},
            {"tanggal_rapat": "2022-01-20", "bi_rate_pct": 3.5},
        ]
        with self.assertRaises(ValueError):
            seri_bulanan(rapat)


class Nama(unittest.TestCase):
    def test_standarkan_ejaan_ojk(self):
        self.assertEqual(standarkan_nama_bps("PROV ACEH"), "Nangroe Aceh Darussalam")
        self.assertEqual(standarkan_nama_bps("PROV DI YOGYAKARTA"), "DI Yogyakarta")
        self.assertEqual(standarkan_nama_bps("PROV SUMATERA UTARA"), "Sumatera Utara")


if __name__ == "__main__":
    unittest.main()
