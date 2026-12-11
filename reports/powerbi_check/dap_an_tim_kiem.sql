-- Đáp án kiểm ô tìm kiếm trang 1 (task 29/11 (4)): ten_hien_thi chứa "túi đựng nước tiểu" (không phân biệt hoa thường), mọi sản phẩm khớp, theo đơn vị gốc, mốc 28/11/2026. CHỈ ĐỌC trên gold.
-- Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/pgq.py < reports/powerbi_check/dap_an_tim_kiem.sql
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT f.base_unit, f.product_key, f.buyer_key, p.loai_hang_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision gia
 FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key CROSS JOIN moc
 WHERE p.ten_hien_thi ILIKE '%túi đựng nước tiểu%' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND f.base_unit IS NOT NULL),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') n24 FROM d GROUP BY 1),
w AS (SELECT *, CASE WHEN n12>=3 THEN 12 WHEN n24>=3 THEN 24 ELSE 36 END cs FROM c)
SELECT w.base_unit, w.cs, w.n12, w.n24, COUNT(*) so_lan_trung, COUNT(DISTINCT d.product_key) so_san_pham, COUNT(DISTINCT d.loai_hang_key) so_loai_hang_key_khac_nhau, COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key<>-1) so_don_vi_mua,
 round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2) p25, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2) trung_vi, round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) p75
FROM w JOIN d ON d.base_unit=w.base_unit AND (w.cs=36 OR (w.cs=24 AND d.ngay>=d.ngay_moc-INTERVAL '24 months') OR (w.cs=12 AND d.ngay>=d.ngay_moc-INTERVAL '12 months'))
GROUP BY 1,2,3,4 ORDER BY so_lan_trung DESC

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 5: ô tìm theo tên sản phẩm chứa 'túi đựng nước tiểu', mỗi đơn vị gốc một dòng

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.product_key, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) 
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE p.ten_tim_kiem_gold ILIKE '%túi đựng nước tiểu%' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1),
w AS (SELECT base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) FILTER (WHERE d.product_key <> -1) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm, COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key <> -1) AS n_nt,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75
FROM w JOIN d ON d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2 ORDER BY 1;

-- @khoi 5b: ô Tên hai thẻ 'hiệu chuẩn' và 'cea' (Contains all): ILIKE từng thẻ, nối bằng AND, mỗi đơn vị gốc một dòng

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.product_key, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) 
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE p.ten_tim_kiem_gold ILIKE '%hiệu chuẩn%' AND p.ten_tim_kiem_gold ILIKE '%cea%' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1),
w AS (SELECT base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) FILTER (WHERE d.product_key <> -1) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm, COUNT(DISTINCT d.contractor_key) FILTER (WHERE d.contractor_key <> -1) AS n_nt,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75
FROM w JOIN d ON d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2 ORDER BY 1;
