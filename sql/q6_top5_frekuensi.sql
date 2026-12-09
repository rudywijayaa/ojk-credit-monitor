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
