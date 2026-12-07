-- Đáp án kiểm trang "Tra theo sản phẩm" (task 1/12, phần C), mốc dữ liệu = ngày lớn nhất trong gold. CHỈ ĐỌC trên gold.
-- A: một sản phẩm KHÔNG có loại hàng (product_key 151708, Chất hiệu chuẩn xét nghiệm CA 72-4, hãng Roche Diagnostics).
-- B: ô tìm theo model "09175130190" (mọi sản phẩm khớp).
-- C: ô tìm theo hãng chứa "roche" (mọi sản phẩm của các hãng khớp), mỗi đơn vị gốc một dòng.
-- Luật như block 5: dòng sạch = price_flag none + giá đơn vị gốc > 0 + có đơn vị gốc; cửa sổ 12 tháng, dưới 3 dòng thì 24, rồi 36; không trộn đơn vị gốc.
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT c.nhan, f.base_unit, f.product_key, f.buyer_key, f.contractor_key, p.loai_hang_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision gia
 FROM gold.fact_trung_thau f
 JOIN gold.dim_san_pham p USING (product_key)
 JOIN gold.dim_hang h ON h.manufacturer_id=f.manufacturer_id
 JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key
 CROSS JOIN moc
 CROSS JOIN (VALUES ('A'),('B'),('C')) c(nhan)
 WHERE f.price_flag='none' AND f.gia_don_vi_goc>0 AND f.base_unit IS NOT NULL
   AND ((c.nhan='A' AND p.product_key=151708)
     OR (c.nhan='B' AND p.model_goc ILIKE '%09175130190%')
     OR (c.nhan='C' AND h.ten_hien_thi ILIKE '%roche%'))),
c AS (SELECT nhan, base_unit,
       COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') n12,
       COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') n24
      FROM d GROUP BY 1,2),
w AS (SELECT *, CASE WHEN n12>=3 THEN 12 WHEN n24>=3 THEN 24 ELSE 36 END cs FROM c)
SELECT w.nhan, w.base_unit, w.cs, COUNT(*) so_lan_trung, COUNT(DISTINCT d.product_key) so_san_pham,
 COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key<>-1) so_don_vi_mua,
 COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key<>-1) so_nha_thau,
 COUNT(DISTINCT d.loai_hang_key) FILTER (WHERE d.loai_hang_key<>-1) so_loai_hang_that,
 round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2) p25,
 round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2) trung_vi,
 round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) p75
FROM w JOIN d ON d.nhan=w.nhan AND d.base_unit=w.base_unit
 AND (w.cs=36 OR (w.cs=24 AND d.ngay>=d.ngay_moc-INTERVAL '24 months') OR (w.cs=12 AND d.ngay>=d.ngay_moc-INTERVAL '12 months'))
GROUP BY 1,2,3
HAVING w.nhan IN ('A','B') OR COUNT(*) >= 200
ORDER BY 1, 4 DESC;

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 11a: ô tìm theo model chứa 09175130190, chỉ đơn vị hộp (một sản phẩm không có loại hàng)

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.product_key, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) 
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE p.model_goc ILIKE '%09175130190%' AND f.base_unit = 'hộp' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1),
w AS (SELECT base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) FILTER (WHERE d.product_key <> -1) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm, COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key <> -1) AS n_nt,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75
FROM w JOIN d ON d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2 ORDER BY 1;

-- @khoi 11b: ô tìm theo model chứa 09175130190, mỗi đơn vị gốc một dòng

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.product_key, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) 
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE p.model_goc ILIKE '%09175130190%' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1),
w AS (SELECT base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) FILTER (WHERE d.product_key <> -1) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm, COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key <> -1) AS n_nt,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75
FROM w JOIN d ON d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2 ORDER BY 1;

-- @khoi 11c: ô tìm theo hãng chứa 'roche', mỗi đơn vị gốc một dòng. ILIKE là đáp án đúng theo nghĩa 'chứa chuỗi'; DAX SEARCH culture vi-VN không bắt chuỗi bắt đầu giữa chữ ghép (ví dụ 'Petrochemical') nên khối này đang LỆCH, xem docs/powerbi_guide.md

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.product_key, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE h.ten_hien_thi ILIKE '%roche%' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1),
w AS (SELECT base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) FILTER (WHERE d.product_key <> -1) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm, COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key <> -1) AS n_nt,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75
FROM w JOIN d ON d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2 ORDER BY 1;
