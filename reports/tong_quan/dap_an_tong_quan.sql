-- Đáp án độc lập cho trang Power BI "Tổng quan" và báo cáo mục 4.9 (task 05/12). CHỈ ĐỌC trên schema gold (PostgreSQL).
-- Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tong_quan/chay_dap_an.py   (ghi dap_an_tong_quan_ketqua.txt)
-- hoặc trên Windows: psql -f reports/tong_quan/dap_an_tong_quan.sql (mỗi câu lệnh độc lập, kết thúc bằng dấu chấm phẩy ở cuối dòng).
-- Quy ước đánh dấu: dòng "-- #Tn.k" đặt tên cho câu lệnh ngay sau nó; trong chú thích KHÔNG dùng dấu chấm phẩy.
--
-- ĐỊNH NGHĨA CHUNG
--   Ngày mốc dữ liệu = MAX(dim_thoi_gian.ngay) của fact. Cửa sổ 36 tháng: ngay >= ngày mốc - 36 tháng (cùng công thức sql/gold/03_loai_hang.sql).
--   "Lần trúng" = một dòng fact. "Đơn vị mua" = buyer_key khác -1. "Nhà thầu" = contractor_key khác -1 (nhà thầu là đơn vị trúng thầu, thường là nhà phân phối, KHÔNG phải hãng sản xuất).
--   "Giá trị ước tính" = so_luong x don_gia (fact.gia_tri_uoc_tinh), KHÔNG phải giá trị hợp đồng. Khi cộng: bỏ dòng price_flag IN (price_outlier, suspected_total) và dòng gia_tri_uoc_tinh NULL.
--   "Biến thể nhạy" (cột *_bo_tbmt_top10): bỏ thêm mọi dòng thuộc các TBMT (ma_tbmt) có mặt trong 10 dòng giá trị lớn nhất (xem #T0.1, #T0.2). Chỉ để xem độ nhạy, không phải số chính thức.
--   "Dòng sạch" = price_flag = none, base_unit khác NULL, gia_don_vi_goc > 0 (giống v_tra_cuu_loai_hang). So giá chỉ BÊN TRONG một cặp (loại hàng, đơn vị gốc) hoặc một sản phẩm.

-- ===== T0. Kiểm tra nguyên tắc 2: tỷ trọng 10 dòng giá trị lớn nhất trong tổng giá trị ước tính
-- #T0.1 10 dòng giá trị ước tính lớn nhất (sau khi bỏ cờ giá) để chủ dự án xem
WITH t AS (
  SELECT f.fact_id, f.ma_tbmt, f.price_flag, f.identity_tier, f.so_luong, f.don_gia, f.gia_tri_uoc_tinh::double precision AS gt, g.nhom_cap_2, d.nam_thang
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) JOIN gold.dim_thoi_gian d USING (date_key)
  WHERE f.gia_tri_uoc_tinh IS NOT NULL AND f.price_flag NOT IN ('price_outlier', 'suspected_total')
), tot AS (SELECT SUM(gt) AS s FROM t)
SELECT ROW_NUMBER() OVER (ORDER BY gt DESC, fact_id) AS hang, fact_id, ma_tbmt, price_flag, identity_tier, so_luong::numeric(20,0) AS so_luong, don_gia::numeric(20,0) AS don_gia,
       ROUND((gt / 1e9)::numeric, 1) AS gia_tri_ty_dong, ROUND((100 * gt / tot.s)::numeric, 2) AS ty_trong_tong_pct, nhom_cap_2, nam_thang
FROM t CROSS JOIN tot ORDER BY gt DESC, fact_id LIMIT 10;

-- #T0.2 tỷ trọng top 10 trong tổng, trước và sau khi bỏ các TBMT chứa top 10
WITH t AS (
  SELECT f.fact_id, f.ma_tbmt, f.gia_tri_uoc_tinh::double precision AS gt
  FROM gold.fact_trung_thau f WHERE f.gia_tri_uoc_tinh IS NOT NULL AND f.price_flag NOT IN ('price_outlier', 'suspected_total')
), top10 AS (SELECT fact_id, ma_tbmt, gt FROM t ORDER BY gt DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10),
r AS (SELECT fact_id, gt FROM t WHERE ma_tbmt IS NULL OR ma_tbmt NOT IN (SELECT ma_tbmt FROM bad)),
r10 AS (SELECT gt FROM r ORDER BY gt DESC, fact_id LIMIT 10)
SELECT (SELECT COUNT(*) FROM t) AS so_dong_co_gia_tri,
       ROUND(((SELECT SUM(gt) FROM t) / 1e9)::numeric, 1) AS tong_ty_dong,
       ROUND(((SELECT SUM(gt) FROM top10) / 1e9)::numeric, 1) AS top10_ty_dong,
       ROUND((100 * (SELECT SUM(gt) FROM top10) / (SELECT SUM(gt) FROM t))::numeric, 2) AS top10_pct_tong,
       (SELECT COUNT(*) FROM bad) AS so_tbmt_chua_top10,
       (SELECT string_agg(ma_tbmt, ', ') FROM bad) AS tbmt_chua_top10,
       (SELECT COUNT(*) FROM gold.fact_trung_thau WHERE ma_tbmt IN (SELECT ma_tbmt FROM bad)) AS so_dong_cua_cac_tbmt_do,
       (SELECT COUNT(*) FROM r) AS so_dong_con_lai,
       ROUND(((SELECT SUM(gt) FROM r) / 1e9)::numeric, 1) AS tong_con_lai_ty_dong,
       ROUND((100 * (SELECT SUM(gt) FROM r10) / (SELECT SUM(gt) FROM r))::numeric, 2) AS top10_con_lai_pct;

