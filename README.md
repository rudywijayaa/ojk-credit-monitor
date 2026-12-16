# OJK Credit Monitor

Pipeline data kredit fintech lending (LPBBTI) dari OJK: membaca file mentah yang berantakan, memverifikasinya, lalu menghasilkan laporan risiko per provinsi untuk pengawasan.

## Masalah dan pembaca

Pengawas perlu tahu di mana kredit mulai bermasalah, seberapa besar nilainya, dan apakah itu gejala satu segmen atau risiko yang lebih luas. Data OJK tersedia bulanan, tapi tersebar di banyak file dengan format yang berubah dan revisi antar rilis. Proyek ini membuatnya bisa dibaca dan dipercaya.

Pembaca utama: analis pengawasan OJK (simulasi). Pembaca sekunder: pemberi pinjaman.

## Cakupan data

- **Periode analisis: Desember 2021 sampai Desember 2025** (49 bulan, tanpa celah).
- 48 file rilis bulanan OJK (LPBBTI, Fintech Lending, P2P Lending), format lama.
- Tiap file berisi 12 sampai 20 bulan, jadi ada tumpang tindih antar rilis.
- Jumlah provinsi: 34 sebelum pemekaran Papua (sampai Juni 2024), 38 sesudahnya.
- BI Rate (BI-7Day-RR) dan inflasi provinsi BPS (2024 sampai 2025) sebagai data pendukung.

**Data 2026 tidak dipakai untuk analisis utama.** Alasannya ada di `docs/keputusan.md` (D-16 dan D-17): format dan definisinya berbeda dari 2025, dan belum ada bulan overlap yang bisa dibandingkan.

## Satuan

- Penyaluran dan outstanding: miliar Rp.
- Penerima pinjaman: akun. Rekening aktif: entitas.
- TWP90: rasio desimal (0,0325 = 3,25%).
- TWP90 di sini adalah rasio macet terhadap outstanding **provinsi** (definisi POJK: pinjaman telat lebih dari 90 hari dibagi total outstanding).

## Cara jalan

Satu perintah dari folder proyek:

```
chmod +x run.sh   # sekali saja
./run.sh
```

Skrip ini menjalankan tes dulu. Kalau ada tes yang gagal, pipeline berhenti.

Atau langsung dengan Python:

```
python3 -m ojk_monitor                       # bangun data dan laporan
python3 -m unittest discover -s tests -t .   # jalankan tes
```

## Struktur kode

```
ojk_monitor/
├── config.py                 # path dan konstanta sumber
├── __main__.py               # titik masuk: python -m ojk_monitor
├── domain/                   # aturan murni, tanpa pandas/openpyxl/sqlite
│   ├── aturan.py             # nama berkas, label baris, dedup nilai terbaru
│   ├── suku_bunga.py         # BI Rate ke seri bulanan
│   └── nama.py               # standarisasi nama provinsi
├── infrastructure/           # baca dan tulis file
│   ├── sumber_excel.py       # Tabel 6 dan 9 dari xlsx OJK
│   ├── sumber_bps_bi.py      # BI Rate (xlsx) dan inflasi BPS (csv)
│   └── penyimpanan.py        # CSV dan SQLite
└── application/
    └── pipeline.py           # urutan tahap pipeline
sql/q0_audit.sql … q7_growth_vs_twp90.sql   # satu query per file
tests/                        # tes domain dan kualitas data
docs/keputusan.md             # catatan keputusan D-01 sampai D-17
archive/skrip_awal/           # skrip awal, hanya referensi
```

Aturan ketergantungan: `domain` tidak mengimpor pandas, openpyxl, atau sqlite. Dengan begitu aturan bisa diuji tanpa file sumber.

## Output

- `reports/*.csv`: hasil tiap query analisis.
- `data/processed/warehouse.sqlite`: database hasil load.
- `data/processed/lpbbti_t6_long.csv`: Tabel 6 per rilis, format panjang.
- `data/processed/lpbbti_t9_long.csv`: Tabel 9 per rilis, format panjang.
- `data/processed/lpbbti_latest.csv`: satu baris per periode-lokasi, versi terbaru tiap nilai.
  - Kolom `rilis_terakhir`: rilis terbaru yang memberi baris itu.

