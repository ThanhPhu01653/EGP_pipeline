# Việc 2: mẫu chấm độc lập (mô tả; số liệu vào REPORT.md ở cuối task)

Mã: `viec2_mau_cham.py` (seed 20261219; chạy 19/12 trên cache dựng từ đúng Gold `20261213_021701` và Silver `20261213_022504_307584`, ngày mốc 11/12/2026, kiểm bằng `scripts/kiem_dong_bang.py`: KHỚP bản kê).

- `bo_de_50.xlsx`: 50 mặt hàng (tên, đơn vị, khối lượng, giá báo, cách tính giá, nhóm thô, cũ/mới, loại hàng tự động, đơn vị gốc). Giá báo 20 mặt hàng cũ khớp `bo_de_20.xlsx` (kiểm trong mã).
- Gán loại hàng tự động bằng `src/loai_hang.py` (tên trước, không ra thì tên + mô tả, cùng cơ chế `kiem_thu_20.py`). 20 mặt hàng cũ: 0/20 khác `kiem_thu_20_ketqua.csv` (`so_sanh_20_gan_tu_dong.csv`: mã loại hàng, đơn vị gốc, cách khớp).
- Mẫu: 100 dòng, 43 mặt hàng (45 trừ hai mặt hàng trùng tên với dòng khác dùng chung mẫu; 5 mặt hàng không có kết quả cách B: stt_vidu 9, 10, 19, 22, 30). Bể = dòng sạch (`price_flag = none`, giá > 0) của (loại hàng, đơn vị gốc) trong cửa sổ hệ thống chọn; số dòng bể đếm lại khớp `gold.v_tra_cuu_loai_hang.so_dong_sach` cho từng mặt hàng. Mỗi mặt hàng 2 dòng, rồi dòng thứ 3 rải vòng tròn qua các tầng (nhóm thô × cũ/mới) đến đủ 100; mỗi `fact_id` xuất hiện một lần; 6 dòng dùng làm ví dụ trong hướng dẫn bị loại khỏi bể.
- Tầng của mẫu: Hóa chất cũ 21, Hóa chất mới 25, Thiết bị cũ 19, Vật tư cũ 25, Vật tư mới 10 (không có thiết bị "mới": cả 6 mặt hàng thiết bị đều cũ). Tổng cũ 65, mới 35.
- `mau_cham_doc_lap_nguoi_1.xlsx` / `_nguoi_2.xlsx`: giống hệt nhau, 100 dòng thứ tự ngẫu nhiên, chỉ mã dòng D001–D100, không giá/loại hàng/nhãn; cột I có danh sách chọn đúng/không/chưa rõ. Quy cách cắt 500 ký tự.
- `khoa_mau.csv`: mã dòng → stt_vidu, mặt hàng, nhóm, cũ/mới, loại hàng, fact_id, source_id. Không gửi cho người chấm.
- `huong_dan_cham.md`: 6 ví dụ (từ mẫu `mau_cham_100_da_cham.csv`), bảng thuật ngữ.
- `tinh_dong_thuan.py`: đã chạy trên nhãn thật của hai người chấm (`da_cham_*.xlsx`) và nhãn thống nhất (`ket_qua_cham/thong_nhat.csv`); kết quả ở REPORT mục 2.

Chưa xác minh: ví dụ trong hướng dẫn mượn nhãn do chủ dự án chấm 13/12; chưa ai đọc thử hướng dẫn với người không chuyên.