-- ===== T1. Quy mô và xu hướng (toàn kỳ đến ngày mốc, theo tháng đăng kết quả)
-- #T1.1 thẻ tổng (toàn kỳ)
WITH moc AS (SELECT MAX(d.ngay) AS ngay_moc, MIN(d.ngay) AS ngay_dau FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
top10 AS (SELECT fact_id, ma_tbmt FROM gold.fact_trung_thau WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total') ORDER BY gia_tri_uoc_tinh DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10)
SELECT (SELECT ngay_dau FROM moc) AS ngay_dau, (SELECT ngay_moc FROM moc) AS ngay_moc,
       COUNT(*) AS so_lan_trung,
       COUNT(DISTINCT buyer_key) FILTER (WHERE buyer_key <> -1) AS so_don_vi_mua,
       COUNT(DISTINCT contractor_key) FILTER (WHERE contractor_key <> -1) AS so_nha_thau,
       COUNT(DISTINCT product_key) FILTER (WHERE product_key <> -1) AS so_san_pham_dinh_danh,
       COUNT(*) FILTER (WHERE price_flag IN ('price_outlier', 'suspected_total')) AS so_dong_bi_loai_do_co_gia,
       COUNT(*) FILTER (WHERE gia_tri_uoc_tinh IS NULL) AS so_dong_khong_co_gia_tri,
       COUNT(*) FILTER (WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total')) AS so_dong_cong_gia_tri,
       ROUND((SUM(gia_tri_uoc_tinh::double precision) FILTER (WHERE price_flag NOT IN ('price_outlier', 'suspected_total')) / 1e9)::numeric, 1) AS gia_tri_uoc_tinh_ty_dong,
       ROUND((SUM(gia_tri_uoc_tinh::double precision) FILTER (WHERE price_flag NOT IN ('price_outlier', 'suspected_total') AND (ma_tbmt IS NULL OR ma_tbmt NOT IN (SELECT ma_tbmt FROM bad))) / 1e9)::numeric, 1) AS gia_tri_bo_tbmt_top10_ty_dong
FROM gold.fact_trung_thau;

-- #T1.2 theo tháng đăng kết quả: lần trúng, đơn vị mua, giá trị ước tính (và biến thể bỏ TBMT chứa top 10)
WITH top10 AS (SELECT fact_id, ma_tbmt FROM gold.fact_trung_thau WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total') ORDER BY gia_tri_uoc_tinh DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10)
SELECT d.nam_thang, COUNT(*) AS so_lan_trung,
       COUNT(DISTINCT f.buyer_key) FILTER (WHERE f.buyer_key <> -1) AS so_don_vi_mua,
       ROUND((SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total')) / 1e9)::numeric, 1) AS gia_tri_ty_dong,
       ROUND((SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total') AND (f.ma_tbmt IS NULL OR f.ma_tbmt NOT IN (SELECT ma_tbmt FROM bad))) / 1e9)::numeric, 1) AS gia_tri_bo_tbmt_top10_ty_dong
FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)
GROUP BY d.nam_thang ORDER BY d.nam_thang;

-- #T1.3 kiểm: tổng lần trúng theo tháng = số dòng fact
SELECT (SELECT COUNT(*) FROM gold.fact_trung_thau) AS so_dong_fact,
       (SELECT SUM(n) FROM (SELECT COUNT(*) AS n FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key) GROUP BY d.nam_thang) x) AS tong_theo_thang;

-- ===== T2. Cơ cấu theo nhóm hàng (toàn kỳ)
-- #T2.1 nhóm cấp 1
WITH top10 AS (SELECT fact_id, ma_tbmt FROM gold.fact_trung_thau WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total') ORDER BY gia_tri_uoc_tinh DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10),
a AS (
  SELECT g.nhom_cap_1, COUNT(*) AS lan_trung,
         SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total')) AS gt,
         SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total') AND (f.ma_tbmt IS NULL OR f.ma_tbmt NOT IN (SELECT ma_tbmt FROM bad))) AS gt2
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) GROUP BY g.nhom_cap_1)
SELECT nhom_cap_1, lan_trung, ROUND((100.0 * lan_trung / SUM(lan_trung) OVER ())::numeric, 2) AS ty_trong_lan_trung_pct,
       ROUND((gt / 1e9)::numeric, 1) AS gia_tri_ty_dong, ROUND((100 * gt / SUM(gt) OVER ())::numeric, 2) AS ty_trong_gia_tri_pct,
       ROUND((gt2 / 1e9)::numeric, 1) AS gia_tri_bo_tbmt_top10_ty_dong, ROUND((100 * gt2 / SUM(gt2) OVER ())::numeric, 2) AS ty_trong_bo_tbmt_top10_pct
FROM a ORDER BY gt DESC;

-- #T2.2 nhóm cấp 2 (kèm nhóm cấp 1), sắp theo giá trị
WITH top10 AS (SELECT fact_id, ma_tbmt FROM gold.fact_trung_thau WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total') ORDER BY gia_tri_uoc_tinh DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10),
a AS (
  SELECT g.nhom_cap_1, g.nhom_cap_2, COUNT(*) AS lan_trung,
         SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total')) AS gt,
         SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total') AND (f.ma_tbmt IS NULL OR f.ma_tbmt NOT IN (SELECT ma_tbmt FROM bad))) AS gt2
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) GROUP BY g.nhom_cap_1, g.nhom_cap_2)
SELECT nhom_cap_1, nhom_cap_2, lan_trung, ROUND((100.0 * lan_trung / SUM(lan_trung) OVER ())::numeric, 2) AS ty_trong_lan_trung_pct,
       ROUND((gt / 1e9)::numeric, 1) AS gia_tri_ty_dong, ROUND((100 * gt / SUM(gt) OVER ())::numeric, 2) AS ty_trong_gia_tri_pct,
       ROUND((gt2 / 1e9)::numeric, 1) AS gia_tri_bo_tbmt_top10_ty_dong, ROUND((100 * gt2 / SUM(gt2) OVER ())::numeric, 2) AS ty_trong_bo_tbmt_top10_pct
FROM a ORDER BY gt DESC;

-- #T2.3 kiểm: tổng tỷ trọng lần trúng và giá trị theo nhóm cấp 2 = 100 và tỷ trọng riêng của nhóm Chưa phân loại
WITH a AS (
  SELECT g.nhom_cap_2, COUNT(*) AS lan_trung,
         SUM(f.gia_tri_uoc_tinh::double precision) FILTER (WHERE f.price_flag NOT IN ('price_outlier', 'suspected_total')) AS gt
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) GROUP BY g.nhom_cap_2)
SELECT ROUND(SUM(100.0 * lan_trung / (SELECT SUM(lan_trung) FROM a))::numeric, 6) AS tong_ty_trong_lan_trung,
       ROUND(SUM(100 * gt / (SELECT SUM(gt) FROM a))::numeric, 6) AS tong_ty_trong_gia_tri,
       ROUND((100.0 * MAX(lan_trung) FILTER (WHERE nhom_cap_2 = 'Chưa phân loại') / SUM(lan_trung))::numeric, 2) AS chua_phan_loai_pct_lan_trung,
       ROUND((100 * MAX(gt) FILTER (WHERE nhom_cap_2 = 'Chưa phân loại') / SUM(gt))::numeric, 2) AS chua_phan_loai_pct_gia_tri
FROM a;

-- ===== T3. Tập trung nguồn cung theo nhóm hàng cấp 2, 36 tháng
-- Ngưỡng tối thiểu: nhóm có >= 30 lần trúng VÀ >= 30 dòng có giá trị ước tính (sau bỏ cờ giá) trong 36 tháng. Dòng nhà thầu = -1 (1 dòng) bị bỏ.
-- HHI = tổng bình phương thị phần (%) của nhà thầu trong nhóm, theo giá trị ước tính (hhi_gia_tri) và theo số lần trúng (hhi_lan_trung). Khoảng hợp lệ 0 đến 10.000.
-- #T3.1 mỗi nhóm cấp 2 đủ điều kiện
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
top10 AS (SELECT fact_id, ma_tbmt FROM gold.fact_trung_thau WHERE gia_tri_uoc_tinh IS NOT NULL AND price_flag NOT IN ('price_outlier', 'suspected_total') ORDER BY gia_tri_uoc_tinh DESC, fact_id LIMIT 10),
bad AS (SELECT DISTINCT ma_tbmt FROM top10),
r AS (
  SELECT g.nhom_cap_2, f.contractor_key,
         (f.gia_tri_uoc_tinh IS NOT NULL AND f.price_flag NOT IN ('price_outlier', 'suspected_total')) AS co_gt,
         (f.gia_tri_uoc_tinh IS NOT NULL AND f.price_flag NOT IN ('price_outlier', 'suspected_total') AND (f.ma_tbmt IS NULL OR f.ma_tbmt NOT IN (SELECT ma_tbmt FROM bad))) AS co_gt2,
         f.gia_tri_uoc_tinh::double precision AS gt
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) JOIN gold.dim_thoi_gian d USING (date_key) CROSS JOIN moc
  WHERE d.ngay >= moc.m - INTERVAL '36 months' AND f.contractor_key <> -1),
c AS (  -- một dòng cho mỗi (nhóm, nhà thầu)
  SELECT nhom_cap_2, contractor_key, COUNT(*) AS n, COALESCE(SUM(gt) FILTER (WHERE co_gt), 0) AS v, COALESCE(SUM(gt) FILTER (WHERE co_gt2), 0) AS v2
  FROM r GROUP BY nhom_cap_2, contractor_key),
tot AS (
  SELECT nhom_cap_2, SUM(n) AS tn, SUM(v) AS tv, SUM(v2) AS tv2, COUNT(*) AS so_nha_thau,
         (SELECT COUNT(*) FROM r r2 WHERE r2.nhom_cap_2 = c.nhom_cap_2 AND r2.co_gt) AS n_co_gt
  FROM c GROUP BY nhom_cap_2),
rk AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY c.nhom_cap_2 ORDER BY c.v DESC, c.contractor_key) AS rv, ROW_NUMBER() OVER (PARTITION BY c.nhom_cap_2 ORDER BY c.n DESC, c.contractor_key) AS rn,
         ROW_NUMBER() OVER (PARTITION BY c.nhom_cap_2 ORDER BY c.v2 DESC, c.contractor_key) AS rv2
  FROM c)
SELECT t.nhom_cap_2, t.tn AS lan_trung_36t, t.n_co_gt AS dong_co_gia_tri, t.so_nha_thau,
       ROUND((100 * SUM(rk.v) FILTER (WHERE rk.rv <= 5) / t.tv)::numeric, 2) AS top5_gia_tri_pct,
       ROUND(SUM(POWER(100 * rk.v / t.tv, 2))::numeric, 0) AS hhi_gia_tri,
       ROUND((100 * SUM(rk.n) FILTER (WHERE rk.rn <= 5) / t.tn)::numeric, 2) AS top5_lan_trung_pct,
       ROUND(SUM(POWER(100.0 * rk.n / t.tn, 2))::numeric, 0) AS hhi_lan_trung,
       ROUND((100 * SUM(rk.v2) FILTER (WHERE rk.rv2 <= 5) / NULLIF(t.tv2, 0))::numeric, 2) AS top5_gia_tri_bo_tbmt_top10_pct,
       ROUND(SUM(POWER(100 * rk.v2 / NULLIF(t.tv2, 0), 2))::numeric, 0) AS hhi_gia_tri_bo_tbmt_top10,
       ROUND(SUM(100 * rk.v / t.tv)::numeric, 4) AS kiem_tong_thi_phan_pct
FROM tot t JOIN rk USING (nhom_cap_2)
WHERE t.tn >= 30 AND t.n_co_gt >= 30
GROUP BY t.nhom_cap_2, t.tn, t.n_co_gt, t.so_nha_thau, t.tv, t.tv2
ORDER BY t.tv DESC;

-- #T3.2 số nhóm đủ điều kiện và số nhóm bị loại
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
r AS (
  SELECT g.nhom_cap_2, COUNT(*) AS n, COUNT(*) FILTER (WHERE f.gia_tri_uoc_tinh IS NOT NULL AND f.price_flag NOT IN ('price_outlier', 'suspected_total')) AS n_gt
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) JOIN gold.dim_thoi_gian d USING (date_key) CROSS JOIN moc
  WHERE d.ngay >= moc.m - INTERVAL '36 months' AND f.contractor_key <> -1 GROUP BY g.nhom_cap_2)
SELECT COUNT(*) AS so_nhom_cap_2_co_dong_36t, COUNT(*) FILTER (WHERE n >= 30 AND n_gt >= 30) AS du_dieu_kien, COUNT(*) FILTER (WHERE NOT (n >= 30 AND n_gt >= 30)) AS bi_loai,
       (SELECT string_agg(nhom_cap_2 || ' (' || n || ' lần, ' || n_gt || ' có giá trị)', ' | ') FROM r WHERE NOT (n >= 30 AND n_gt >= 30)) AS nhom_bi_loai
FROM r;

-- ===== T4. Độ phân tán giá P75/P25 (36 tháng, dòng sạch)
-- (a) cặp (loại hàng, đơn vị gốc) có >= 10 dòng sạch. (b) sản phẩm có >= 10 dòng sạch (mỗi sản phẩm có đúng một đơn vị gốc).
-- Nhóm cấp 1 của cặp = dim_loai_hang.nhom_hang, đổi từ tên nhóm cấp 2 sang cấp 1 qua dim_nhom_hang khi nhom_hang là tên cấp 2. Nhóm cấp 1 của sản phẩm = v_tra_cuu_gia.nhom_cap_1 (nhóm xuất hiện nhiều nhất của sản phẩm).
-- #T4.1 số cặp, số sản phẩm và số bị loại theo ngưỡng
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT f.product_key, p.loai_hang_key, f.base_unit, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pa AS (SELECT loai_hang_key, base_unit, COUNT(*) AS n FROM d WHERE loai_hang_key <> -1 GROUP BY 1, 2),
pr AS (SELECT product_key, COUNT(*) AS n FROM d GROUP BY 1)
SELECT (SELECT COUNT(*) FROM pa) AS cap_co_dong_sach_36t, (SELECT COUNT(*) FROM pa WHERE n >= 10) AS cap_du_dieu_kien, (SELECT COUNT(*) FROM pa WHERE n < 10) AS cap_bi_loai_duoi_10,
       (SELECT COUNT(*) FROM pr) AS san_pham_co_dong_sach_36t, (SELECT COUNT(*) FROM pr WHERE n >= 10) AS san_pham_du_dieu_kien, (SELECT COUNT(*) FROM pr WHERE n < 10) AS san_pham_bi_loai_duoi_10;

-- #T4.2 (a) tổng hợp theo nhóm hàng cấp 1: trung vị của tỷ số P75/P25 các cặp đủ điều kiện
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT p.loai_hang_key, f.base_unit, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pa AS (
  SELECT loai_hang_key, base_unit, COUNT(*) AS n, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75
  FROM d GROUP BY 1, 2 HAVING COUNT(*) >= 10),
x AS (SELECT COALESCE((SELECT MIN(g.nhom_cap_1) FROM gold.dim_nhom_hang g WHERE g.nhom_cap_2 = l.nhom_hang), l.nhom_hang) AS nhom_hang, pa.p75 / pa.p25 AS ty_so FROM pa JOIN gold.dim_loai_hang l USING (loai_hang_key))
SELECT COALESCE(nhom_hang, 'TẤT CẢ') AS nhom_cap_1, COUNT(*) AS so_cap,
       ROUND((percentile_cont(0.25) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_p25_cac_cap,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_trung_vi,
       ROUND((percentile_cont(0.75) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_p75_cac_cap,
       ROUND(MAX(ty_so)::numeric, 1) AS ty_so_max
FROM x GROUP BY ROLLUP (nhom_hang) ORDER BY (nhom_hang IS NULL), nhom_hang;

-- #T4.3 (b) tổng hợp theo nhóm hàng cấp 1: trung vị của tỷ số P75/P25 các sản phẩm đủ điều kiện (mọi sản phẩm, không cần loại hàng)
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT f.product_key, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE f.product_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pr AS (
  SELECT product_key, COUNT(*) AS n, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75
  FROM d GROUP BY 1 HAVING COUNT(*) >= 10),
x AS (SELECT v.nhom_cap_1, pr.p75 / pr.p25 AS ty_so FROM pr JOIN gold.v_tra_cuu_gia v USING (product_key))
SELECT COALESCE(nhom_cap_1, 'TẤT CẢ') AS nhom_cap_1, COUNT(*) AS so_san_pham,
       ROUND((percentile_cont(0.25) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_p25_cac_sp,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_trung_vi,
       ROUND((percentile_cont(0.75) WITHIN GROUP (ORDER BY ty_so))::numeric, 2) AS ty_so_p75_cac_sp,
       ROUND(MAX(ty_so)::numeric, 1) AS ty_so_max
FROM x GROUP BY ROLLUP (nhom_cap_1) ORDER BY (nhom_cap_1 IS NULL), nhom_cap_1;

-- #T4.4 so (a) với (b) trong CÙNG cặp (loại hàng, đơn vị gốc): chỉ các cặp đủ điều kiện (a) có >= 2 sản phẩm đủ điều kiện (b)
-- ty_le = tỷ số P75/P25 của cặp chia trung vị tỷ số P75/P25 của các sản phẩm trong cặp. Lớn hơn 1: phần phân tán do trộn nhiều sản phẩm và hãng trong một loại hàng
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT f.product_key, p.loai_hang_key, f.base_unit, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pa AS (
  SELECT loai_hang_key, base_unit, COUNT(*) AS n, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75
  FROM d GROUP BY 1, 2 HAVING COUNT(*) >= 10),
pr AS (
  SELECT loai_hang_key, base_unit, product_key, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75
  FROM d GROUP BY 1, 2, 3 HAVING COUNT(*) >= 10),
pb AS (
  SELECT loai_hang_key, base_unit, COUNT(*) AS so_sp, percentile_cont(0.5) WITHIN GROUP (ORDER BY p75 / p25) AS b_trung_vi
  FROM pr GROUP BY 1, 2 HAVING COUNT(*) >= 2),
x AS (SELECT COALESCE((SELECT MIN(g.nhom_cap_1) FROM gold.dim_nhom_hang g WHERE g.nhom_cap_2 = l.nhom_hang), l.nhom_hang) AS nhom_hang, pa.p75 / pa.p25 AS a_ty_so, pb.b_trung_vi, (pa.p75 / pa.p25) / pb.b_trung_vi AS ty_le FROM pa JOIN pb USING (loai_hang_key, base_unit) JOIN gold.dim_loai_hang l USING (loai_hang_key))
SELECT COALESCE(nhom_hang, 'TẤT CẢ') AS nhom_cap_1, COUNT(*) AS so_cap,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY a_ty_so))::numeric, 2) AS a_ty_so_trung_vi,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY b_trung_vi))::numeric, 2) AS b_ty_so_trung_vi_trong_cap,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_le))::numeric, 2) AS ty_le_a_chia_b_trung_vi,
       COUNT(*) FILTER (WHERE ty_le > 1) AS so_cap_a_lon_hon_b
