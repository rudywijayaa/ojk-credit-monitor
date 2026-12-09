# Catatan Keputusan

Setiap keputusan penting dicatat di sini, beserta alasannya. Nomor D-xx mengacu ke PRD.md.

## D-01: Rilis terbaru yang punya nilai dipakai
Data Juni 2024 dan Januari–Februari 2022 direvisi antar rilis. Nilai dipilih per kolom dari rilis paling baru yang tidak kosong.

Perilaku yang perlu diingat: `rilis_terakhir` hanya menghitung rilis yang memberi nilai apa pun. Rilis yang seluruh baris periodenya kosong tidak dihitung. Contoh: Maret 2023 di rilis April 2024 hanya punya Tabel 6, jadi `rilis_terakhir` untuk Maret 2023 tetap rilis yang punya Tabel 9.

## D-02: TWP90 ditimbang outstanding
TWP90 rata-rata biasa tidak mencerminkan besar kredit macet. Provinsi kecil dengan TWP90 tinggi tidak boleh mendominasi angka pulau atau nasional.

## D-03: Inflasi provinsi hanya 2024–2025
Tidak ada tabel 38 provinsi dengan basis 2022=100 untuk 2022–2023. Proksi dari kota 2018=100 tidak dipakai untuk analisis utama. Nilai IHK nasional 2023 hanya dipakai sebagai pembanding.

## D-04: BI Rate bulanan = suku bunga yang berlaku di akhir bulan
Rapat hanya sekali per bulan, jadi bulan tanpa rapat memakai suku bunga rapat sebelumnya.

## D-05: Februari 2023 dicatat sebagai pengecualian
Outstanding Jawa dan nasional di sumber lebih besar 38,15 miliar Rp dari jumlah provinsinya. Selisih ini sama di semua rilis. Tidak diubah, diuji sebagai pengecualian eksplisit di `tests/test_kualitas_data.py`.

## D-06: Analisis lead-lag bersifat deskriptif
48 titik dan satu siklus suku bunga tidak cukup untuk klaim sebab-akibat.

## D-07: Power BI membaca CSV, bukan SQLite
Power BI Desktop berjalan di Windows. CSV di `reports/` bisa dibuka dari mana pun.

## D-08: Lonjakan DKI November 2025 belum dijadikan temuan
TWP90 DKI naik dari 3,61% ke 11,56% pada November 2025. Kemungkinan dipengaruhi beberapa penyelenggara besar. Cek dulu ke pengumuman OJK.

## D-09: Arsitektur ringan, bukan berlapis penuh
Paket `ojk_monitor` dibagi menjadi `domain` (aturan murni, tanpa pandas), `infrastructure` (baca dan tulis file), dan `application` (urutan tahap). Tidak ada banyak lapisan atau kelas abstrak, karena hanya ada satu implementasi penyimpanan (SQLite) dan satu sumber (xlsx/csv).

## D-10: Query per file di `sql/`
Setiap query disimpan di `sql/qN_nama.sql`. Pipeline menjalankan semua file `q*.sql` secara urut. Nama file menjadi nama laporan CSV.
