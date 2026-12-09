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