FROM x GROUP BY ROLLUP (nhom_hang) ORDER BY (nhom_hang IS NULL), nhom_hang;

-- ===== T5. Chênh giá theo nhóm nước sản xuất (36 tháng, dòng sạch, trong cặp loại hàng x đơn vị gốc)
-- Cặp đủ điều kiện: >= 2 nhóm nước (khác 'Chưa xác định') mà mỗi nhóm có >= 3 dòng sạch. Trung vị cả cặp = trung vị MỌI dòng sạch của cặp (kể cả nhóm Chưa xác định và nhóm < 3 dòng).
-- Tỷ số = trung vị nhóm / trung vị cả cặp. Quan sát, không phải nhân quả. nhom_nuoc_sx không phải phân nhóm theo TT 57/2025.
-- #T5.1 số cặp và số bị loại
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT p.loai_hang_key, f.base_unit, o.nhom_nuoc_sx, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) JOIN gold.dim_xuat_xu o USING (origin_key) CROSS JOIN moc
  WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pa AS (SELECT loai_hang_key, base_unit, COUNT(*) AS n, COUNT(*) FILTER (WHERE nhom_nuoc_sx = 'Chưa xác định') AS n_chua_xd FROM d GROUP BY 1, 2),
ng AS (SELECT loai_hang_key, base_unit, nhom_nuoc_sx, COUNT(*) AS n FROM d WHERE nhom_nuoc_sx <> 'Chưa xác định' GROUP BY 1, 2, 3 HAVING COUNT(*) >= 3),
q AS (SELECT loai_hang_key, base_unit, COUNT(*) AS so_nhom FROM ng GROUP BY 1, 2)
SELECT (SELECT COUNT(*) FROM pa) AS cap_co_dong_sach_36t,
       (SELECT COUNT(*) FROM pa WHERE n > n_chua_xd) AS cap_co_it_nhat_mot_dong_co_nuoc,
       (SELECT COUNT(*) FROM q) AS cap_co_it_nhat_1_nhom_du_3_dong,
       (SELECT COUNT(*) FROM q WHERE so_nhom >= 2) AS cap_du_dieu_kien,
       (SELECT COUNT(*) FROM pa) - (SELECT COUNT(*) FROM q WHERE so_nhom >= 2) AS cap_bi_loai,
       ROUND((100.0 * (SELECT SUM(n_chua_xd) FROM pa) / (SELECT SUM(n) FROM pa))::numeric, 2) AS pct_dong_sach_chua_xac_dinh_nuoc;

