-- Đáp án kiểm Q6 (xu hướng và số lượng lớn/nhỏ) cho Power BI, task 1/12 giai đoạn 2. CHỈ ĐỌC trên gold. Mốc dữ liệu = ngày đăng lớn nhất trong fact.
-- Chạy: psql -h localhost -U egp -d egp_gold -At -F ' | ' -f reports/powerbi_check/dap_an_q6.sql (kết nối đọc từ .env, không ghi mật khẩu vào file)
-- Tính độc lập với measure DAX: percentile_cont (nội suy tuyến tính, như PERCENTILEX.INC) trực tiếp trên gold.fact_trung_thau.
-- Quy tắc theo prompt: dòng sạch = price_flag 'none', base_unit không rỗng, gia_don_vi_goc > 0.
--  (1) % thay đổi trung vị 12 tháng gần nhất so với 12 tháng trước: gần = ngay >= mốc - 12 tháng; trước = mốc - 24 tháng <= ngay < mốc - 12 tháng; mỗi giai đoạn cần >= 3 dòng.
--  (2) % chênh giá số lượng lớn so với nhỏ: trong cửa sổ đã dùng (12 tháng nếu >= 3 dòng sạch), thêm so_luong_goc > 0;
--      nhỏ = so_luong_goc <= P25 của so_luong_goc, lớn = so_luong_goc >= P75; cần P75 > P25 và mỗi nhóm >= 3 dòng; kết quả = trung vị giá(lớn) / trung vị giá(nhỏ) - 1.
BEGIN TRANSACTION READ ONLY;
WITH moc AS (SELECT MAX(t.ngay) AS ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key),
cap(ma, dv) AS (VALUES ('SH.CHOL.THUOC_THU', 'ml'), ('SH.GLU.THUOC_THU', 'ml'), ('GT.KHAM', 'đôi'), ('GIUONG-BN', 'cái'), ('DIEN-CHAM', 'cái')),
d AS (
  SELECT c.ma, c.dv, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia, f.so_luong_goc::double precision AS sl
  FROM gold.fact_trung_thau f
  JOIN gold.dim_san_pham p ON p.product_key = f.product_key
  JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN cap c ON c.ma = l.ma_loai_hang AND c.dv = f.base_unit
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key
  CROSS JOIN moc
  WHERE f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0
),
xu AS (
  SELECT ma, dv,
         COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n_gan,
         COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months' AND ngay < ngay_moc - INTERVAL '12 months') AS n_truoc,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS tv_gan,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months' AND ngay < ngay_moc - INTERVAL '12 months') AS tv_truoc
  FROM d GROUP BY ma, dv),
w AS (  -- cửa sổ đã dùng cho mức (loại hàng, đơn vị): 12, 24 hoặc 36 tháng
  SELECT ma, dv, CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12
                      WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs
  FROM d GROUP BY ma, dv),
dw AS (SELECT d.* FROM d JOIN w USING (ma, dv) WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval AND d.sl > 0),
q AS (SELECT ma, dv, percentile_cont(0.25) WITHIN GROUP (ORDER BY sl) AS q25, percentile_cont(0.75) WITHIN GROUP (ORDER BY sl) AS q75 FROM dw GROUP BY ma, dv),
sl_ AS (
  SELECT dw.ma, dw.dv, q.q25, q.q75,
         COUNT(*) FILTER (WHERE dw.sl <= q.q25) AS n_nho, COUNT(*) FILTER (WHERE dw.sl >= q.q75) AS n_lon,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY dw.gia) FILTER (WHERE dw.sl <= q.q25) AS tv_nho,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY dw.gia) FILTER (WHERE dw.sl >= q.q75) AS tv_lon
  FROM dw JOIN q USING (ma, dv) GROUP BY dw.ma, dw.dv, q.q25, q.q75)
