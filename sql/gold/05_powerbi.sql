-- View cho Power BI (task 29/11, mục A1). src/gold_load.py chạy file này SAU 03_loai_hang.sql, TRƯỚC đối chiếu và đổi tên schema,
-- nên view nằm trong gold_staging và đổi tên thành gold cùng schema (view gắn với bảng theo OID: không đặt view ở schema khác trỏ vào gold.*).
-- Mỗi câu lệnh kết thúc bằng ";" ở cuối dòng; không đặt ";" trong chuỗi hay chú thích cuối dòng.
-- Lý do: Power BI Desktop đọc PostgreSQL bằng Npgsql 4.0.17, đổi numeric sang System.Decimal (số nguyên 96 bit chia 10^scale, scale <= 28).
-- Cột numeric(38,15) luôn gửi kèm scale 15, nên giá trị |x| >= 2^96 / 10^15 = 7,92e13 làm Npgsql ném OverflowException và Power BI báo lỗi import.
-- Đã đo 29/11: đúng 3 dòng gia_tri_uoc_tinh (9,2e13; 1,47e14; 1,7e15; cả ba identity_tier = unidentified, price_flag = not_evaluated) -> reports/powerbi_check/REPORT.md.
-- Power BI nạp view này thay cho gold.fact_trung_thau: năm cột numeric(38,15) ép sang double precision (cùng kiểu số thực 64 bit mà kiểu "Decimal number" của Power BI dùng),
-- không làm mất dòng nào; mọi cột khác giữ nguyên.
CREATE VIEW gold_staging.v_fact_trung_thau_pbi AS
SELECT fact_id, source_id, date_key, buyer_key, product_key, manufacturer_id, group_key, origin_key, contractor_key, province_key, nhieu_tinh,
       ma_tbmt, decision_date,
       so_luong::double precision AS so_luong,
       don_gia::double precision AS don_gia,
       gia_tri_uoc_tinh::double precision AS gia_tri_uoc_tinh,
       base_unit, base_factor,
       gia_don_vi_goc::double precision AS gia_don_vi_goc,
       so_luong_goc::double precision AS so_luong_goc,
       identity_tier, price_flag
FROM gold_staging.fact_trung_thau;
