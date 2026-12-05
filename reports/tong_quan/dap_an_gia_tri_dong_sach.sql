-- Đáp án cho "Giá trị ước tính" của trang Power BI Tổng quan (quy tắc 05/12/2026). CHỈ ĐỌC trên schema gold.
-- Chạy: psql -X -A -F " | " -f reports/tong_quan/dap_an_gia_tri_dong_sach.sql  (kết quả lưu ở dap_an_gia_tri_dong_sach_ketqua.txt)
--
-- ĐIỀU KIỆN DÒNG SẠCH: lấy đúng như Gold đang dùng, sql/gold/03_loai_hang.sql (dòng 4 và mệnh đề WHERE của mv_dong_sach_loai_hang):
--   price_flag = 'none' AND base_unit IS NOT NULL AND gia_don_vi_goc > 0.
--   Cùng điều kiện với cột fact[dong_sach] của mô hình Power BI (ở đó base_unit rỗng cũng bị loại: thêm base_unit <> '' cho khớp).
-- GIÁ TRỊ ƯỚC TÍNH = so_luong x don_gia (hai cột mô hình đã nạp), chỉ cộng trên dòng sạch. Không phải giá trị hợp đồng.
-- Không loại thông báo mời thầu nào theo mã. Mã IB2300386139 chỉ xuất hiện trong phép kiểm (a) bên dưới.
-- TỶ LỆ LẦN TRÚNG ĐÃ KIỂM GIÁ = số dòng sạch / tổng số dòng.
\set sach 'f.price_flag = ''none'' AND f.base_unit IS NOT NULL AND f.base_unit <> '''' AND f.gia_don_vi_goc > 0'

\echo == (a) so dong cua IB2300386139 thuoc dong sach (phai bang 0)
SELECT COUNT(*) AS so_dong_cua_tbmt, COUNT(*) FILTER (WHERE :sach) AS so_dong_sach_cua_tbmt
FROM gold.fact_trung_thau f WHERE f.ma_tbmt = 'IB2300386139';

\echo == (b) ty trong cua 10 dong gia tri lon nhat trong tong gia tri dong sach (phai duoi 5 %)
WITH t AS (
  SELECT f.fact_id, f.so_luong::double precision * f.don_gia::double precision AS gt
  FROM gold.fact_trung_thau f WHERE :sach AND f.so_luong IS NOT NULL AND f.don_gia IS NOT NULL),
top10 AS (SELECT gt FROM t ORDER BY gt DESC, fact_id LIMIT 10)
SELECT (SELECT COUNT(*) FROM t) AS so_dong_co_gia_tri,
       ROUND(((SELECT SUM(gt) FROM t) / 1e9)::numeric, 1) AS tong_ty_dong,
       ROUND(((SELECT SUM(gt) FROM top10) / 1e9)::numeric, 1) AS top10_ty_dong,
       ROUND((100 * (SELECT SUM(gt) FROM top10) / (SELECT SUM(gt) FROM t))::numeric, 2) AS top10_pct;

\echo == 10 dong gia tri lon nhat tren dong sach (de soat)
SELECT f.fact_id, f.ma_tbmt, f.so_luong::numeric(20,0) AS so_luong, f.don_gia::numeric(20,0) AS don_gia,
       ROUND((f.so_luong::double precision * f.don_gia::double precision / 1e9)::numeric, 2) AS gia_tri_ty_dong, g.nhom_cap_2
FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key)
WHERE :sach AND f.so_luong IS NOT NULL AND f.don_gia IS NOT NULL
ORDER BY f.so_luong::double precision * f.don_gia::double precision DESC, f.fact_id LIMIT 10;

\echo == tong: lan trung, dong sach, ty le da kiem gia, gia tri uoc tinh (dong)
SELECT COUNT(*) AS lan_trung, COUNT(*) FILTER (WHERE :sach) AS dong_sach,
       ROUND((100.0 * COUNT(*) FILTER (WHERE :sach) / COUNT(*))::numeric, 4) AS ty_le_kiem_gia_pct,
       ROUND((SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach))::numeric, 0) AS gia_tri_dong,
       COUNT(*) FILTER (WHERE :sach AND (f.so_luong IS NULL OR f.don_gia IS NULL)) AS dong_sach_thieu_so_luong_hoac_don_gia
FROM gold.fact_trung_thau f;

\echo == theo nam
SELECT d.nam, COUNT(*) AS lan_trung,
       ROUND((100.0 * COUNT(*) FILTER (WHERE :sach) / COUNT(*))::numeric, 4) AS ty_le_kiem_gia_pct,
       ROUND((SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach))::numeric, 0) AS gia_tri_dong
FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key) GROUP BY d.nam ORDER BY d.nam;

\echo == theo nhom cap 1
SELECT g.nhom_cap_1, COUNT(*) AS lan_trung,
       ROUND((100.0 * COUNT(*) FILTER (WHERE :sach) / COUNT(*))::numeric, 4) AS ty_le_kiem_gia_pct,
       ROUND((SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach))::numeric, 0) AS gia_tri_dong,
       ROUND((100 * SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach)
             / SUM(SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach)) OVER ())::numeric, 4) AS ty_trong_gia_tri_pct
FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) GROUP BY g.nhom_cap_1 ORDER BY gia_tri_dong DESC;

\echo == theo nhom cap 2
SELECT g.nhom_cap_2, COUNT(*) AS lan_trung,
       ROUND((100.0 * COUNT(*) / SUM(COUNT(*)) OVER ())::numeric, 4) AS ty_trong_lan_trung_pct,
       ROUND((100.0 * COUNT(*) FILTER (WHERE :sach) / COUNT(*))::numeric, 4) AS ty_le_kiem_gia_pct,
       ROUND((SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach))::numeric, 0) AS gia_tri_dong,
       ROUND((100 * SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach)
             / SUM(SUM(f.so_luong::double precision * f.don_gia::double precision) FILTER (WHERE :sach)) OVER ())::numeric, 4) AS ty_trong_gia_tri_pct
FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) GROUP BY g.nhom_cap_2 ORDER BY lan_trung DESC;

\echo == moc du lieu va luot nap
SELECT MAX(d.ngay) AS ngay_moc, MIN(d.ngay) AS ngay_dau, COUNT(*) AS so_dong FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key);

\echo == dieu kien du cua T3 theo quy tac gia tri moi (36 thang, bo nha thau -1: >= 30 lan trung va >= 30 dong sach)
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
r AS (
  SELECT g.nhom_cap_2, COUNT(*) AS n, COUNT(*) FILTER (WHERE :sach) AS n_sach
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) JOIN gold.dim_thoi_gian d USING (date_key) CROSS JOIN moc
  WHERE d.ngay >= moc.m - INTERVAL '36 months' AND f.contractor_key <> -1 GROUP BY g.nhom_cap_2)
SELECT COUNT(*) AS so_nhom, COUNT(*) FILTER (WHERE n >= 30 AND n_sach >= 30) AS du_dieu_kien, MIN(n_sach) AS it_dong_sach_nhat FROM r;