-- #T5.2 tổng hợp theo nhóm nước: trung vị tỷ số nhóm / cặp và số cặp
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT p.loai_hang_key, f.base_unit, o.nhom_nuoc_sx, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) JOIN gold.dim_xuat_xu o USING (origin_key) CROSS JOIN moc
  WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
pm AS (SELECT loai_hang_key, base_unit, percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS med_cap FROM d GROUP BY 1, 2),
ng AS (
  SELECT loai_hang_key, base_unit, nhom_nuoc_sx, COUNT(*) AS n, percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS med_nhom
  FROM d WHERE nhom_nuoc_sx <> 'Chưa xác định' GROUP BY 1, 2, 3 HAVING COUNT(*) >= 3),
ok AS (SELECT loai_hang_key, base_unit FROM ng GROUP BY 1, 2 HAVING COUNT(*) >= 2),
x AS (SELECT ng.nhom_nuoc_sx, ng.med_nhom / pm.med_cap AS ty_so FROM ng JOIN ok USING (loai_hang_key, base_unit) JOIN pm USING (loai_hang_key, base_unit))
SELECT nhom_nuoc_sx, COUNT(*) AS so_cap,
       ROUND((percentile_cont(0.25) WITHIN GROUP (ORDER BY ty_so))::numeric, 3) AS ty_so_p25,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so))::numeric, 3) AS ty_so_trung_vi,
       ROUND((percentile_cont(0.75) WITHIN GROUP (ORDER BY ty_so))::numeric, 3) AS ty_so_p75,
       COUNT(*) FILTER (WHERE ty_so > 1) AS so_cap_nhom_dat_hon_cap,
       COUNT(*) FILTER (WHERE ty_so < 1) AS so_cap_nhom_re_hon_cap
