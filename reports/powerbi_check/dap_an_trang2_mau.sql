-- Đáp án kiểm trang 2 (task 29/11 (4), A5): SH.CHOL.THUOC_THU / ml / cửa sổ 12 tháng (mốc 28/11/2026), tổng và 3 dòng mẫu (dòng mới nhất, fact_id lớn nhất khi cùng ngày). CHỈ ĐỌC trên gold.
-- Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/pgq.py < reports/powerbi_check/dap_an_trang2_mau.sql
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT f.fact_id, t.ngay, b.ten_don_vi, n.ma_nha_thau, n.ten_nha_thau, f.ma_tbmt, f.so_luong_goc, f.gia_don_vi_goc
 FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
 JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key JOIN gold.dim_don_vi_mua b ON b.buyer_key=f.buyer_key JOIN gold.dim_nha_thau n ON n.contractor_key=f.contractor_key
 CROSS JOIN moc
 WHERE l.ma_loai_hang='SH.CHOL.THUOC_THU' AND f.base_unit='ml' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.ngay_moc - INTERVAL '12 months')
SELECT * FROM (
 SELECT 'tong' loai, COUNT(*)::text a, COUNT(DISTINCT ma_nha_thau)::text b, COUNT(DISTINCT ten_don_vi)::text c, NULL d, NULL e, NULL f FROM d
 UNION ALL SELECT 'mau', ngay::text, ten_don_vi, ten_nha_thau, ma_tbmt, so_luong_goc::text, gia_don_vi_goc::text FROM (SELECT * FROM d ORDER BY ngay DESC, fact_id DESC LIMIT 3) x
) y ORDER BY loai DESC

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 2: trang Tra theo sản phẩm, Cholesterol / ml: các thẻ số

WITH /*MOC*/ d AS (
  SELECT f.fact_id, t.ngay, moc.ngay_moc, f.buyer_key, f.contractor_key, f.ma_tbmt, f.so_luong_goc::double precision AS sl, f.gia_don_vi_goc::double precision AS gia, b.ten_don_vi, n.ma_nha_thau
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_don_vi_mua b ON b.buyer_key = f.buyer_key JOIN gold.dim_nha_thau n ON n.contractor_key = f.contractor_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'SH.CHOL.THUOC_THU' AND f.base_unit = 'ml' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
x AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval)
SELECT (SELECT cs FROM w) AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT buyer_key) FILTER (WHERE buyer_key <> -1) AS n_dvm,
       COUNT(DISTINCT contractor_key) FILTER (WHERE contractor_key <> -1) AS n_nt,
       (SELECT COUNT(*) FROM gold.fact_trung_thau f2 JOIN gold.dim_san_pham p2 USING (product_key) JOIN gold.dim_loai_hang l2 ON l2.loai_hang_key = p2.loai_hang_key
         WHERE l2.ma_loai_hang = 'SH.CHOL.THUOC_THU' AND f2.base_unit = 'ml') AS n_da_dang
FROM x;

-- @khoi 4: Cholesterol / ml: ba dòng mới nhất của bảng Từng lần trúng (cùng ngày thì fact_id lớn hơn trước)

WITH /*MOC*/ d AS (
  SELECT f.fact_id, t.ngay, moc.ngay_moc, f.buyer_key, f.contractor_key, f.ma_tbmt, f.so_luong_goc::double precision AS sl, f.gia_don_vi_goc::double precision AS gia, b.ten_don_vi, n.ma_nha_thau
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_don_vi_mua b ON b.buyer_key = f.buyer_key JOIN gold.dim_nha_thau n ON n.contractor_key = f.contractor_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'SH.CHOL.THUOC_THU' AND f.base_unit = 'ml' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
x AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval)
SELECT fact_id AS k_fact_id, to_char(ngay, 'YYYY-MM-DD') AS ngay, ten_don_vi AS don_vi_mua, ma_tbmt, sl AS so_luong_goc, gia AS gia_don_vi_goc
FROM x ORDER BY ngay DESC, fact_id DESC LIMIT 3;
