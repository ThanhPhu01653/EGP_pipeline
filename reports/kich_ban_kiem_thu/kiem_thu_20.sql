-- Cách B (kiem_thu_20.sql): giá tham khảo theo (loại hàng, đơn vị gốc) của bộ đề, đọc từ gold.v_tra_cuu_loai_hang (đúng cái Power BI nạp).
-- Ánh xạ mặt hàng -> loại hàng do reports/kich_ban_kiem_thu/kiem_thu_20.py tạo bằng bộ máy loại hàng hiện hành (src/loai_hang.py);
-- đơn vị gốc = chuẩn hóa đơn vị của bộ đề bằng src/equipment_normalization/units.py. Chỉ đọc.
-- Trên Windows: chạy file này bằng psql hoặc dán vào ô truy vấn, so với kiem_thu_20_ketqua_sql.txt (kết quả đã chạy ngày 05/12 trên gold hiện hành).
SELECT m.stt, m.ma_loai_hang, m.don_vi_goc,
       t.cua_so_thang, t.so_dong_sach, t.so_san_pham, t.so_don_vi_mua, t.p25, t.trung_vi, t.p75, t.du_lieu_du, t.don_vi_dong_goi, t.khoang_gia_chua_dong_nhat, t.ngay_moc_du_lieu
FROM (VALUES
  (1, 'SH.CHOL.THUOC_THU', 'ml'),
  (2, 'SH.CREA.THUOC_THU', 'ml'),
  (3, 'SH.GLU.THUOC_THU', 'ml'),
  (4, 'SH.AST.THUOC_THU', 'ml'),
  (5, 'SH.TRIG.THUOC_THU', 'ml'),
  (6, 'SH.UREA.THUOC_THU', 'ml'),
  (7, 'SH.HDL.THUOC_THU', 'ml'),
  (8, 'SH-DTS.HIEU_CHUAN.DA_THONG_SO', 'ml'),
  (9, 'GT.KHAM', 'hộp'),
  (10, 'KT.N95', 'cái'),
  (11, 'FALCON', 'cái'),
  (12, 'HH.PHA_LOANG', 'ml'),
  (13, 'HH-RUA.THUONG_XUYEN', 'ml'),
  (14, 'ATCC.ECOLI', 'bộ'),
  (15, 'GIUONG-BN', 'cái'),
  (16, 'TU-DAUGIUONG', 'cái'),
  (17, 'XE-TIEM', 'cái'),
  (18, 'XE-DAY.NAM', 'cái'),
  (19, 'DIEN-CHAM', 'máy'),
  (20, 'BONGDEN-HAL', 'cái')
) AS m(stt, ma_loai_hang, don_vi_goc)
LEFT JOIN gold.v_tra_cuu_loai_hang t ON t.ma_loai_hang = m.ma_loai_hang AND t.don_vi_goc = m.don_vi_goc
ORDER BY m.stt;
