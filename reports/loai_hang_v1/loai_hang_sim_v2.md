# Mô phỏng bộ luật HỌ HÀNG + TRỤC (chỉ đọc, không ghi Gold)

Bộ luật: 67 họ, 25 trục; sinh 154 loại hàng (họ × giá trị trục) có sản phẩm. Phân loại theo TÊN HIỂN THỊ (đã làm sạch), không theo tên gốc nhiều nhất.
- Sản phẩm identified: 212,088; dòng identified: 669,471; dòng sạch: 472,424.
- SAU: gán loại hàng 24,497 sản phẩm (11.55%), 120,070 dòng identified (17.94%), 98,965 dòng sạch (20.95%).
- TRƯỚC (bản nháp, chỉ gán khi khớp đơn vị gốc): 16,622 sản phẩm, 95,424 dòng identified (14.25%), 81,226 dòng sạch. Khớp tên khác đơn vị (nháp không gán): 14,429 sản phẩm, 63,213 dòng.
- Chênh độ phủ dòng identified: +3.68 điểm phần trăm (điều kiện dừng: giảm quá 3 điểm).
- Sản phẩm gán sau: từ bản nháp 13,469/16,622; từ nhóm 'khớp tên khác đơn vị' (quyết định 4): 10,106/14,429; mới hẳn: 922.
- Sản phẩm của bản nháp so với luật mới (qua crosswalk): giu_nguyen 12,845; thanh_khong_gan:thieu_truc 3,032; doi_loai_hang 624; thanh_khong_gan:khong_khop_ho 88; thanh_khong_gan:mau_thuan_truc 16; thanh_khong_gan:phu_kien 9; thanh_khong_gan:nhieu_ho 8
- Lý do không gán (số sản phẩm / dòng): khong_khop_ho 152,651/429,849; gan 24,497/120,070; thieu_truc 20,821/95,163; phu_kien 13,952/24,056; mau_thuan_truc 126/286; nhieu_ho 15/19

## 3 cặp sai của mẫu v1

| stt | tên sản phẩm | trước | sau |
|---|---|---|---|
| 22 | Nước cất 1 lần | DD-NUOCCAT | NUOCCAT.1 |
| 29 | Test xét nghiệm nhanh kháng nguyên kháng Dengue | TN-SXH | TN-DENGUE.KHANG_NGUYEN |
| 56 | Nắp ống PCR 0.1mL | PCR-ONG-01 | không gán (phu_kien) |

## Kiểm tra đồng nhất giá (review_queue)

- 311 cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch (mọi thời gian trong Silver). Tỷ số P75/P25: trung vị 1.66, P90 3.64, P95 7.44.
- Ngưỡng đề xuất = max(rào Tukey trên thang log = P75·(P75/P25)^1,5 của phân bố tỷ số = 5.62; 5) = 5.62. Lý do: tỷ số của mọi cặp tuân theo phân bố lệch phải; rào Tukey chỉ bắt các cặp nằm ngoài vùng bình thường của CHÍNH bộ luật, không cần đoán ngưỡng; sàn 5 để không đưa vào hàng đợi các cặp chỉ hơi rộng.
- 22 cặp vào review_queue.csv (kèm 5 tên ở hai đầu theo trung vị giá của từng sản phẩm). Top 10:
  - MASK.THO_OXY [bộ] n=34 P25=7,714 P75=1,008,000 tỷ số 130.7
  - PHIM-XQ [cái] n=49 P25=26,400 P75=1,880,000 tỷ số 71.2
  - DIEN-CHAM [máy] n=22 P25=1,612,500 P75=93,550,000 tỷ số 58.0
  - HH.RUA [ml] n=648 P25=762 P75=40,000 tỷ số 52.5
  - DAY-NOI-BTD [bộ] n=16 P25=3,912 P75=199,000 tỷ số 50.9
  - NM.D [hộp] n=11 P25=133,492 P75=3,920,700 tỷ số 29.4
  - LAM-KINH [cái] n=262 P25=260 P75=5,806 tỷ số 22.3
  - HH.PHA_LOANG [ml] n=614 P25=144 P75=2,752 tỷ số 19.1
  - SH.HBA1C.THUOC_THU [ml] n=318 P25=7,476 P75=87,191 tỷ số 11.7
  - SH.HBA1C.HIEU_CHUAN [ml] n=311 P25=219,000 P75=2,150,000 tỷ số 9.8

- display_name_review.csv: 265 sản phẩm có tên hiển thị mới không chung từ chính nào với tên cũ (chưa tự sửa).
