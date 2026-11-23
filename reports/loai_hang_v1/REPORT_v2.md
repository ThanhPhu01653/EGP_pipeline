# Loại hàng v2: họ hàng + trục thuộc tính, vào Gold (23/11/2026)

Trạng thái: **đã viết, mô phỏng chỉ đọc, `gold_load.py --sample 24` đạt 42/42 điều kiện (không đổi tên sang `gold`), 317 test OK. chưa nạp lại Gold đầy đủ** (chủ dự án chạy trên Windows; `gold` hiện có là lượt 23/11 15:25 trên Silver mới, 22/22, fact 1.030.452 dòng, nhưng bằng mã trước lớp loại hàng). Mọi nhãn đúng/sai do trợ lý AI chấm đều chưa được chủ dự án duyệt.

Đầu vào: Silver run `20261123_125221_299319` (1.030.452 dòng; dữ liệu đến 22/11/2026). Không sửa Silver.

## 1. Bộ luật mới
- 126 luật nháp (`loai_hang_rules_draft.csv`, giữ nguyên làm lịch sử) → **67 họ hàng, 25 trục (23 họ có trục), 99 giá trị trục, 207 loại hàng có thể sinh ra; 154 loại hàng có ≥ 1 sản phẩm**. Mỗi luật nháp có một dòng trong `crosswalk_draft_to_new.csv` (126/126).
- Cấu hình: `config/loai_hang_rules.csv` (họ), `config/loai_hang_truc.csv` (trục, giá trị, mẫu nhận diện), `config/loai_hang_phu_kien.csv` (danh từ phụ kiện). Bộ máy dùng chung: `src/loai_hang.py` (gold_load, `check_quotes.py` và test cùng import; không chép code). Sinh một lần bằng `convert_draft_to_families.py`; sau đó sửa trực tiếp ở config.
- Quyết định 2 (calibrator/control): họ `SH` (thuốc thử, hiệu chuẩn, kiểm chuẩn, rửa, pha loãng theo chất phân tích đã có luật thuốc thử) và họ `SH-DTS` (đa thông số / không nêu chất); chất khác (Free T4...) không gán.
- Quyết định 4: loại hàng không chứa đơn vị gốc; mọi thống kê tính theo (loại hàng, đơn vị gốc).

## 2. Độ phủ trước/sau (dòng identified = 669.471)
| | Sản phẩm | Dòng identified | Dòng sạch |
|---|---:|---:|---:|
| Bản nháp (khớp tên **và** đơn vị) | 16.622 | 95.424 (14,25%) | 81.226 |
| **v2 (họ + trục, mọi đơn vị)** | **24.497 (11,55%)** | **120.070 (17,94%)** | 98.965 |

- Chênh so với mốc 14,25%: **+3,68 điểm** (điều kiện dừng "giảm quá 3 điểm" không xảy ra).
- Cần đọc kèm: nháp còn 14.429 sản phẩm / 63.213 dòng khớp tên khác đơn vị (nay được gán theo quyết định 4). Nếu cộng cả nhóm đó vào "trước" (158.637 dòng, 23,7%) thì v2 thấp hơn 5,8 điểm. Phần giảm này chủ yếu do **thiếu trục** (20.821 sản phẩm / 95.163 dòng khớp họ nhưng không nhận ra đủ giá trị trục, ví dụ "Bơm tiêm" không ghi cỡ, "Nước cất" không ghi số lần): đúng ý "khi không chắc thì không gộp".
- Sản phẩm của bản nháp so với luật mới: giữ nguyên loại hàng 12.845; đổi loại 624; thành không gán 3.153 (thiếu trục 3.032, không khớp họ 88, mâu thuẫn trục 16, phụ kiện 9, nhiều họ 8). Sản phẩm gán thêm: 10.106 từ nhóm khác đơn vị, 922 mới hẳn.
- Không gán theo lý do (toàn bộ 212.062 sản phẩm có tên): không khớp họ 152.651; thiếu trục 20.821; phụ kiện 13.952; mâu thuẫn trục 126; nhiều họ cùng ưu tiên 15.

## 3. Ba cặp sai của mẫu v1
| stt | Sản phẩm | Trước | Sau |
|---|---|---|---|
| 22 | Nước cất 1 lần | `DD-NUOCCAT` (luật "2 lần") | `NUOCCAT.1` |
| 29 | Test nhanh kháng nguyên Dengue | `TN-SXH` (gộp NS1 với IgG/IgM) | `TN-DENGUE.KHANG_NGUYEN` (kháng thể ra `.KHANG_THE`; không nêu mục tiêu: không gán) |
| 56 | Nắp ống PCR 0.1 mL | `PCR-ONG-01` | không gán (`phu_kien`) |

Độ chính xác v1: 57/60 = 95,0% (Wilson 86,3–98,3%) trong `accuracy_result.md`.

## 4. Hàng đợi soát độ đồng nhất giá (`review_queue.csv`, 22 cặp)
- 311 cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch. Tỷ số P75/P25: trung vị 1,66; P90 3,64; P95 7,44.
- Ngưỡng = max(rào Tukey trên thang log = 5,62; 5). Lý do chọn: ngưỡng lấy từ chính phân bố tỷ số nên bắt cặp nằm ngoài vùng bình thường của bộ luật; sàn 5 để không đưa vào cặp chỉ hơi rộng.
- Đáng soát nhất: `MASK.THO_OXY` (130,7), `PHIM-XQ` (71,2; lẫn "Đèn đọc phim"), `DIEN-CHAM` (58,0), `HH.RUA` (52,5), `DAY-NOI-BTD` (50,9), `NM.D` (29,4), `LAM-KINH` (22,3), `HH.PHA_LOANG` (19,1), `SH.HBA1C.*` (11,7 và 9,8). Mỗi dòng kèm 5 tên ở đầu giá thấp và 5 tên ở đầu giá cao. Chưa sửa các luật này.

