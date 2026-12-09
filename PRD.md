# PRD: OJK Credit Risk Monitor

Dokumen ini menjelaskan masalah, pembaca, keputusan, dan ruang lingkup proyek. Keputusan yang sudah diambil dicatat di `docs/keputusan.md`.

## 1. Masalah

Pengawas industri pinjaman online perlu tahu **di mana kredit mulai bermasalah, seberapa besar dampaknya, dan apakah itu gejala di satu segmen atau risiko yang lebih luas**. Data OJK tersedia bulanan, tetapi berantakan dan belum menjawab pertanyaan itu secara langsung.

## 2. Keputusan yang Dibantu

| ID | Keputusan | Pertanyaan utama | Status |
|---|---|---|---|
| K1 | Provinsi mana yang perlu pengawasan lebih ketat bulan ini? | Provinsi mana yang TWP90-nya naik cepat dan outstanding-nya besar? | Siap (Q1, Q3, Q5) |
| K2 | Apakah ekspansi kredit di suatu provinsi perlu direm? | Provinsi mana yang outstanding-nya tumbuh tetapi TWP90-nya ikut naik? | Siap (Q7) |
| K3 | Apakah kenaikan suku bunga memengaruhi kualitas kredit, dan dengan jeda berapa bulan? | TWP90 provinsi bereaksi berapa bulan setelah BI Rate berubah? | Belum (Q8) |
| K4 | Apakah laporan ini bisa dipercaya dan dipakai ulang? | Apakah total cocok, ada revisi, atau bulan yang hilang? | Sebagian (tes dan Q0) |

Setiap halaman dashboard dan setiap bagian laporan Excel harus menunjukkan keputusan mana yang didukungnya.

## 3. Pembaca dan Keputusan Mereka

- **Pembaca utama: analis pengawasan OJK (simulasi).** Ingin tahu provinsi mana yang perlu ditindaklanjuti dan apakah angka nasional menyembunyikan konsentrasi risiko.
- **Pembaca sekunder: pemberi pinjaman.** Dipakai untuk K2 sebagai nilai tambah, bukan fokus utama.

Pertanyaan kritis yang harus dijawab laporan:
1. Apakah kenaikan TWP90 nasional didorong beberapa provinsi, atau merata?
2. Apakah lonjakan di satu provinsi (contoh DKI, November 2025) berasal dari segmen tertentu atau dari beberapa penyelenggara besar?
3. Apakah angka yang dipakai untuk keputusan sudah diuji terhadap sumber resmi?

## 4. Ruang Lingkup Data

| Dataset | Sumber | Cakupan | Grain | Status |
|---|---|---|---|---|
| Statistik LPBBTI (outstanding, TWP90, penyaluran, rekening) | OJK, 48 file bulanan | Desember 2021 sampai Desember 2025 | Provinsi x bulan | Terverifikasi |
| BI Rate (BI-7Day-RR) | Bank Indonesia | Januari 2022 sampai Desember 2025 | Bulan | Terverifikasi |
| Inflasi tahunan per provinsi (2022=100) | BPS | Tersedia Januari 2024 sampai November 2026. Dipakai Januari 2024 sampai Desember 2025 (overlap dengan OJK) | Provinsi x bulan | Terverifikasi |
| Inflasi nasional y-on-y | BPS (BRS Oktober 2025) | Januari 2023 sampai Oktober 2025 | Bulan | Referensi |
| IHK nasional 2023 (2018=100) | BPS (IHK 90 Kota 2023) | Januari sampai Desember 2023 | Bulan | Pembanding saja |

**Dicari jika tersedia (tidak wajib):**
- Pengumuman OJK TWP90 Oktober sampai Desember 2025, untuk rekonsiliasi nasional dan penjelasan lonjakan November.
- Data TWP90 per segmen (produktif vs konsumtif) per provinsi, untuk menjawab pertanyaan kritis nomor 2.
- Data TWP90 per kelompok umur dan gender dari portal statistik yang sama.

**Di luar ruang lingkup:** inflasi per provinsi 2022 dan 2023 (lihat D-03), IHK per kota, UMP, TPT, kemiskinan, prediksi, deployment.

