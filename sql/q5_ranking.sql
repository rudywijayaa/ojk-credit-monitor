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
