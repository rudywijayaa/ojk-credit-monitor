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
