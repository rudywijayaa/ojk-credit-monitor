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
