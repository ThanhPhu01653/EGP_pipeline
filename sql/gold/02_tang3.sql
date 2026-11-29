-- Tầng 3: gắn cờ giá và dựng view tra cứu giá trong schema gold_staging (luật đã duyệt 31/10, docs/gold_design.md mục "Tầng 3").
-- src/gold_load.py chạy file này SAU khi nạp fact và chỉ mục, TRƯỚC đối chiếu và đổi tên schema (nên gold_staging đổi thành gold mang theo view).
-- Mỗi câu lệnh kết thúc bằng ";" ở cuối dòng; không đặt ";" trong chuỗi hay chú thích cuối dòng.
-- Tầng 3 chỉ gắn cờ: không sửa giá, không xóa dòng.

-- Trung vị và tứ phân vị giá mỗi sản phẩm: chỉ dòng identified có don_gia > 0 (double precision vì percentile_cont không nhận numeric).
CREATE MATERIALIZED VIEW gold_staging.mv_gia_san_pham AS
SELECT product_key,
       COUNT(*) AS so_dong,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY don_gia::double precision) AS p25,
       percentile_cont(0.5)  WITHIN GROUP (ORDER BY don_gia::double precision) AS trung_vi,
       percentile_cont(0.75) WITHIN GROUP (ORDER BY don_gia::double precision) AS p75
FROM gold_staging.fact_trung_thau
WHERE identity_tier = 'identified' AND don_gia > 0 AND product_key <> -1
GROUP BY product_key;

-- Dòng không đánh giá được (chưa định danh, hoặc không có giá > 0): not_evaluated, không để NULL.
UPDATE gold_staging.fact_trung_thau
SET price_flag = 'not_evaluated'
WHERE identity_tier <> 'identified' OR don_gia IS NULL OR don_gia <= 0 OR product_key = -1;

-- Dòng còn lại: thứ tự ưu tiên no_group > suspected_total > price_outlier > none.
UPDATE gold_staging.fact_trung_thau f
SET price_flag = CASE
  WHEN m.so_dong < 3 THEN 'no_group'
  WHEN f.so_luong >= 3
   AND abs(f.don_gia::double precision / m.trung_vi / f.so_luong::double precision - 1) <= 0.1 THEN 'suspected_total'
  WHEN f.don_gia::double precision / m.trung_vi >= 10 OR f.don_gia::double precision / m.trung_vi <= 0.1 THEN 'price_outlier'
  ELSE 'none' END
FROM gold_staging.mv_gia_san_pham m
WHERE f.product_key = m.product_key AND f.identity_tier = 'identified' AND f.don_gia > 0;

-- Tra cứu giá: mỗi sản phẩm một dòng. gia_min_sach, gia_max_sach là double precision (29/11: numeric không giới hạn scale có thể không vừa System.Decimal của Power BI). Giá thống kê chỉ từ dòng sạch (price_flag = 'none'); số tỉnh, số đơn vị mua, ngày gần nhất tính trên mọi dòng của sản phẩm.
-- ten_hang_hoa_dai_dien = lower(tên hàng hóa gốc xuất hiện nhiều nhất của product_key; hòa thì theo thứ tự chữ) lấy từ dim_san_pham.ten_thiet_bi (mode_sql trong gold_load.py);
-- model_hien_thi = model gốc xuất hiện nhiều nhất (dim_san_pham.model_goc, cùng luật hòa). Fact không giữ tên/model gốc nên view đọc từ dim.
-- ten_hien_thi, ma_loai_hang, ten_loai_hang: tên hiển thị và loại hàng của sản phẩm (dim_san_pham, dim_loai_hang). du_dieu_kien_so_gia = có từ 3 dòng sạch
-- VÀ tỷ lệ dòng model_nhieu_ma < 50% (quy tắc hiện giá tham khảo theo từng sản phẩm, quyết định 23/11); sản phẩm thiếu thông tin tỷ lệ coi là 0%.
-- Nhóm hàng của sản phẩm = nhóm xuất hiện nhiều nhất trong các dòng fact của nó. Ngày gần nhất = ngày đăng kết quả.
CREATE VIEW gold_staging.v_tra_cuu_gia AS
WITH a AS (
  SELECT f.product_key,
         COUNT(*) AS so_dong_tat_ca,
         COUNT(*) FILTER (WHERE f.price_flag = 'none') AS so_dong_sach,
         percentile_cont(0.25) WITHIN GROUP (ORDER BY f.don_gia::double precision) FILTER (WHERE f.price_flag = 'none') AS p25_sach,
         percentile_cont(0.5)  WITHIN GROUP (ORDER BY f.don_gia::double precision) FILTER (WHERE f.price_flag = 'none') AS trung_vi_sach,
         percentile_cont(0.75) WITHIN GROUP (ORDER BY f.don_gia::double precision) FILTER (WHERE f.price_flag = 'none') AS p75_sach,
         MIN(f.don_gia::double precision) FILTER (WHERE f.price_flag = 'none') AS gia_min_sach,
         MAX(f.don_gia::double precision) FILTER (WHERE f.price_flag = 'none') AS gia_max_sach,
         MAX(f.date_key) AS ngay_gan_nhat_key,
         COUNT(DISTINCT f.province_key) FILTER (WHERE f.province_key <> -1) AS so_tinh,
         COUNT(DISTINCT f.buyer_key) FILTER (WHERE f.buyer_key <> -1) AS so_don_vi_mua,
         mode() WITHIN GROUP (ORDER BY f.group_key) AS group_key
  FROM gold_staging.fact_trung_thau f
  WHERE f.product_key <> -1
  GROUP BY f.product_key
)
SELECT p.product_key, p.comparison_key, p.ten_hang, p.manufacturer_key, p.model_loose, p.model_goc, p.unit_compare, p.ten_thiet_bi,
       lower(p.ten_thiet_bi) AS ten_hang_hoa_dai_dien, p.model_goc AS model_hien_thi,
       p.ten_hien_thi, p.ma_loai_hang, l.ten_loai_hang,
       g.nhom_cap_1, g.nhom_cap_2, p.is_generic_model,
       a.so_dong_tat_ca, a.so_dong_sach, a.trung_vi_sach, a.p25_sach, a.p75_sach, a.gia_min_sach, a.gia_max_sach,
       t.ngay AS ngay_gan_nhat, a.so_tinh, a.so_don_vi_mua,
       (a.so_dong_sach >= 3 AND COALESCE(p.ti_le_model_nhieu_ma, 0) < 0.5) AS du_dieu_kien_so_gia
FROM a
JOIN gold_staging.dim_san_pham p ON p.product_key = a.product_key
LEFT JOIN gold_staging.dim_nhom_hang g ON g.group_key = a.group_key
LEFT JOIN gold_staging.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
LEFT JOIN gold_staging.dim_thoi_gian t ON t.date_key = a.ngay_gan_nhat_key;

ANALYZE gold_staging.fact_trung_thau;