## Aturan dedup

Untuk setiap periode, lokasi, dan kolom, nilai dari rilis paling baru yang punya nilai tidak kosong dipakai. Baris tanpa nilai sama sekali dibuang dulu. `rilis_terakhir` hanya menghitung rilis yang memberi nilai apa pun.

## Catatan kualitas data

1. **Juni 2024 punya dua versi.** Rilis Juni 2024 memberi total rekening 18.332.032 dan outstanding 66.987,69 miliar. Rilis Juli 2024 sampai Desember 2025 memberi 18.215.713 dan 66.788,53 miliar. Dedup memakai rilis terbaru, jadi yang dipakai 18.215.713. Arah revisinya belum dipastikan, perlu dicek ke portal OJK sebelum menyebut revisi sebagai temuan.
2. **Januari dan Februari 2022 direvisi.** Rilis awal memberi nilai berbeda dari rilis Maret 2022 dan seterusnya. Dedup memakai rilis terbaru.
3. **File Maret 2022 kosong untuk Januari dan Februari 2022.** Baris itu tidak punya nilai, jadi dibuang saat dedup.
4. **Nama file tidak selalu sama dengan isi.** File "Maret 2022" berisi data Januari sampai Desember 2022. Rilis dibaca dari nama file, jadi urutan rilis bisa berbeda dari urutan waktu sebenarnya. Sheet Cover bisa dicek untuk memastikan.
5. **Selisih subtotal Februari 2023.** Outstanding Jawa dan nasional di sumber lebih besar 38,15 miliar Rp dari jumlah provinsinya. Selisihnya sama di semua rilis yang memuat Februari 2023, jadi bukan revisi. Penyebabnya belum diketahui. Dicatat, tidak diubah.
6. **Periode Maret 2023 di file April 2024.** Hanya ada di Tabel 6, tidak di Tabel 9. Kedua tabel diproses terpisah.
7. **Format sumber berbeda.** Header periode bisa berupa tanggal asli atau teks seperti "*Jan-22". Sheet dicari dari judul "Tabel 6" dan "Tabel 9", bukan nama sheet.
8. **Peringatan DrawingML dari openpyxl.** Saat membaca file OJK muncul peringatan bahwa gambar atau bentuk di file Excel tidak ikut terbaca. Data angka tetap lengkap. Lihat D-14.
9. **Pangsa TWP90 format 2026 (tidak dipakai).** Angka TWP90 DATI1 di Portal Data 2026 adalah pangsa macet provinsi terhadap outstanding nasional. Rasio provinsi tidak bisa dibandingkan langsung dengan 2025. April 2026 konvensional juga tidak konsisten. Lihat D-16.

## Validasi

- Penjumlahan provinsi sama dengan subtotal Jawa dan Luar Jawa, serta baris JUMLAH, untuk rekening, penerima, dan penyaluran di semua rilis.
- Outstanding cocok kecuali Februari 2023 (catatan 5).
- Setiap periode di `lpbbti_latest.csv` punya baris JUMLAH dengan nilai tidak kosong.
- Nilai Juni 2024 memakai rilis terbaru (18.215.713).

## Query analisis (`sql/q*.sql`)

- Q0 audit: total nasional vs jumlah provinsi per periode.
- Q1 agregasi Jawa vs Luar Jawa dengan TWP90 tertimbang outstanding.
- Q2 kontribusi provinsi terhadap outstanding bulan terakhir.
- Q3 kenaikan TWP90 bulan ke bulan (LAG).
- Q4 perubahan TWP90 year-on-year.
- Q5 ranking risiko per bulan (DENSE_RANK).
- Q6 frekuensi masuk top 5.
- Q7 pertumbuhan outstanding vs perubahan TWP90.

Hasil tiap query ada di `reports/`. Semua query sudah diuji dan jalan. Q0 menangkap selisih 38,15 miliar Rp di Februari 2023 (catatan 5).

## Belum dikerjakan

- Q8: lag BI Rate terhadap TWP90 per pulau (rencana).
- Q9: suku bunga riil (rencana, label eksplorasi).
- Tes pangsa: jumlah pangsa provinsi harus sama dengan total nasional per bulan.
- Laporan Excel dan dashboard Power BI.
- Perbandingan dengan Pentaho.