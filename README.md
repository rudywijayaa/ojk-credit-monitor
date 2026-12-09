# OJK Credit Monitor: Tahap 3 (48 file, Desember 2021 sampai Desember 2025)

## Cakupan data
- 48 file rilis bulanan dari OJK (LPBBTI, Fintech Lending, P2P Lending), rilis Januari 2022 sampai Desember 2025.
- Tiap file berisi sejumlah bulan, biasanya 12 sampai 20. Jadi ada tumpang tindih antar rilis.
- Periode unik: Desember 2021 sampai Desember 2025 (49 bulan, tanpa celah).
- Jumlah provinsi berubah: 34 sebelum pemekaran Papua, 38 sesudahnya.

## Satuan
- Penyaluran dan outstanding: miliar Rp.
- Penerima pinjaman: akun. Rekening aktif: entitas.
- TWP90: rasio desimal (0,0325 = 3,25%).

## Cara jalan
Satu perintah dari root folder proyek:
```
chmod +x run.sh   # sekali saja
./run.sh
```
Skrip ini menjalankan tes dulu, lalu membangun data dan laporan. Kalau ada tes yang gagal, pipeline berhenti.

Atau langsung dengan Python:
```
python3 -m ojk_monitor        # bangun data dan laporan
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
docs/keputusan.md             # catatan keputusan D-01 sampai D-10
archive/skrip_awal/           # skrip awal, hanya referensi
```

Aturan ketergantungan: `domain` tidak mengimpor pandas, openpyxl, atau sqlite. Dengan begitu aturan bisa diuji tanpa file sumber.

## Output
- `reports/*.csv`: hasil tiap query analisis.
- `data/processed/warehouse.sqlite`: database hasil load.
- `data/processed/lpbbti_t6_long.csv`: Tabel 6 per rilis, format panjang.
- `data/processed/lpbbti_t9_long.csv`: Tabel 9 per rilis, format panjang.
- `data/processed/lpbbti_latest.csv`: satu baris per periode-lokasi, 1.885 baris.
  - Kolom `rilis_terakhir`: rilis terbaru yang memberi baris itu.

## Aturan dedup
Untuk setiap periode, lokasi, dan kolom, nilai dari rilis paling baru yang punya nilai tidak kosong dipakai. Baris tanpa nilai sama sekali dibuang dulu.

## Catatan kualitas data
1. **Juni 2024 punya dua versi.** Rilis Juni 2024 (file Juni 2024) memberi total rekening 18.332.032 dan outstanding 66.987,69 miliar. Semua rilis lain, dari Juli 2024 sampai Desember 2025, memberi 18.215.713 dan 66.788,53 miliar. Dedup memakai rilis terbaru, jadi nilai yang dipakai 18.215.713. Mana yang benar belum dipastikan. Cek di portal OJK sebelum menyebut revisi sebagai temuan. Catatan kaki file Januari 2025 dan seterusnya menyebut "terdapat revisi data periode Juni 2024", jadi perlu dicek arah revisinya.
2. **Januari dan Februari 2022 direvisi.** Rilis Januari dan Februari 2022 memberi nilai berbeda dari rilis Maret 2022 dan seterusnya. Dedup memakai rilis terbaru.
3. **File Maret 2022 kosong untuk Januari dan Februari 2022.** Baris Januari dan Februari 2022 di file ini tidak punya nilai. Parser tetap mencatatnya, dan dedup membuangnya.
4. **Nama file tidak sama dengan isi.** File "Maret 2022" berisi data Januari sampai Desember 2022. File "Januari 2022" juga berisi Desember 2021. Rilis dibaca dari nama file, jadi urutan rilis mungkin tidak sama dengan urutan waktu sebenarnya. Cek sampul (sheet Cover) kalau mau memastikan.
5. **Selisih subtotal Februari 2023.** Outstanding Jawa dan nasional di sumber lebih besar 38,15 miliar Rp dari jumlah provinsinya. Selisih sama di semua rilis yang memuat Februari 2023, jadi bukan revisi. Penyebab belum diketahui. Dicatat, tidak diubah.
6. **Periode Maret 2023 di file April 2024.** File ini punya Maret 2023 di Tabel 6 saja, tidak di Tabel 9. Parser memproses kedua tabel secara terpisah, dan dedup mengambil nilai non-kosong per kolom.
7. **Format sumber berbeda.** Header periode bisa berupa tanggal asli atau teks seperti "*Jan-22". Sheet dicari dari judul "Tabel 6" dan "Tabel 9", bukan nama sheet.

## Validasi
- Penjumlahan provinsi sama dengan subtotal Jawa dan Luar Jawa, serta baris JUMLAH, untuk rekening, penerima, dan penyaluran di semua rilis.
- Outstanding cocok kecuali Februari 2023 (catatan 5).
- Setiap periode di `lpbbti_latest.csv` punya baris JUMLAH dengan nilai tidak kosong.

## Query analisis (`sql/q*.sql`)
- Q0 audit: total nasional vs jumlah provinsi.
- Q1 agregasi Jawa vs Luar Jawa (TWP90 tertimbang).
- Q2 kontribusi provinsi terhadap outstanding bulan terakhir.
- Q3 kenaikan TWP90 bulan ke bulan (LAG).
- Q4 perubahan TWP90 year-on-year.
- Q5 ranking risiko per bulan (DENSE_RANK).
- Q6 frekuensi masuk top 5.
- Q7 pertumbuhan outstanding vs perubahan TWP90.

Hasil tiap query disimpan di `reports/`. Semua query sudah diuji dan jalan. Hasilnya sudah dibandingkan dengan keluaran sebelum refactor: identik. Q0 menangkap selisih 38,15 miliar Rp di Februari 2023 (catatan 5).

## Belum dikerjakan
- Standarisasi nama provinsi lewat tabel mapping.
- Laporan Excel dan dashboard.
- Sumber tambahan (BI Rate, inflasi).
