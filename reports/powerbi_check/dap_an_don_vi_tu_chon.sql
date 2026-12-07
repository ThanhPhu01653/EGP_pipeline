-- Đáp án kiểm quy tắc đơn vị tự chọn (v5 phần B): loại hàng GT.KHAM (Găng tay khám không tiệt trùng) có nhiều đơn vị gốc.
-- Quy tắc: đơn vị tính giá = đơn vị gốc có nhiều dòng sạch nhất trong 36 tháng đến ngày mốc (hòa thì theo thứ tự chữ);
-- giá tính trong đúng đơn vị đó, cửa sổ 12 tháng, dưới 3 dòng thì 24 rồi 36 tháng. CHỈ ĐỌC trên gold.
WITH moc AS (SELECT MAX(t.ngay) ngay_moc FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key),
d AS (
 SELECT f.base_unit, f.buyer_key, f.contractor_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision gia
 FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key=p.loai_hang_key
 JOIN gold.dim_thoi_gian t ON t.date_key=f.date_key CROSS JOIN moc
 WHERE l.ma_loai_hang='GT.KHAM' AND f.price_flag='none' AND f.gia_don_vi_goc>0 AND f.base_unit IS NOT NULL AND length(f.base_unit)>0),
d36 AS (SELECT * FROM d WHERE ngay >= ngay_moc - INTERVAL '36 months'),
dem AS (SELECT base_unit, COUNT(*) n36 FROM d36 GROUP BY 1),
chon AS (SELECT base_unit FROM dem ORDER BY n36 DESC, base_unit ASC LIMIT 1),
c AS (SELECT base_unit, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') n12, COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') n24 FROM d WHERE base_unit=(SELECT base_unit FROM chon) GROUP BY 1),
w AS (SELECT *, CASE WHEN n12>=3 THEN 12 WHEN n24>=3 THEN 24 ELSE 36 END cs FROM c)
SELECT 'don_vi' loai, base_unit::text a, n36::text b, NULL c, NULL d, NULL e, NULL f, NULL g FROM dem
UNION ALL
SELECT 'chon', w.base_unit, w.cs::text, COUNT(*)::text, COUNT(DISTINCT d.buyer_key) FILTER (WHERE d.buyer_key<>-1)::text,
  round((percentile_cont(0.25) WITHIN GROUP (ORDER BY gia))::numeric,2)::text, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY gia))::numeric,2)::text, round((percentile_cont(0.75) WITHIN GROUP (ORDER BY gia))::numeric,2)::text
FROM w JOIN d ON d.base_unit=w.base_unit AND (w.cs=36 OR (w.cs=24 AND d.ngay>=d.ngay_moc-INTERVAL '24 months') OR (w.cs=12 AND d.ngay>=d.ngay_moc-INTERVAL '12 months'))
GROUP BY w.base_unit, w.cs
ORDER BY 1, 3 DESC;

-- ====================================================================
-- Các khối `@khoi` dưới đây do powerbi/tools/kiem_dap_an.py chạy (đáp án tính lúc kiểm, không có số chép tay).
-- Cột k_* là khóa ghép với khối DAX cùng mã. Mỗi câu kết thúc bằng dấu chấm phẩy ở cuối dòng cuối; /*MOC*/ là ngày mốc (định nghĩa trong kiem_dap_an.py).

-- @khoi 11g: GT.KHAM có nhiều đơn vị gốc: đơn vị tự chọn = nhiều dòng sạch nhất trong 36 tháng, giá tính trong đơn vị đó

WITH /*MOC*/ d AS (
  SELECT f.base_unit, f.buyer_key, t.ngay, moc.ngay_moc, f.gia_don_vi_goc::double precision AS gia
  FROM gold.fact_trung_thau f JOIN gold.dim_san_pham p USING (product_key) JOIN gold.dim_loai_hang l ON l.loai_hang_key = p.loai_hang_key
  JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key CROSS JOIN moc
  WHERE l.ma_loai_hang = 'GT.KHAM' AND f.price_flag = 'none' AND f.base_unit IS NOT NULL AND f.base_unit <> '' AND f.gia_don_vi_goc > 0 AND t.ngay >= moc.ngay_moc - INTERVAL '36 months'),
dem AS (SELECT base_unit, COUNT(*) AS n36 FROM d GROUP BY 1),
chon AS (SELECT base_unit FROM dem ORDER BY n36 DESC, base_unit ASC LIMIT 1),
dc AS (SELECT * FROM d WHERE base_unit = (SELECT base_unit FROM chon)),
w AS (SELECT CASE WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '12 months') >= 3 THEN 12 WHEN COUNT(*) FILTER (WHERE ngay >= ngay_moc - INTERVAL '24 months') >= 3 THEN 24 ELSE 36 END AS cs FROM dc),
x AS (SELECT dc.* FROM dc CROSS JOIN w WHERE dc.ngay >= dc.ngay_moc - (w.cs || ' months')::interval)
SELECT (SELECT base_unit FROM chon) AS don_vi, (SELECT COUNT(*) FROM dem) AS n_don_vi, (SELECT cs FROM w) AS cua_so, COUNT(*) AS n_dong,
       COUNT(DISTINCT buyer_key) FILTER (WHERE buyer_key <> -1) AS n_dvm, percentile_cont(0.25) WITHIN GROUP (ORDER BY gia) AS p25, percentile_cont(0.5) WITHIN GROUP (ORDER BY gia) AS trung_vi, percentile_cont(0.75) WITHIN GROUP (ORDER BY gia) AS p75
FROM x;
