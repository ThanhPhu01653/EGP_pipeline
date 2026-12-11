-- Kiểm Q5 cho loại hàng DE-LUOI (Đè lưỡi gỗ) / cái, task 1/12 giai đoạn 2. CHỈ ĐỌC trên gold. Mốc dữ liệu = ngày đăng lớn nhất trong fact.
-- Mục đích: kiểm xem số lạ trên biểu đồ Power BI (B. Braun, nhóm G7 trung vị khoảng 8,7 triệu đ trong khi cả loại hàng 280 đ) là lỗi measure hay lỗi dữ liệu.
-- Chạy: psql -h localhost -U egp -d egp_gold -A -F ' | ' -f reports/powerbi_check/kiem_q5_de_luoi.sql (kết nối đọc từ .env)
-- Quy tắc: dòng sạch (price_flag none, base_unit không rỗng, gia_don_vi_goc > 0), cửa sổ 12 tháng từ mốc (cặp này có 284 dòng sạch nên cửa sổ là 12).
BEGIN TRANSACTION READ ONLY;
\echo === 1. Trung vị theo hãng, theo nhóm nước và toàn loại hàng (độc lập với DAX; cột k = HANG, NUOC, TONG)
WITH moc AS (SELECT MAX(t.ngay) m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (SELECT h.ten_hien_thi hang, x.nhom_nuoc_sx nuoc, t.ngay, f.gia_don_vi_goc::double precision gia, p.product_key
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING(product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key JOIN gold.dim_hang h ON h.manufacturer_id=f.manufacturer_id JOIN gold.dim_xuat_xu x ON x.origin_key=f.origin_key, moc
  WHERE l.ma_loai_hang='DE-LUOI' AND f.base_unit='cái' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.m - interval '12 months')
SELECT 'HANG' k, hang g, COUNT(*) n, COUNT(DISTINCT product_key) sp, round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2) p25, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2) tv, round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) p75 FROM d GROUP BY hang
UNION ALL SELECT 'NUOC', nuoc, COUNT(*), COUNT(DISTINCT product_key), round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2), round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2), round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) FROM d GROUP BY nuoc
UNION ALL SELECT 'TONG', 'tat ca', COUNT(*), COUNT(DISTINCT product_key), round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2), round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2), round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2) FROM d
ORDER BY 1, 3 DESC;

\echo === A. San pham DE-LUOI/cai cua B. Braun va nhom nuoc 'Khac' (dong sach, 12 thang tu moc 28/11/2026)
WITH moc AS (SELECT MAX(t.ngay) m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (SELECT f.*, h.ten_hien_thi hang, x.nhom_nuoc_sx nuoc, x.ten_nuoc, p.ten_hien_thi ten_sp, p.model_goc, t.ngay
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING(product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key JOIN gold.dim_hang h ON h.manufacturer_id=f.manufacturer_id JOIN gold.dim_xuat_xu x ON x.origin_key=f.origin_key, moc
  WHERE l.ma_loai_hang='DE-LUOI' AND f.base_unit='cái' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.m - interval '12 months')
SELECT CASE WHEN hang='B. Braun' THEN 'B. Braun' ELSE 'nhom Khac' END nhom, hang, ten_nuoc, product_key, left(ten_sp,60) ten_hien_thi, left(model_goc,25) model, COUNT(*) so_dong,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia_don_vi_goc::float8))::numeric,0) trung_vi_gia
FROM d WHERE hang='B. Braun' OR nuoc='Khác' GROUP BY 1,2,3,4,5,6 ORDER BY 1,2,4;
\echo
\echo === B. Moi san pham DE-LUOI/cai co dong sach 12 thang: ten, trung vi, co chu 'go' / 'inox' / 'kim loai' khong
WITH moc AS (SELECT MAX(t.ngay) m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key)
SELECT CASE WHEN p.ten_hien_thi ILIKE '%gỗ%' THEN 'ten co "go"' WHEN p.ten_hien_thi ~* '(inox|thép|kim loại|nhựa)' THEN 'ten co inox/thep/kim loai/nhua' ELSE 'ten KHONG neu vat lieu' END loai_ten,
       COUNT(DISTINCT p.product_key) so_sp, COUNT(*) so_dong, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY f.gia_don_vi_goc::float8))::numeric,0) trung_vi, round(MIN(f.gia_don_vi_goc)::numeric,0) gia_min, round(MAX(f.gia_don_vi_goc)::numeric,0) gia_max
FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING(product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key, moc
WHERE l.ma_loai_hang='DE-LUOI' AND f.base_unit='cái' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.m - interval '12 months'
GROUP BY 1 ORDER BY 3 DESC;
\echo
\echo === C. Tat ca san pham DE-LUOI/cai co gia goc > 1000 (moi dong, moi price_flag, moi thoi gian)
SELECT p.product_key, left(p.ten_hien_thi,55) ten, left(p.model_goc,20) model, h.ten_hien_thi hang, f.price_flag, COUNT(*) so_dong, round(MIN(f.gia_don_vi_goc)::numeric,0) gia_min, round(MAX(f.gia_don_vi_goc)::numeric,0) gia_max
FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING(product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key JOIN gold.dim_hang h ON h.manufacturer_id=f.manufacturer_id
WHERE l.ma_loai_hang='DE-LUOI' AND f.base_unit='cái' AND f.gia_don_vi_goc>1000 GROUP BY 1,2,3,4,5 ORDER BY 8 DESC, 1 LIMIT 40;

\echo
\echo === D. San pham DE-LUOI/cai co dong sach 12 thang ma ten khong neu vat lieu (go, inox, thep, kim loai, nhua)
WITH moc AS (SELECT MAX(t.ngay) m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key)
SELECT p.product_key, p.ten_hien_thi, left(p.model_goc,25) model, h.ten_hien_thi hang, COUNT(*) so_dong, round(MIN(f.gia_don_vi_goc)::numeric,0) gmin, round(MAX(f.gia_don_vi_goc)::numeric,0) gmax
FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING(product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key JOIN gold.dim_hang h ON h.manufacturer_id=f.manufacturer_id, moc
WHERE l.ma_loai_hang='DE-LUOI' AND f.base_unit='cái' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND t.ngay >= moc.m - interval '12 months'
  AND p.ten_hien_thi !~* '(gỗ|inox|thép|kim loại|nhựa)' GROUP BY 1,2,3,4 ORDER BY 5 DESC;
ROLLBACK;

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 6: Q5, Cholesterol / ml theo nhóm nước sản xuất

WITH /*MOC*/ d AS (
  SELECT x.nhom_nuoc_sx AS g, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_xuat_xu x ON x.origin_key = f.origin_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'SH.CHOL.THUOC_THU' AND f.base_unit = 'ml' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
dw AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval),
chung AS (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS tv FROM dw)
SELECT g AS k_nhom, (SELECT cs FROM w) AS cua_so, COUNT(*) AS n_nhom,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) END AS p25, CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) END AS trung_vi,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) END AS p75,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) / (SELECT tv FROM chung) - 1 END AS chenh_so_voi_chung
FROM dw GROUP BY g ORDER BY 1;

-- @khoi 6b: Q5, Đè lưỡi (DE-LUOI) / cái theo hãng

WITH /*MOC*/ d AS (
  SELECT h.ten_hien_thi AS g, h.la_nhieu_hang AS nhieu, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id CROSS JOIN moc
  WHERE l.ma_loai_hang = 'DE-LUOI' AND f.base_unit = 'cái' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
dw AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval),
chung AS (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS tv FROM dw)
SELECT g AS k_nhom, (SELECT cs FROM w) AS cua_so, COUNT(*) AS n_nhom,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) END AS p25, CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) END AS trung_vi,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) END AS p75,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) / (SELECT tv FROM chung) - 1 END AS chenh_so_voi_chung
FROM dw WHERE NOT nhieu GROUP BY g ORDER BY 1;

-- @khoi 6c: Q5, Đè lưỡi (DE-LUOI) / cái theo nhóm nước sản xuất

WITH /*MOC*/ d AS (
  SELECT x.nhom_nuoc_sx AS g, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key JOIN gold.dim_xuat_xu x ON x.origin_key = f.origin_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'DE-LUOI' AND f.base_unit = 'cái' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d),
dw AS (SELECT d.* FROM d CROSS JOIN w WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval),
chung AS (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS tv FROM dw)
SELECT g AS k_nhom, (SELECT cs FROM w) AS cua_so, COUNT(*) AS n_nhom,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) END AS p25, CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) END AS trung_vi,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) END AS p75,
       CASE WHEN COUNT(*) >= 3 THEN percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) / (SELECT tv FROM chung) - 1 END AS chenh_so_voi_chung
FROM dw GROUP BY g ORDER BY 1;