## 5. Mẫu soát mới và tên hiển thị
- `sample_to_review_v2.csv`: 20 cặp ngẫu nhiên (seed 20261124, 20 loại hàng khác nhau, không trùng mẫu v1), cột `dung_sai` trống.
- `display_name_review.csv`: 265 sản phẩm có tên hiển thị mới không chung từ chính nào với tên cũ (ví dụ "Airway các số" → "Canuyn mayo"; "Test nhanh chẩn đoán viêm gan B" → "Test HBsAg"). Chưa tự sửa.
- 26 sản phẩm không có tên gốc nào nên `ten_hien_thi` NULL.

## 6. Gold
- Schema: `dim_loai_hang` (`loai_hang_key`, `ma_loai_hang`, `ten_loai_hang`, `nhom_hang`, `it_du_lieu`), `dim_san_pham` (+`ten_hien_thi`, `loai_hang_key` (-1 = không gán), `ma_loai_hang`, `ti_le_model_nhieu_ma`), `dim_hang` (`ten_hien_thi` = ghi đè tay > luật tự động; +`ten_goc_pho_bien`), `dim_xuat_xu` (+`nhom_nuoc_sx`, nhãn "Nhóm nước sản xuất (tham khảo)").
- View: `v_tra_cuu_loai_hang`, `v_gia_theo_nhom_nuoc` (`sql/gold/03_loai_hang.sql`; cửa sổ 12/24/36 tháng theo ngày mốc dữ liệu), `v_tra_cuu_gia` (+`ma_loai_hang`, `ten_loai_hang`, `ten_hien_thi`, `du_dieu_kien_so_gia`).
- Chạy mẫu `--sample 24` (126.381 dòng): 42/42 điều kiện đạt (gồm 11 điều kiện mới); 143 loại hàng có sản phẩm; 229 dòng thống kê (loại hàng, đơn vị gốc); 448 dòng theo nhóm nước. Log `logs/gold_sample24_loai_hang.txt`, `reports/gold_load/reconcile_20261123_163914_sample.json`.

## 7. Công cụ rà danh mục: `reports/tra_danh_muc/check_quotes.py`
Chạy thử trên `vidu.xlsx` với bản xuất thống kê dựng từ bảng làm việc (`stats_from_work.py`, cùng quy tắc với SQL Gold; thay bằng Gold thật sau khi nạp) → `vidu_ket_qua.xlsx`:

| Nhãn | v2 | Bản nháp (`vidu_compare.md`) |
|---|---:|---:|
| Trong mức phổ biến (P25–P75) | 17 | 19 |
| Cao hơn / Thấp hơn mức phổ biến | 24 / 3 | 22 (ngoài P25–P75) |
| Nghi sai số hoặc sai đơn vị | 1 (`Máy điện châm`) | 0 |
| Chưa đủ dữ liệu | 2 | 8 |
| Khác đơn vị gốc: chỉ liệt kê | 3 | 1 |

- Cholesterol 7.000 đ/ml: trung vị 5.270, +32,8%, trong mức phổ biến (như nháp).
- "Chưa đủ dữ liệu" giảm 8 → 2 vì cửa sổ mở rộng 24/36 tháng khi dưới 3 dòng (ghi ở cột `cua_so_thang`). "Máy điện châm" 1,5 triệu so với trung vị 123,9 triệu bị gắn "nghi sai số": loại hàng này nằm trong `review_queue` (tỷ số 58).
- Calib / Control: nay là loại "đa thông số" (229 và 355 dòng sạch thay cho 4.771 và 3.437 của loại gộp mọi chất).

## 8. Việc chủ dự án cần làm
1. Nạp LẠI Gold đầy đủ bằng mã mới: `python src\gold_load.py --memory-limit 4GB --threads 4` (kỳ vọng `passed_swapped`, fact 1.030.452 dòng, 42 điều kiện + các điều kiện số kỳ vọng nếu có).
2. Soát `sample_to_review_v2.csv` (20 cặp), `review_queue.csv` (22 cặp), `display_name_review.csv` (265 sản phẩm).
3. Duyệt `config/loai_hang_rules.csv` (cột `duyet`), `config/manufacturer_display_overrides.csv` (22 tên tự động chưa soát tay).

## Giới hạn đã biết
- Thuốc thử cho hệ máy ĐÓNG (chỉ chạy trên máy của một hãng, ví dụ Roche cobas) và hệ máy MỞ có giá khác nhau nhiều; loại hàng chưa tách theo hệ máy, nên khoảng P25–P75 của hóa chất xét nghiệm rộng hơn vật tư.
- Bộ luật tìm theo tên; sản phẩm không nêu đủ thuộc tính không được gán (đổi lại: ít gộp nhầm).
- Nhóm nước sản xuất chỉ để tham khảo, KHÔNG phải phân nhóm theo Thông tư 57/2025.
- Quy đổi giá báo: thành tiền / khối lượng; số thuần nhỏ hơn 1.000.000 coi là nghìn đồng (cột `ghi_chu_gia` ghi cách quy đổi từng dòng).