FROM x GROUP BY nhom_nuoc_sx ORDER BY so_cap DESC;

-- ===== T6. Giá theo số lượng mua (36 tháng, dòng sạch, trong từng sản phẩm)
-- Sản phẩm đủ điều kiện: >= 10 dòng sạch có so_luong > 0 và so_luong có >= 3 giá trị khác nhau. Hệ số = Spearman giữa so_luong và gia_don_vi_goc (hạng trung bình khi trùng).
-- Hệ số NULL (giá hoặc số lượng hằng) bị bỏ và đếm riêng. Kiểm độc lập bằng pandas: reports/tong_quan/kiem_t6.py
-- #T6.1 số sản phẩm đủ điều kiện, số bị loại và tổng hợp hệ số
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT f.product_key, f.so_luong::double precision AS q, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE f.product_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND f.so_luong > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
ps AS (SELECT product_key, COUNT(*) AS n, COUNT(DISTINCT q) AS nq FROM d GROUP BY 1),
ok AS (SELECT product_key FROM ps WHERE n >= 10 AND nq >= 3),
rk AS (
  SELECT d.product_key,
         RANK() OVER (PARTITION BY d.product_key ORDER BY d.q) + (COUNT(*) OVER (PARTITION BY d.product_key, d.q) - 1) / 2.0 AS rq,
         RANK() OVER (PARTITION BY d.product_key ORDER BY d.gia) + (COUNT(*) OVER (PARTITION BY d.product_key, d.gia) - 1) / 2.0 AS rg
  FROM d JOIN ok USING (product_key)),