## 5. Kebutuhan Fungsional

### F1. Ingestion (Python)
- Baca semua file mentah di `data/raw/`. File mentah tidak pernah diubah.
- Deteksi tabel dari judul sheet, bukan nomor baris atau nama sheet.
- Tangani format tanggal dan label bulan yang berbeda antar tahun.

### F2. Cleaning dan dedup
- Buang subtotal dan total dari data provinsi, tetapi simpan untuk validasi.
- Untuk setiap periode, lokasi, dan kolom, ambil nilai non-kosong dari rilis terbaru (D-01).
- Standarisasi nama provinsi (mapping tertulis di `domain/nama.py`).
- Setiap baris yang dibuang atau diubah tercatat di log.

### F3. Model data
- `fact_lpbbti`: periode, provinsi, pulau, rekening, outstanding, penyaluran, penerima, twp90.
- `fact_inflasi_provinsi`: periode, provinsi, inflasi_yoy_pct (2024 sampai 2025).
- `fact_bi_rate`: periode, bi_rate_pct, tanggal_rapat, sumber.
- `dim_provinsi`: nama, pulau, status pemekaran.
- `dim_date`: periode, tahun, bulan, kuartal.
- Disimpan di SQLite lokal, diekspor ke CSV di `reports/` untuk dashboard.

### F4. Query analitik (`sql/`, satu file per query)
- **Q0 audit:** total nasional = jumlah provinsi per periode. Selisih harus nol, atau tercatat sebagai pengecualian.
- **Q1 pulau:** outstanding dan TWP90 tertimbang per pulau.
- **Q2 kontribusi:** share tiap provinsi terhadap outstanding nasional bulan terakhir.
- **Q3 MoM:** perubahan TWP90 bulan ke bulan per provinsi (LAG).
- **Q4 YoY:** perubahan TWP90 tahun ke tahun per provinsi.
- **Q5 ranking:** peringkat risiko per bulan (DENSE_RANK). Untuk K1.
- **Q6 frekuensi top 5:** berapa bulan tiap provinsi masuk top 5.
- **Q7 ekspansi vs risiko:** pertumbuhan outstanding YoY dibanding perubahan TWP90 YoY. Untuk K2.
- **Q8 lag suku bunga (baru):** TWP90 per pulau setelah BI Rate berubah, lag 0 sampai 6 bulan. Untuk K3. Hasilnya deskriptif, tidak kausal (D-06).
- **Q9 suku bunga riil (baru):** BI Rate dikurangi inflasi nasional, Januari 2024 sampai Desember 2025 (overlap dengan OJK). Ditandai sebagai eksplorasi karena sampelnya pendek.
- **Q10 dekomposisi lonjakan (baru, bila data tersedia):** kontribusi kenaikan TWP90 per provinsi, dihitung dari kenaikan kredit macet absolut (outstanding x twp90). Untuk pertanyaan kritis nomor 1 dan 2.

### F5. Laporan Excel bulanan (baru, untuk K1 dan K4)
- File `reports/laporan_risiko_bulanan.xlsx`, dibuat otomatis oleh `run.sh`.
- Sheet `Ringkasan`: KPI nasional bulan terakhir vs bulan sebelumnya dan vs tahun sebelumnya.
- Sheet `Provinsi_Pantau`: daftar provinsi yang masuk kriteria pantau (TWP90 di atas ambang dan naik), dengan nilai Q1, Q3, Q5.
- Sheet `Kualitas_Data`: hasil tes, pengecualian Februari 2023, catatan Juni 2024, dan Papua pemekaran.
- Format: header tebal, angka dengan pemisah ribuan, freeze pane, tanggal rilis di kop.
- Ambang pantau ditulis di satu tempat (`config.py`) dan dicatat di `docs/keputusan.md`.

