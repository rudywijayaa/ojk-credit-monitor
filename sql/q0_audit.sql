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