rho AS (SELECT product_key, corr(rq, rg) AS r FROM rk GROUP BY 1)
SELECT (SELECT COUNT(*) FROM ps) AS san_pham_co_dong_sach_36t,
       (SELECT COUNT(*) FROM ps WHERE n < 10) AS bi_loai_duoi_10_dong,
       (SELECT COUNT(*) FROM ps WHERE n >= 10 AND nq < 3) AS bi_loai_so_luong_duoi_3_gia_tri,
       (SELECT COUNT(*) FROM ok) AS du_dieu_kien,
       COUNT(*) FILTER (WHERE r IS NULL) AS he_so_null_bo_di,
       COUNT(r) AS so_san_pham_co_he_so,
       ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY r))::numeric, 4) AS he_so_trung_vi,
       ROUND((100.0 * COUNT(*) FILTER (WHERE r <= -0.3) / NULLIF(COUNT(r), 0))::numeric, 2) AS ty_le_he_so_nho_hon_bang_am_0_3_pct,
       ROUND((100.0 * COUNT(*) FILTER (WHERE r >= 0.3) / NULLIF(COUNT(r), 0))::numeric, 2) AS ty_le_he_so_lon_hon_bang_0_3_pct,
       COUNT(*) FILTER (WHERE r <= -0.3) AS so_sp_am, COUNT(*) FILTER (WHERE r >= 0.3) AS so_sp_duong