### F6. Pengujian kualitas data (`tests/`, dijalankan dengan unittest atau pytest)
- Total = jumlah provinsi, untuk rekening, penerima, dan penyaluran di setiap rilis.
- Outstanding: hanya Februari 2023 yang boleh gagal, dan selisihnya tepat 38,15 miliar Rp.
- Tidak ada duplikat kunci (periode, lokasi, pulau, jenis baris).
- Jumlah provinsi: 34 sampai Juni 2024, 38 mulai Juli 2024.
- TWP90 di antara 0 dan 1.
- Nilai Juni 2024 memakai rilis terbaru.
- Rekonsiliasi nasional inflasi BPS dengan BRS untuk 22 bulan yang overlap.
- Rekonsiliasi TWP90 nasional Desember 2025 dengan pengumuman OJK **sebelum** angka itu dipakai di laporan. Tes ini dijalankan manual dan dicatat, sampai sumber resminya ditemukan.

### F7. Otomasi (`run.sh`)
- Urutan: tes, bangun data, jalankan query, tulis CSV dan Excel.
- Berhenti jika ada tes gagal (`set -e`).
- Log ke `logs/`.
- Hasil dua kali jalan harus identik (dicek dengan checksum).

### F8. Dashboard Power BI (`powerbi/`)
Tiga halaman utama menjawab K1 sampai K3, satu halaman untuk K4:
1. **Ringkasan pengawasan (K1):** kartu KPI nasional, daftar provinsi pantau dari Q5, garis tren TWP90 nasional.
2. **Ekspansi vs risiko (K2):** scatter pertumbuhan outstanding YoY vs perubahan TWP90 YoY per provinsi (Q7).
3. **Suku bunga dan risiko (K3):** TWP90 per pulau sebelum dan sesudah perubahan BI Rate (Q8). Diberi label eksplorasi.
4. **Kualitas data (K4):** hasil tes, pengecualian, dan catatan sumber.
- Ukuran DAX: TWP90 tertimbang outstanding, perubahan YoY, peringkat, share Jawa.
- Power BI membaca CSV dari `reports/`, bukan langsung dari SQLite (D-07).

### F9. Pentaho sebagai pembanding (baru)
- Tahap parse Tabel 9 dibuat ulang sebagai transformasi Pentaho Data Integration (Spoon).
- Output-nya dibandingkan dengan `lpbbti_t9_long.csv` dari Python, baris per baris.
- Hasil perbandingan ditulis di `docs/perbandingan_pentaho.md`, termasuk perbedaan dan penyebabnya.
- Jika cocok, dicatat sebagai bukti dua implementasi. Jika beda, perbedaannya dianalisis, bukan disembunyikan.

### F10. Hadoop sebagai eksperimen terpisah (baru, opsional)
- **Tidak masuk pipeline utama.** Data sekitar 2.000 baris tidak membutuhkan Hadoop.
- Dijalankan sebagai eksperimen single-node (misalnya Docker) setelah F1 sampai F8 selesai.
- Tujuannya belajar dan menulis catatan "kapan Hadoop diperlukan, dan kapan tidak". Dicatat di `docs/eksperimen_hadoop.md`.
- Di CV atau portofolio disebut "sudah mencoba dasarnya", bukan "menguasai".

### F11. Dokumentasi keputusan (`docs/keputusan.md`)
Setiap keputusan penting dicatat dengan alasannya. Keputusan D-01 sampai D-10 tetap berlaku, ditambah:
- D-11: pembaca utama adalah pengawas, bukan pemberi pinjaman.
- D-12: Pentaho dan Hadoop tidak mengubah angka yang dipakai laporan. Pentaho hanya pembanding, Hadoop eksperimen terpisah.
- D-13: Lonjakan DKI November 2025 tidak masuk laporan sebagai temuan sampai dekomposisi (Q10) dan pengumuman OJK sudah dicek.

## 6. Kebutuhan Non-Fungsional

- Pipeline inti selesai kurang dari 2 menit untuk 48 file.
- Idempotent: output identik jika dijalankan ulang.
- Setiap angka di laporan dan dashboard bisa ditelusuri ke query dan file sumber.
- Semua asumsi dan keterbatasan tertulis di README.
- Tidak ada klaim sebab-akibat dari analisis deskriptif (D-06).

