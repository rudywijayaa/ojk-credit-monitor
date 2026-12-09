-- ============================================================
-- OJK Credit Monitor: query analisis
-- Sumber: tabel fact (dari lpbbti_latest.csv)
-- Kompatibel SQLite dan DuckDB (window function standar)
-- Satuan: outstanding dan penyaluran dalam miliar Rp, twp90 rasio desimal
-- ============================================================

-- Q0. Audit: total nasional vs jumlah provinsi per periode (selisih harus 0)
WITH prov AS (
    SELECT periode,
           SUM(outstanding) AS out_prov,
           SUM(rekening)    AS rek_prov
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi'
    GROUP BY periode
),
nas AS (
    SELECT periode, outstanding AS out_nas, rekening AS rek_nas
    FROM fact_lpbbti
    WHERE jenis_baris = 'total'
)
SELECT n.periode,
       ROUND(n.out_nas - p.out_prov, 2) AS selisih_outstanding,
       n.rek_nas - p.rek_prov           AS selisih_rekening
FROM nas n
JOIN prov p USING (periode)
ORDER BY n.periode;

-- Q1. Agregasi per pulau (Jawa vs Luar Jawa): outstanding dan TWP90 rata-rata tertimbang
--     TWP90 tertimbang = SUM(outstanding * twp90) / SUM(outstanding)
SELECT periode,
       pulau_grup,
       ROUND(SUM(outstanding), 2)                              AS outstanding_miliar,
       ROUND(SUM(outstanding * twp90) / SUM(outstanding), 4)   AS twp90_tertimbang,
       ROUND(100.0 * SUM(outstanding) /
             SUM(SUM(outstanding)) OVER (PARTITION BY periode), 2) AS share_outstanding_pct
FROM fact_lpbbti
WHERE jenis_baris = 'provinsi'
GROUP BY periode, pulau_grup
ORDER BY periode, pulau_grup;

-- Q2. Kontribusi tiap provinsi terhadap outstanding nasional (bulan terakhir)
WITH bulan_terakhir AS (
    SELECT MAX(periode) AS periode FROM fact_lpbbti
),
tot AS (
    SELECT f.periode, SUM(f.outstanding) AS total_nasional
    FROM fact_lpbbti f
    JOIN bulan_terakhir b USING (periode)
    WHERE f.jenis_baris = 'provinsi'
    GROUP BY f.periode
)
SELECT f.periode,
       f.lokasi AS provinsi,
       ROUND(f.outstanding, 2)                                  AS outstanding_miliar,
       ROUND(100.0 * f.outstanding / t.total_nasional, 2)      AS kontribusi_pct,
       ROUND(f.twp90 * 100, 2)                                  AS twp90_pct
FROM fact_lpbbti f
JOIN tot t USING (periode)
WHERE f.jenis_baris = 'provinsi'
ORDER BY f.outstanding DESC
LIMIT 10;

-- Q3. Kenaikan TWP90 bulan ke bulan per provinsi (LAG)
WITH per_prov AS (
    SELECT periode, lokasi, twp90
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi' AND twp90 IS NOT NULL
)
SELECT periode,
       lokasi AS provinsi,
       ROUND(twp90 * 100, 2)                                   AS twp90_pct,
       ROUND((twp90 - LAG(twp90) OVER (PARTITION BY lokasi ORDER BY periode)) * 100, 2)
                                                               AS delta_mom_poin
FROM per_prov
ORDER BY periode DESC, delta_mom_poin DESC
LIMIT 20;

-- Q4. Perubahan year-on-year TWP90 per provinsi
--     Dibandingkan lewat tanggal (bukan LAG 12 baris) supaya aman jika ada bulan yang hilang.
WITH per_prov AS (
    SELECT periode, lokasi, twp90
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi'
)
SELECT now.lokasi AS provinsi,
       ROUND(now.twp90 * 100, 2)                         AS twp90_pct,
       ROUND(prev.twp90 * 100, 2)                        AS twp90_setahun_lalu_pct,
       ROUND((now.twp90 - prev.twp90) * 100, 2)          AS delta_yoy_poin
FROM per_prov now
JOIN per_prov prev
  ON prev.lokasi = now.lokasi
 AND prev.periode = DATE(now.periode, '-12 months')
WHERE now.periode = (SELECT MAX(periode) FROM fact_lpbbti)
  AND now.twp90 IS NOT NULL AND prev.twp90 IS NOT NULL
ORDER BY delta_yoy_poin DESC;

-- Q5. Ranking risiko per bulan (DENSE_RANK berdasarkan TWP90)
WITH per_prov AS (
    SELECT periode, lokasi, twp90
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi' AND twp90 IS NOT NULL
),
ranked AS (
    SELECT periode, lokasi, twp90,
           DENSE_RANK() OVER (PARTITION BY periode ORDER BY twp90 DESC) AS peringkat
    FROM per_prov
)
SELECT periode, peringkat, lokasi AS provinsi, ROUND(twp90 * 100, 2) AS twp90_pct
FROM ranked
WHERE periode = (SELECT MAX(periode) FROM fact_lpbbti)
ORDER BY peringkat;

-- Q6. Frekuensi masuk top 5 risiko sepanjang periode
WITH per_prov AS (
    SELECT periode, lokasi, twp90
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi' AND twp90 IS NOT NULL
),
ranked AS (
    SELECT periode, lokasi,
           DENSE_RANK() OVER (PARTITION BY periode ORDER BY twp90 DESC) AS peringkat
    FROM per_prov
)
SELECT lokasi AS provinsi,
       COUNT(*) AS bulan_di_top5
FROM ranked
WHERE peringkat <= 5
GROUP BY lokasi
ORDER BY bulan_di_top5 DESC, provinsi;

-- Q7. Pertumbuhan outstanding vs perubahan TWP90, year-on-year (sinyal risiko ekspansi).
--     Catatan: provinsi pemekaran Papua baru punya data sejak Juli 2024, jadi
--     pertumbuhan YoY-nya tinggi karena basis kecil. Jangan dibaca sebagai ekspansi biasa.
WITH per_prov AS (
    SELECT periode, lokasi, outstanding, twp90
    FROM fact_lpbbti
    WHERE jenis_baris = 'provinsi'
)
SELECT now.lokasi AS provinsi,
       ROUND(100.0 * (now.outstanding / prev.outstanding - 1), 2) AS pertumbuhan_outstanding_yoy_pct,
       ROUND((now.twp90 - prev.twp90) * 100, 2)                   AS delta_twp90_yoy_poin
FROM per_prov now
JOIN per_prov prev
  ON prev.lokasi = now.lokasi
 AND prev.periode = DATE(now.periode, '-12 months')
WHERE now.periode = (SELECT MAX(periode) FROM fact_lpbbti)
ORDER BY pertumbuhan_outstanding_yoy_pct DESC;
