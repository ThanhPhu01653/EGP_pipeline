-- Đáp án đối chiếu Power BI (task 29/11, A3). CHỈ ĐỌC trên schema gold. Tính ĐỘC LẬP với v_tra_cuu_loai_hang: từ fact + dim, cùng luật cửa sổ.
-- Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/pgq.py < reports/powerbi_check/dap_an.sql
-- (reports/powerbi_check/pgq.py: đọc SQL từ stdin, chạy qua DuckDB postgres_query, ATTACH READ_ONLY.)
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT l.ma_loai_hang, f.base_unit, f.product_key, f.buyer_key, f.province_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision gia
 FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
 JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key CROSS JOIN moc
 WHERE l.ma_loai_hang IN ('SH.CHOL.THUOC_THU','SH.GLU.THUOC_THU','GT.KHAM','GIUONG-BN','DIEN-CHAM') AND f.price_flag='none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc>0),
c AS (SELECT ma_loai_hang, base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') n24 FROM d GROUP BY 1,2),
w AS (SELECT *, CASE WHEN n12>=3 THEN 12 WHEN n24>=3 THEN 24 ELSE 36 END cs FROM c)
SELECT w.ma_loai_hang, w.base_unit, w.cs, w.n12, w.n24, COUNT(*) n_dong, COUNT(DISTINCT d.product_key) n_sp, COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key<>-1) n_dvm,
 round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2) p25, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2) trung_vi, round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) p75,
 MAX(d.ngay) ngay_gan_nhat, MAX(d.ngay_moc) ngay_moc
FROM w JOIN d ON d.ma_loai_hang=w.ma_loai_hang AND d.base_unit=w.base_unit AND (w.cs=36 OR (w.cs=24 AND d.ngay>=d.ngay_moc-INTERVAL '24 months') OR (w.cs=12 AND d.ngay>=d.ngay_moc-INTERVAL '12 months'))
GROUP BY 1,2,3,4,5 ORDER BY 1, n_dong DESC

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 0: tổng quan mô hình: số dòng, dòng giá bình thường, dòng sạch, ngày mốc, ngày cuối trong giao dịch

WITH /*MOC*/ z AS (SELECT 1)
SELECT COUNT(*) AS tong_dong,
       COUNT(*) FILTER (WHERE f.price_flag = 'none') AS dong_flag_none,
       COUNT(*) FILTER (WHERE f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0) AS dong_sach,
       (SELECT to_char(ngay_moc, 'YYYY-MM-DD') FROM moc) AS ngay_moc,
       (SELECT to_char(MAX(t.ngay), 'YYYY-MM-DD') FROM gold.fact_trung_thau x JOIN gold.dim_thoi_gian t ON t.date_key = x.date_key) AS ngay_cuoi_giao_dich
FROM gold.fact_trung_thau f;

-- @khoi 1: năm loại hàng của bộ đề: mỗi cặp (loại hàng, đơn vị gốc) một dòng; cửa sổ 12, 24 hoặc 36 tháng

WITH /*MOC*/ d AS (
  SELECT l.ma_loai_hang, f.base_unit, f.product_key, f.buyer_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE l.ma_loai_hang IN ('SH.CHOL.THUOC_THU','SH.GLU.THUOC_THU','GT.KHAM','GIUONG-BN','DIEN-CHAM') AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
c AS (SELECT ma_loai_hang, base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') AS n24 FROM d GROUP BY 1, 2),
w AS (SELECT *, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cs FROM c)
SELECT w.ma_loai_hang AS k_ma, w.base_unit AS k_dv, w.cs AS cua_so, COUNT(*) AS n_dong, COUNT(DISTINCT d.product_key) AS n_sp,
       COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key <> -1) AS n_dvm,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY d.gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY d.gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY d.gia) AS p75, to_char(MAX(d.ngay), 'YYYY-MM-DD') AS ngay_gan_nhat
FROM w JOIN d ON d.ma_loai_hang = w.ma_loai_hang AND d.base_unit = w.base_unit AND d.ngay >= d.ngay_moc - (w.cs || ' months')::interval
GROUP BY 1, 2, 3 ORDER BY 1, 2;

-- @khoi 1c: cờ đơn vị đóng gói và khoảng giá chưa đồng nhất của các cặp trên, đọc từ gold.v_tra_cuu_loai_hang

SELECT ma_loai_hang AS k_ma, don_vi_goc AS k_dv, CASE WHEN don_vi_dong_goi THEN 1 ELSE 0 END AS dong_goi,
       CASE WHEN khoang_gia_chua_dong_nhat THEN 1 ELSE 0 END AS khoang_gia
FROM gold.v_tra_cuu_loai_hang WHERE ma_loai_hang IN ('SH.CHOL.THUOC_THU','SH.GLU.THUOC_THU','GT.KHAM','GIUONG-BN','DIEN-CHAM') ORDER BY 1, 2;