FROM rho;

-- #T6.2 theo nhóm hàng cấp 1 của sản phẩm (v_tra_cuu_gia.nhom_cap_1)
WITH moc AS (SELECT MAX(d.ngay) AS m FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key)),
d AS (
  SELECT f.product_key, f.so_luong::double precision AS q, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE f.product_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.gia_don_vi_goc > 0 AND f.so_luong > 0 AND t.ngay >= moc.m - INTERVAL '36 months'),
ps AS (SELECT product_key, COUNT(*) AS n, COUNT(DISTINCT q) AS nq FROM d GROUP BY 1),
ok AS (SELECT product_key FROM ps WHERE n >= 10 AND nq >= 3),
rk AS (
  SELECT d.product_key,
         RANK() OVER (PARTITION BY d.product_key ORDER BY d.q) + (COUNT(*) OVER (PARTITION BY d.product_key, d.q) - 1) / 2.0 AS rq,
         RANK() OVER (PARTITION BY d.product_key ORDER BY d.gia) + (COUNT(*) OVER (PARTITION BY d.product_key, d.gia) - 1) / 2.0 AS rg
  FROM d JOIN ok USING (product_key)),
rho AS (SELECT product_key, corr(rq, rg) AS r FROM rk GROUP BY 1),
x AS (SELECT v.nhom_cap_1, rho.r FROM rho JOIN gold.v_tra_cuu_gia v USING (product_key) WHERE rho.r IS NOT NULL)
SELECT nhom_cap_1, COUNT(*) AS so_san_pham, ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY r))::numeric, 4) AS he_so_trung_vi,
       ROUND((100.0 * COUNT(*) FILTER (WHERE r <= -0.3) / COUNT(*))::numeric, 2) AS ty_le_nho_hon_bang_am_0_3_pct,
       ROUND((100.0 * COUNT(*) FILTER (WHERE r >= 0.3) / COUNT(*))::numeric, 2) AS ty_le_lon_hon_bang_0_3_pct
FROM x GROUP BY nhom_cap_1 ORDER BY so_san_pham DESC;

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 12b: T1: số lần trúng và đơn vị mua theo từng tháng đăng kết quả

SELECT d.nam_thang AS k_thang, COUNT(*) AS lan_trung, COUNT(DISTINCT f.buyer_key) FILTER (WHERE f.buyer_key <> -1) AS don_vi_mua
FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian d USING (date_key) GROUP BY d.nam_thang ORDER BY 1;

-- @khoi 12f: T3: số nhà thầu, top 5 và HHI theo số lần trúng, nhóm cấp 2, 36 tháng (HHI chỉ nhóm có từ 30 lần trúng và 30 dòng sạch)

