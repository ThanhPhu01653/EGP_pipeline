-- Đáp án kiểm trang 2 (task 29/11 (4), A5): SH.CHOL.THUOC_THU / ml / cửa sổ 12 tháng (mốc 28/11/2026), top 5 nhà thầu theo số lần trúng. CHỈ ĐỌC trên gold.
-- Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/pgq.py < reports/powerbi_check/dap_an_trang2_top.sql
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT f.fact_id, t.ngay, b.ten_don_vi, n.ma_nha_thau, n.ten_nha_thau, f.ma_tbmt, f.so_luong_goc, f.gia_don_vi_goc
 FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
 JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key JOIN gold.dim_don_vi_mua b ON b.buyer_key=f.buyer_key JOIN gold.dim_nha_thau n ON n.contractor_key=f.contractor_key
 CROSS JOIN moc
 WHERE l.ma_loai_hang='SH.CHOL.THUOC_THU' AND f.base_unit='ml' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.ngay_moc - INTERVAL '12 months')
SELECT ma_nha_thau, ten_nha_thau, COUNT(*) so_lan_trung FROM d GROUP BY 1,2 ORDER BY 3 DESC, 1 LIMIT 5

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 3: Cholesterol / ml: năm nhà thầu có nhiều lần trúng nhất (cùng số lần thì mã nhà thầu nhỏ trước)

WITH /*MOC*/ d AS (
  SELECT f.fact_id, t.ngay, moc.ngay_moc, f.buyer_key, f.contractor_key, f.ma_tbmt, f.so_luong_goc::double precision AS sl, f.gia_don_vi_goc::double precision AS gia, b.ten_don_vi, n.ma_nha_thau
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_don_vi_mua b ON b.buyer_key = f.buyer_key JOIN gold.dim_nha_thau n ON n.contractor_key = f.contractor_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'SH.CHOL.THUOC_THU' AND f.base_unit = 'ml' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
x AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval)
SELECT ma_nha_thau AS k_ma_nt, COUNT(*) AS n_lan FROM x GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5;
