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
