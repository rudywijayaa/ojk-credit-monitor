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

## D-11: Pembaca utama adalah pengawas OJK
Analisis diarahkan untuk analis pengawasan, bukan pemberi pinjaman. Pemberi pinjaman menjadi pembaca sekunder, dan K2 (ekspansi berisiko) menjadi nilai tambahnya.

## D-12: Pentaho sebagai pembanding, Hadoop di luar pipeline
Pentaho dipakai untuk membuat ulang tahap parse Tabel 9 dan dibandingkan dengan hasil Python. Hadoop tidak masuk pipeline, karena data sekitar 2.000 baris terlalu kecil untuk membutuhkannya. Hadoop hanya eksperimen terpisah setelah inti selesai.

## D-13: Lonjakan DKI belum masuk laporan sebagai temuan
Temuan DKI ditahan sampai dua hal selesai dicek: dekomposisi per segmen atau penyelenggara (Q10), dan pengumuman resmi OJK untuk bulan yang sama. Lihat juga D-08 dan D-16.

## D-14: Peringatan DrawingML dari openpyxl diabaikan
Saat membaca file OJK muncul peringatan "DrawingML support is incomplete". Artinya gambar atau bentuk di file Excel tidak ikut terbaca. Data angka tetap terbaca lengkap dan tidak mengubah hasil. Peringatan ini dicatat, bukan disembunyikan.

## D-15: Data LPBBTI 2026 belum masuk pipeline
Sejak Januari 2026, OJK menerbitkan data dalam format baru: satu tabel dipecah per jenis (kontrak usaha dan rekening, penerima pinjaman, TWP90), dipisah konvensional dan syariah. Periode yang tersedia Januari sampai Oktober 2026.

Keputusan terkait:
- Data 2026 belum digabung ke `lpbbti_latest.csv` sampai rekonsiliasi Desember 2025 selesai.
- Outstanding per provinsi untuk 2026 belum tersedia. Akibatnya TWP90 tertimbang outstanding (D-02) dan kontribusi per provinsi (Q2) tidak bisa dihitung untuk 2026. Ini harus tertulis di laporan.
- TWP90 2026 hanya dalam persen. Saat parsing, nilai dibagi 100 agar konsisten dengan data 2022–2025 yang disimpan sebagai desimal.
- Syariah dan konvensional dianalisis terpisah sampai ada keputusan segmen.

## D-16: Angka TWP90 2026 belum sebanding dengan 2025
TWP 90 - DATI1 di Portal Data 2026 adalah pangsa macet provinsi terhadap outstanding nasional, bukan rasio provinsi. Hal ini sudah diuji: selisihnya kurang dari 0,01 poin untuk semua provinsi dan bulan, kecuali konvensional April 2026.

Rasio provinsi (macet provinsi dibagi outstanding provinsi) hanya bisa dihitung dari data kualitas per DATI1. Seri 2025 dari Tabel 9 format lama memakai rasio provinsi, jadi kedua seri tidak sebanding secara langsung.

Konsekuensinya, angka DKI 2025 (11,58%) dan angka DKI 2026 (sekitar 3,3% gabungan untuk Januari, dari kategori macet) tidak dibandingkan sebagai tren. Penurunannya belum dijelaskan dan perlu dicek ke pengumuman resmi OJK.

April 2026 konvensional tidak konsisten: jumlah pangsa provinsi 6,61% tidak sama dengan macet nasional 3,34%. Nilai itu tidak dipakai.

## D-17: Cakupan analisis utama sampai Desember 2025
Analisis utama, dashboard, dan laporan memakai Desember 2021 sampai Desember 2025. Data Januari sampai Oktober 2026 tetap disimpan di `data/raw` sebagai lampiran terpisah dan tidak masuk `lpbbti_latest.csv`.

Alasannya ada tiga: tidak ada bulan overlap yang bisa dibandingkan dengan definisi yang sama, definisi TWP90 2026 berbeda dari 2025, dan ada satu bulan yang tidak konsisten.

Cakupan 48 bulan sudah cukup untuk keempat keputusan K1 sampai K4. Analisis lag BI Rate (Q8) juga memakai 2022 sampai 2025.

Data 2026 bisa dimasukkan kembali sebagai versi berikutnya setelah ada bulan overlap atau konfirmasi dari OJK. Sampai saat itu, jika perlu ditampilkan, diberi label "pemantauan sementara, belum sebanding".