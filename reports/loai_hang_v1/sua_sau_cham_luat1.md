# Việc 2 (task ngày 07/12): luật lệch giá bỏ qua đơn vị bao bì
Silver run của bảng làm việc: 20261206_022532_261903. Ngưỡng 10.0; cách tính trung vị cặp: theo dòng. Đơn vị bao bì bỏ qua (`gold_load.packaging_units()`, 9 đơn vị): bình, bộ, can, chai, gói, hộp, lọ, thùng, túi.

| | sản phẩm | dòng | loại hàng |
|---|---:|---:|---:|
| Trước (luật v7 cũ) | 161 | 1174 | 41 |
| Sau (bỏ qua bao bì) | 123 | 999 | 31 |
| Được giữ lại | 38 | 175 | 17 |

Được giữ lại theo đơn vị gốc: hộp 22, bộ 11, gói 4, lọ 1

Được giữ lại theo loại hàng (đầu bảng): DAY-TRUYENDICH 6, SH-DTS.HIEU_CHUAN.DA_THONG_SO 5, BONG 4, SH.HBA1C.THUOC_THU 4, SH.CRP.THUOC_THU 3, SH.TP.THUOC_THU 3, SH.ALB.THUOC_THU 2, QT-NT.11 2, SH.CRP.KIEM_CHUAN 1, TIP-LOC.200 1, SH.GLU.THUOC_THU 1, LAM-KINH 1, NM.D 1, SH-DTS.KIEM_CHUAN.DA_THONG_SO 1, NM.A 1

## 20 ca đã chấm trong v7_lech_gia_sample_cham.csv (D = loại đúng, S = loại oan, ? = chưa rõ)

| stt | loại hàng | đơn vị | nhãn | sau sửa | kết quả |
|---|---|---|---|---|---|
| 1 | NOI-KHI-QUAN | ống | D | vẫn bị loại | đạt |
| 2 | LAM-KINH | hộp | ? | được giữ | đạt |
| 3 | BT.1 | cái | D | vẫn bị loại | đạt |
| 4 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 5 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 6 | BT.3 | cái | D | vẫn bị loại | đạt |
| 7 | SH.TP.THUOC_THU | hộp | S | được giữ | đạt |
| 8 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 9 | SH.HBA1C.HIEU_CHUAN | ml | S | vẫn bị loại | KHÔNG ĐẠT |
| 10 | KIM-CHICHMAU | cái | ? | vẫn bị loại | đạt |
| 11 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 12 | BT.1 | cái | D | vẫn bị loại | đạt |
| 13 | SH.HBA1C.THUOC_THU | bộ | D | được giữ | KHÔNG ĐẠT |
| 14 | SH-DTS.KIEM_CHUAN.DA_THONG_SO | ml | D | vẫn bị loại | đạt |
| 15 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 16 | SH.ALB.THUOC_THU | hộp | D | được giữ | KHÔNG ĐẠT |
| 17 | SH.CRP.THUOC_THU | hộp | ? | được giữ | đạt |
| 18 | SH.TP.THUOC_THU | hộp | S | được giữ | đạt |
| 19 | NOI-KHI-QUAN | cái | D | vẫn bị loại | đạt |
| 20 | SH-DTS.HIEU_CHUAN.DA_THONG_SO | hộp | ? | được giữ | đạt |

Số ca không đạt: 3
