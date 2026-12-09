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
