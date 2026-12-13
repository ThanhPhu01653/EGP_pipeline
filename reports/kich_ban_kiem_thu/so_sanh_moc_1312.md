## Kết quả mốc 13/12

Chạy lại ba lệnh ở mục 8 ngày 13/12 sau lượt chốt. Dữ liệu: Silver run `20261213_022504_307584` (1.041.138 dòng); Gold lượt 13/12 (loại hàng v7 có luật bao bì, tên hiển thị v2, nhóm Phụ lục 01 có tên). **Ngày mốc** = `max(published_date)` = `max(ngày)` của fact = **2026-12-11**, cửa sổ 12 tháng từ **2025-12-11** (28/11: 2026-11-28, từ 2025-11-28). Đối chiếu độc lập `kt20_kiem_A.py`: 20/20 mặt hàng khớp, tổng lệch 0; cách B đếm lại từ fact: xem cột `B: đếm lại từ fact` (đều khớp). Mẫu chấm 92 dòng giữ nguyên, không rút mẫu mới (mục cuối).

### So với kết quả 28/11

| Chỉ số | 28/11 | 13/12 |
|---|---:|---:|
| Trả lời theo loại hàng / theo sản phẩm / không | 19 / 0 / 1 | 19 / 0 / 1 |
| Cách A: tổng số dòng cho 20 từ khóa | 9.657 | 9.661 |
| Cách A: dòng khác đơn vị bộ đề | 6.118 (63,4%) | 6.166 (63,8%) |
| Cách A: dòng không sạch (price_flag khác none) | 3.233 | 3.181 |
| Cách A: dòng mang cờ giá thật (price_outlier, suspected_total) | 10 | 11 |
| Cách A: dòng thuộc loại hàng khác / chưa có loại hàng | 1.210 / 6.843 | 1.292 / 6.751 |
| Tỷ số trung vị A/B: mặt hàng đủ hai phía; trung vị; khoảng | 15; 1,60; 0,32 → 8.500 | 15; 1,52; 0,32 → 8.587 |
| Mặt hàng lệch ≥ 10× hoặc ≤ 0,1× | 7/15 | 6/15 |
| Nhãn đối chiếu đổi / không đổi (A so với B) | 15 / 4 | 15 / 4 |

### Từng mặt hàng

| STT | Mặt hàng | A dòng 28/11 → 13/12 | A trung vị 28/11 → 13/12 | B loại hàng | B dòng sạch 28/11 → 13/12 | B trung vị 28/11 → 13/12 | Nhãn B 28/11 → 13/12 |
|---|---|---|---|---|---|---|---|
| 1 | CHOLESTEROL | 2.300 → 2.312 | 992.500 → 1.162.003 | SH.CHOL.THUOC_THU | 161 → 159 | 5.240 → 5.240 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 2 | Creatinine Jaffe | 7 → 7 | 546.000 → 546.000 | SH.CREA.THUOC_THU | 165 → 161 | 4.305 → 4.305 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 3 | Glucose-GOD PAP | 0 → 0 | — → — | SH.GLU.THUOC_THU | 170 → 165 | 3.500 → 3.200 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 4 | GOT(ASAT) IFCC | 0 → 0 | — → — | SH.AST.THUOC_THU | 167 → 163 | 6.500 → 6.300 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 5 | Triglycerides | 329 → 331 | 2.700.000 → 2.711.310 | SH.TRIG.THUOC_THU | 125 → 116 | 10.437 → 10.437 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 6 | Urea-UV | 2 → 1 | 3.795.000 → 3.990.000 | SH.UREA.THUOC_THU | 149 → 143 | 6.800 → 6.800 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 7 | HDL-Direct | 4 → 4 | 4.482.500 → 4.482.500 | SH.HDL.THUOC_THU | 142 → 140 | 44.000 → 44.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 8 | Calib | 1.021 → 1.002 | 1.549.375 → 1.600.000 | SH-DTS.HIEU_CHUAN.DA_THONG_SO | 236 → 509 | 131.100 → 240.000 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 9 | Găng tay không tiệt trùng | 1 → 2 | 987 → 1.218 | GT.KHAM | 4 → 4 | 81.250 → 81.250 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 10 | Khẩu trang N95 | 27 → 26 | 2.375 → 2.438 | KT.N95 | 17 → 17 | 2.500 → 2.500 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 11 | Ống falcon | 61 → 59 | 4.000 → 3.800 | FALCON | 72 → 74 | 2.500 → 2.500 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 12 | Dung dịch pha loãng | 1.326 → 1.323 | 1.275.000 → 1.245.150 | HH.PHA_LOANG | 176 → 163 | 150 → 145 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 13 | Dung dịch rửa | 4.149 → 4.181 | 609.000 → 630.000 | HH-RUA.THUONG_XUYEN | 24 → 25 | 762 → 762 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 14 | Chủng chuẩn Escherichia coli ATCC | 13 → 13 | 940.000 → 940.000 | ATCC.ECOLI | 3 → 3 | 2.950.000 → 2.950.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 15 | Giường bệnh nhân | 101 → 96 | 6.590.000 → 6.875.000 | GIUONG-BN | 45 → 37 | 6.499.500 → 5.150.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 16 | Tủ đầu giường | 81 → 75 | 1.760.000 → 1.782.000 | TU-DAUGIUONG | 25 → 25 | 1.750.000 → 1.750.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 17 | Xe tiêm | 88 → 83 | 3.430.000 → 3.688.000 | XE-TIEM | 37 → 33 | 3.700.000 → 3.900.000 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 18 | Xe đẩy bệnh nhân nằm | 5 → 5 | 7.530.000 → 7.530.000 | XE-DAY.NAM | 5 → 5 | 5.200.000 → 5.200.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 19 | Máy điện châm | 141 → 140 | 1.520.000 → 1.509.950 | DIEN-CHAM | 5 → 4 | 1.850.000 → 1.725.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 20 | Bóng đèn Halogen 12V20W | 1 → 1 | 1.500.000 → 1.500.000 | BONGDEN-HAL | — → — | — → — | Không có dữ liệu theo đơn vị này → Không có dữ liệu theo đơn vị này |