WITH /*MOC*/ r AS (
  SELECT g.nhom_cap_2, f.contractor_key, (f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0) AS sach
  FROM gold.fact_trung_thau f JOIN gold.dim_nhom_hang g USING (group_key) JOIN gold.dim_thoi_gian d USING (date_key) CROSS JOIN moc
  WHERE d.ngay >= moc.ngay_moc - INTERVAL '36 months' AND f.contractor_key <> -1),
c AS (SELECT nhom_cap_2, contractor_key, COUNT(*) AS n FROM r GROUP BY 1, 2),
tot AS (SELECT nhom_cap_2, SUM(n) AS tn, COUNT(*) AS so_nt FROM c GROUP BY 1),
ds AS (SELECT nhom_cap_2, COUNT(*) FILTER (WHERE sach) AS ns FROM r GROUP BY 1),
rk AS (SELECT c.*, ROW_NUMBER() OVER (PARTITION BY nhom_cap_2 ORDER BY n DESC, contractor_key) AS rn FROM c)
SELECT t.nhom_cap_2 AS k_nhom, t.so_nt AS nha_thau_36t, SUM(rk.n) FILTER (WHERE rk.rn <= 5)::double precision / t.tn AS top5_lan_trung,
       CASE WHEN t.tn >= 30 AND s.ns >= 30 THEN SUM(POWER(100.0 * rk.n / t.tn, 2)) END AS hhi_lan_trung
FROM tot t JOIN ds s USING (nhom_cap_2) JOIN rk USING (nhom_cap_2) GROUP BY t.nhom_cap_2, t.tn, t.so_nt, s.ns ORDER BY 1;

-- @khoi 12g: T4: trung vị P75/P25 theo nhóm cấp 1, theo cặp (loại hàng, đơn vị gốc) và theo sản phẩm, 36 tháng, từ 10 dòng sạch

WITH /*MOC*/ d AS (
  SELECT f.product_key, p.loai_hang_key, f.base_unit, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) CROSS JOIN moc
  WHERE f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
pa AS (SELECT loai_hang_key, base_unit, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75 FROM d WHERE loai_hang_key <> -1 GROUP BY 1, 2 HAVING COUNT(*) >= 10),
a AS (SELECT COALESCE((SELECT MIN(g.nhom_cap_1) FROM gold.dim_nhom_hang g WHERE g.nhom_cap_2 = l.nhom_hang), l.nhom_hang) AS nhom, pa.p75 / pa.p25 AS ty_so FROM pa JOIN gold.dim_loai_hang l USING (loai_hang_key)),
pr AS (SELECT product_key, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75 FROM d WHERE product_key <> -1 GROUP BY 1 HAVING COUNT(*) >= 10),
b AS (SELECT v.nhom_cap_1 AS nhom, pr.p75 / pr.p25 AS ty_so FROM pr JOIN gold.v_tra_cuu_gia v USING (product_key)),
ka AS (SELECT nhom, COUNT(*) AS so_cap, percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so) AS r FROM a GROUP BY nhom),
kb AS (SELECT nhom, COUNT(*) AS so_sp, percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so) AS r FROM b GROUP BY nhom)
SELECT COALESCE(ka.nhom, kb.nhom) AS k_nhom1, ka.so_cap AS so_cap, ka.r AS ty_so_cap, kb.so_sp AS so_sp, kb.r AS ty_so_sp
FROM ka FULL JOIN kb ON ka.nhom = kb.nhom ORDER BY 1;

-- @khoi 12h: T5: trung vị tỷ số (trung vị nhóm nước / trung vị cả cặp) và số cặp, 36 tháng, nhóm từ 3 dòng sạch, cặp có từ 2 nhóm nước

WITH /*MOC*/ d AS (
  SELECT p.loai_hang_key, f.base_unit, o.nhom_nuoc_sx, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_thoi_gian t USING (date_key) JOIN gold.dim_xuat_xu o USING (origin_key) CROSS JOIN moc
  WHERE p.loai_hang_key <> -1 AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
pm AS (SELECT loai_hang_key, base_unit, percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS med_cap FROM d GROUP BY 1, 2),
ng AS (SELECT loai_hang_key, base_unit, nhom_nuoc_sx, percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS med_nhom FROM d WHERE nhom_nuoc_sx <> 'Chưa xác định' GROUP BY 1, 2, 3 HAVING COUNT(*) >= 3),
ok AS (SELECT loai_hang_key, base_unit FROM ng GROUP BY 1, 2 HAVING COUNT(*) >= 2),
x AS (SELECT ng.nhom_nuoc_sx, ng.med_nhom / pm.med_cap AS ty_so FROM ng JOIN ok USING (loai_hang_key, base_unit) JOIN pm USING (loai_hang_key, base_unit))
SELECT nhom_nuoc_sx AS k_nuoc, COUNT(*) AS so_cap, percentile_cont(0.5) WITHIN GROUP (ORDER BY ty_so) AS ty_so FROM x GROUP BY nhom_nuoc_sx ORDER BY 1;