SELECT xu.ma, xu.dv, w.cs AS cua_so,
       xu.n_gan, xu.n_truoc, round(xu.tv_gan::numeric, 2) AS tv_gan, round(xu.tv_truoc::numeric, 2) AS tv_truoc,
       CASE WHEN xu.n_gan >= 3 AND xu.n_truoc >= 3 THEN round((xu.tv_gan / xu.tv_truoc - 1)::numeric, 6) END AS pct_thay_doi_12m,
       sl_.q25 AS sl_p25, sl_.q75 AS sl_p75, sl_.n_nho, sl_.n_lon, round(sl_.tv_nho::numeric, 2) AS tv_nho, round(sl_.tv_lon::numeric, 2) AS tv_lon,
       CASE WHEN sl_.q75 > sl_.q25 AND sl_.n_nho >= 3 AND sl_.n_lon >= 3 THEN round((sl_.tv_lon / sl_.tv_nho - 1)::numeric, 6) END AS pct_lon_so_voi_nho
FROM xu JOIN w USING (ma, dv) LEFT JOIN sl_ ON sl_.ma = xu.ma AND sl_.dv = xu.dv
ORDER BY xu.ma, xu.dv;
ROLLBACK;

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 8: Q6: % thay đổi trung vị 12 tháng gần nhất so với 12 tháng trước, và % chênh giá số lượng lớn so với nhỏ

WITH /*MOC*/ cap(ma, dv) AS (VALUES ('SH.CHOL.THUOC_THU', 'ml'), ('SH.GLU.THUOC_THU', 'ml'), ('GT.KHAM', 'đôi'), ('GIUONG-BN', 'cái'), ('DIEN-CHAM', 'cái')),
d AS (
  SELECT c.ma, c.dv, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia, f.so_luong_goc::double precision AS sl
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p ON p.product_key = f.product_key JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN cap c ON c.ma = l.ma_loai_hang AND c.dv = f.base_unit JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
xu AS (
  SELECT ma, dv, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS n_gan,
         COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months' AND ngay < ngay_moc - INTERVAL '12 months') AS n_truoc,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') AS tv_gan,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months' AND ngay < ngay_moc - INTERVAL '12 months') AS tv_truoc
  FROM d GROUP BY ma, dv),
w AS (SELECT ma, dv, CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM d GROUP BY ma, dv),
dw AS (SELECT d.* FROM d JOIN w USING (ma, dv) WHERE d.ngay >= d.ngay_moc - (w.cs || ' months')::interval AND d.sl > 0),
q AS (SELECT ma, dv, percentile_cont(0.25) WITHIN GROUP (ORDER BY sl) AS q25, percentile_cont(0.75) WITHIN GROUP (ORDER BY sl) AS q75 FROM dw GROUP BY ma, dv),
s AS (
  SELECT dw.ma, dw.dv, q.q25, q.q75, COUNT(*) FILTER (WHERE dw.sl <= q.q25) AS n_nho, COUNT(*) FILTER (WHERE dw.sl >= q.q75) AS n_lon,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY dw.gia) FILTER (WHERE dw.sl <= q.q25) AS tv_nho, percentile_cont(0.5) WITHIN GROUP (ORDER BY dw.gia) FILTER (WHERE dw.sl >= q.q75) AS tv_lon
  FROM dw JOIN q USING (ma, dv) GROUP BY dw.ma, dw.dv, q.q25, q.q75)
SELECT xu.ma AS k_ma, xu.dv AS k_dv,
       CASE WHEN xu.n_gan >= 3 AND xu.n_truoc >= 3 THEN xu.tv_gan / xu.tv_truoc - 1 END AS pct_thay_doi_12m,
       CASE WHEN s.q75 > s.q25 AND s.n_nho >= 3 AND s.n_lon >= 3 THEN s.tv_lon / s.tv_nho - 1 END AS pct_lon_so_voi_nho
FROM xu LEFT JOIN s ON s.ma = xu.ma AND s.dv = xu.dv ORDER BY 1, 2;