### Mẫu chấm 92 dòng (`mau_cham_100.csv`, giữ nguyên) so với tập dòng dùng để tính giá ở mốc 13/12

`fact_id` đổi sau lượt chạy mới (dòng mới chèn vào), nên khớp dòng mẫu với fact mới bằng khóa tự nhiên (`ma_tbmt`, ngày, đơn giá gốc, tên hàng gốc): 91/92 dòng còn trong fact; 1 dòng không còn (mẫu 28/11 có fact_id 1030017). Một dòng còn nằm trong tập B ở mốc 13/12 khi: cùng loại hàng và đơn vị gốc, `price_flag = none`, giá > 0 và ngày nằm trong cửa sổ B mới của mặt hàng đó (cửa sổ tính từ ngày mốc 2026-12-11).

- Còn cùng loại hàng và đơn vị gốc: 89/92; còn sạch (`none`): 91; còn trong cửa sổ: 85.
- **Còn nằm trong tập dùng để tính giá ở mốc mới: 83/92 dòng (90,2%).** Phần còn lại rời tập vì cửa sổ 12 tháng dịch từ 28/11/2025 sang 11/12/2025, hoặc vì loại hàng/đơn vị/cờ giá đổi.
- Số dòng đã chấm trong `mau_cham_100_da_cham.csv` (có nhãn `dung_hang_tuong_tu`): 92/92. Nhãn chấm giữ nguyên, không rút mẫu mới.

| STT | Mặt hàng | dòng mẫu | còn trong tập B |
|---|---|---:|---:|
| 1 | CHOLESTEROL | 5 | 5 |
| 2 | Creatinine Jaffe | 5 | 5 |
| 3 | Glucose-GOD PAP | 5 | 4 |
| 4 | GOT(ASAT) IFCC | 5 | 4 |
| 5 | Triglycerides | 5 | 5 |
| 6 | Urea-UV | 5 | 5 |
| 7 | HDL-Direct | 5 | 5 |
| 8 | Calib | 5 | 4 |
| 9 | Găng tay không tiệt trùng | 4 | 4 |
| 10 | Khẩu trang N95 | 5 | 4 |
| 11 | Ống falcon | 5 | 5 |
| 12 | Dung dịch pha loãng | 5 | 5 |
| 13 | Dung dịch rửa | 5 | 4 |
| 14 | Chủng chuẩn Escherichia coli ATCC | 3 | 3 |
| 15 | Giường bệnh nhân | 5 | 4 |
| 16 | Tủ đầu giường | 5 | 5 |
| 17 | Xe tiêm | 5 | 3 |
| 18 | Xe đẩy bệnh nhân nằm | 5 | 5 |
| 19 | Máy điện châm | 5 | 4 |

Mẫu mốc 13/12 không dùng (script tạo lại `mau_cham_100.csv` với 91 dòng đã bị bỏ; file mẫu 28/11 khôi phục từ `ket_qua_2811/`).
