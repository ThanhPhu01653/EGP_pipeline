-- Loại hàng: thống kê giá theo (loại hàng, đơn vị gốc) và theo nhóm nước sản xuất, trong gold_staging (quyết định 23/11).
-- src/gold_load.py chạy file này SAU 02_tang3.sql (cần price_flag) và TRƯỚC đối chiếu/đổi tên schema.
-- Mỗi câu lệnh kết thúc bằng ";" ở cuối dòng; không đặt ";" trong chuỗi hay chú thích cuối dòng.
-- Quy tắc: dòng sạch = price_flag 'none', có base_unit và gia_don_vi_goc > 0; giá thống kê là giá theo ĐƠN VỊ GỐC (không trộn đơn vị trong một trung vị).
-- Cửa sổ thời gian tính theo NGÀY MỐC DỮ LIỆU (ngày đăng lớn nhất trong fact), không theo ngày hôm nay: 12 tháng; dưới 3 dòng sạch thì 24, rồi 36 tháng.

-- Mỗi dòng = một dòng sạch của sản phẩm đã gán loại hàng, trong 36 tháng gần nhất; t12, t24 cho biết dòng nằm trong cửa sổ nào.
CREATE MATERIALIZED VIEW gold_staging.mv_dong_sach_loai_hang AS
WITH moc AS (
  SELECT MAX(t.ngay) AS ngay_moc
  FROM gold_staging.fact_trung_thau f JOIN gold_staging.dim_thoi_gian t ON t.date_key = f.date_key
)
SELECT f.fact_id, p.loai_hang_key, f.base_unit, o.nhom_nuoc_sx, f.product_key, f.manufacturer_id, f.buyer_key, f.province_key, t.ngay, moc.ngay_moc,
       f.gia_don_vi_goc::double precision AS gia,
       (t.ngay >= moc.ngay_moc - INTERVAL '12 months') AS t12,
       (t.ngay >= moc.ngay_moc - INTERVAL '24 months') AS t24
FROM gold_staging.fact_trung_thau f
JOIN gold_staging.dim_san_pham p ON p.product_key = f.product_key
JOIN gold_staging.dim_thoi_gian t ON t.date_key = f.date_key
JOIN gold_staging.dim_xuat_xu o ON o.origin_key = f.origin_key
CROSS JOIN moc
WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0
  AND t.ngay >= moc.ngay_moc - INTERVAL '36 months';

-- it_du_lieu: loại hàng có dưới 10 dòng sạch trong 24 tháng (mọi đơn vị gốc cộng lại).
UPDATE gold_staging.dim_loai_hang l
SET it_du_lieu = (SELECT COUNT(*) FROM gold_staging.mv_dong_sach_loai_hang m WHERE m.loai_hang_key = l.loai_hang_key AND m.t24) < 10
WHERE l.loai_hang_key <> -1;

-- Giá tham khảo theo (loại hàng, đơn vị gốc).
CREATE VIEW gold_staging.v_tra_cuu_loai_hang AS
WITH g AS (
  SELECT loai_hang_key, base_unit,
         COUNT(*) FILTER (WHERE t12) AS n12, COUNT(*) FILTER (WHERE t24) AS n24
  FROM gold_staging.mv_dong_sach_loai_hang GROUP BY loai_hang_key, base_unit
), w AS (
  SELECT loai_hang_key, base_unit, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cua_so_thang FROM g
)
SELECT l.ma_loai_hang, l.ten_loai_hang, l.nhom_hang, l.it_du_lieu, w.base_unit AS don_vi_goc, w.cua_so_thang,
       COUNT(*) AS so_dong_sach,
       COUNT(DISTINCT m.product_key) AS so_san_pham,
       COUNT(DISTINCT m.manufacturer_id) FILTER (WHERE m.manufacturer_id <> -1) AS so_hang,
       COUNT(DISTINCT m.buyer_key) FILTER (WHERE m.buyer_key <> -1) AS so_don_vi_mua,
       COUNT(DISTINCT m.province_key) FILTER (WHERE m.province_key <> -1) AS so_tinh,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY m.gia) AS p25,
       percentile_cont(0.5)  WITHIN GROUP (ORDER BY m.gia) AS trung_vi,
       percentile_cont(0.75) WITHIN GROUP (ORDER BY m.gia) AS p75,
       MIN(m.gia) AS gia_min, MAX(m.gia) AS gia_max,
       MAX(m.ngay) AS ngay_gan_nhat, MAX(m.ngay_moc) AS ngay_moc_du_lieu,
       (COUNT(*) >= 3) AS du_lieu_du
FROM w
JOIN gold_staging.mv_dong_sach_loai_hang m
  ON m.loai_hang_key = w.loai_hang_key AND m.base_unit = w.base_unit
 AND (w.cua_so_thang = 36 OR (w.cua_so_thang = 24 AND m.t24) OR (w.cua_so_thang = 12 AND m.t12))
JOIN gold_staging.dim_loai_hang l ON l.loai_hang_key = w.loai_hang_key
GROUP BY l.ma_loai_hang, l.ten_loai_hang, l.nhom_hang, l.it_du_lieu, w.base_unit, w.cua_so_thang;

-- Giá tham khảo theo (loại hàng, đơn vị gốc, nhóm nước sản xuất): cùng quy tắc cửa sổ, áp cho TỪNG nhóm riêng (nhóm ít dòng có thể dùng cửa sổ rộng hơn).
-- nhom_nuoc_sx là nhóm tham khảo, không phải phân nhóm theo Thông tư 57/2025; 'Chưa xác định' là dòng không có nước, không phải vùng.
CREATE VIEW gold_staging.v_gia_theo_nhom_nuoc AS
WITH g AS (
  SELECT loai_hang_key, base_unit, nhom_nuoc_sx,
         COUNT(*) FILTER (WHERE t12) AS n12, COUNT(*) FILTER (WHERE t24) AS n24
  FROM gold_staging.mv_dong_sach_loai_hang GROUP BY loai_hang_key, base_unit, nhom_nuoc_sx
), w AS (
  SELECT loai_hang_key, base_unit, nhom_nuoc_sx, CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36 END AS cua_so_thang FROM g
)
SELECT l.ma_loai_hang, l.ten_loai_hang, w.base_unit AS don_vi_goc, w.nhom_nuoc_sx, w.cua_so_thang,
       COUNT(*) AS so_dong_sach,
       COUNT(DISTINCT m.product_key) AS so_san_pham,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY m.gia) AS p25,
       percentile_cont(0.5)  WITHIN GROUP (ORDER BY m.gia) AS trung_vi,
       percentile_cont(0.75) WITHIN GROUP (ORDER BY m.gia) AS p75,
       (COUNT(*) >= 3) AS du_lieu_du
FROM w
JOIN gold_staging.mv_dong_sach_loai_hang m
  ON m.loai_hang_key = w.loai_hang_key AND m.base_unit = w.base_unit AND m.nhom_nuoc_sx IS NOT DISTINCT FROM w.nhom_nuoc_sx
 AND (w.cua_so_thang = 36 OR (w.cua_so_thang = 24 AND m.t24) OR (w.cua_so_thang = 12 AND m.t12))
JOIN gold_staging.dim_loai_hang l ON l.loai_hang_key = w.loai_hang_key
GROUP BY l.ma_loai_hang, l.ten_loai_hang, w.base_unit, w.nhom_nuoc_sx, w.cua_so_thang;

ANALYZE gold_staging.dim_loai_hang;
