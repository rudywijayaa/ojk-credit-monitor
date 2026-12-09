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