## 7. Struktur Folder

```
ojk-credit-monitor/
├── ojk_monitor/              kode utama (domain, infrastructure, application)
├── sql/                      q0 sampai q10
├── tests/                    tes domain dan kualitas data
├── docs/
│   ├── keputusan.md          D-01 sampai D-13
│   ├── perbandingan_pentaho.md
│   └── eksperimen_hadoop.md
├── data/
│   ├── raw/                  file asli, jangan diubah
│   └── processed/            dibuat pipeline
├── reports/                  CSV dan Excel, dibuat pipeline
├── powerbi/                  file .pbix
├── pentaho/                  transformasi Spoon (F9)
├── eksperimen/hadoop/        eksperimen terpisah (F10)
├── logs/
├── run.sh
├── PRD.md
└── README.md
```

## 8. Kriteria Penerimaan

- [ ] `./run.sh` berjalan dari nol: tes lolos, data dan laporan dibuat.
- [ ] Semua tes F6 lolos, kecuali pengecualian Februari 2023 yang tercatat.
- [ ] Q0 sampai Q9 berjalan, dan setiap hasilnya bisa dikaitkan dengan satu keputusan K1 sampai K4.
- [ ] Laporan Excel terbuka dengan tiga sheet dan format rapi.
- [ ] Power BI membuka empat halaman tanpa error, dan angkanya sama dengan `reports/`.
- [ ] Hasil perbandingan Pentaho dicatat, termasuk perbedaannya.
- [ ] README menjelaskan masalah, pembaca, keputusan, dan keterbatasan.
- [ ] Run ulang menghasilkan output identik.

## 9. Rencana Kerja

| Minggu | Target | Keluaran |
|---|---|---|
| 1 | Memo keputusan (K1 sampai K4) dan pembaca. Tes kualitas data (F6). Verifikasi TWP90 nasional Desember 2025 dengan sumber OJK | `docs/keputusan.md`, tes lolos |
| 2 | Q8, Q9, Q10 (bila data tersedia). Validasi query dengan perhitungan manual untuk tiga provinsi | `sql/`, `reports/` |
| 3 | Laporan Excel (F5). Dashboard Power BI empat halaman (F8) | `reports/*.xlsx`, `powerbi/*.pbix` |
| 4 | Pembanding Pentaho (F9). README final, screenshot, tulisan LinkedIn | Repo siap publik |
| Setelah minggu 4 | Eksperimen Hadoop (F10), terpisah dari pipeline | `docs/eksperimen_hadoop.md` |

Jika suatu minggu tidak selesai, kurangi cakupan fitur, bukan kualitas data. Urutan: F6 dulu, lalu F4, lalu F5 dan F8.

## 10. Risiko

| Risiko | Mitigasi |
|---|---|
| Dekomposisi DKI (Q10) butuh data yang belum ada | Laporan tetap bisa dibuat. Lonjakan DKI ditulis sebagai pertanyaan terbuka (D-13) |
| Lag suku bunga terlihat meyakinkan padahal lemah | Deskriptif, rentang dicantumkan, tanpa klaim kausal (D-06) |
| Sampel inflasi pendek (22 bulan) | Q9 diberi label eksplorasi |
| Pemekaran Papua membuat seri tidak konsisten | Jumlah provinsi diuji per periode |
| Pentaho dan Python menghasilkan angka berbeda | Perbedaan dianalisis dan dicatat, bukan diubah diam-diam |
| Fitur tambahan membuat tidak selesai | Urutan kerja tetap, Hadoop di luar pipeline |

## 11. Di Luar Scope

Prediksi atau machine learning, deployment cloud, otomasi email, UMP, TPT, kemiskinan, inflasi provinsi 2022 sampai 2023, IHK per kota, dan Hadoop di dalam pipeline utama.

## 12. Aturan Angka

Setiap angka di README, Excel, dashboard, dan saat presentasi harus berasal dari `reports/` atau `data/processed/`, dan bisa ditelusuri ke file sumber. Angka dari AI atau sumber lain harus dicek ulang dulu sebelum dipakai.
