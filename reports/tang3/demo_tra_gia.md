# Demo tra cứu giá (Tầng 3) — schema `gold`

Truy vấn chỉ đọc trên `v_tra_cuu_gia`. Giá thống kê (trung vị, P25, P75, nhỏ nhất, lớn nhất) chỉ tính trên dòng sạch (`price_flag = 'none'`); số dòng, số tỉnh, số đơn vị mua và ngày gần nhất tính trên mọi dòng của sản phẩm. Đơn vị tiền: đồng.

## 1. Hóa chất / vật tư Roche nhiều dòng sạch
Tiêu chí chọn: `manufacturer_key` bắt đầu bằng `roche`, từ 10 dòng sạch trở lên, nhiều dòng sạch nhất

| Trường | Giá trị |
|---|---|
| product_key | 146.741 |
| comparison_key | roche diagnostic|11298500316|hộp |
| ten_hang | Roche Diagnostics GmbH |
| manufacturer_key | roche diagnostic |
| model_loose | 11298500316 |
| model_goc | 11298500316 |
| unit_compare | hộp |
| ten_thiet_bi | Dung dịch vệ sinh điện cực chọn lọc ion, cốc pha loãng và ống |
| nhom_cap_1 | Vật tư, vật phẩm khác |
| nhom_cap_2 | Dung dịch rửa máy, khử khuẩn dụng cụ |
| is_generic_model | không |
| so_dong_tat_ca | 176 |
| so_dong_sach | 176 |
| trung_vi_sach | 1.630.535 |
| p25_sach | 1.630.535 |
| p75_sach | 1.630.535 |
| gia_min_sach | 1.630.000 |
| gia_max_sach | 1.679.475 |
| ngay_gan_nhat | 2026-10-13 |
| so_tinh | 22 |
| so_don_vi_mua | 95 |

## 2. Vật tư tiêu hao phổ biến
Tiêu chí chọn: không dùng chung model, từ 50 dòng sạch trở lên, không phải Roche, nhiều đơn vị mua nhất

| Trường | Giá trị |
|---|---|
| product_key | 123.410 |
| comparison_key | nhựa y tế việt nam|oddmpv|cái |
| ten_hang | Công ty cổ phần Nhựa y tế Việt Nam (MPV) |
| manufacturer_key | nhựa y tế việt nam |
| model_loose | oddmpv |
| model_goc | ODD: MPV |
| unit_compare | cái |
| ten_thiet_bi | Ống thông dạ dày |
| nhom_cap_1 | Vật tư y tế |
| nhom_cap_2 | N04 |
| is_generic_model | không |
| so_dong_tat_ca | 624 |
| so_dong_sach | 623 |
| trung_vi_sach | 3.500 |
| p25_sach | 3.200 |
| p75_sach | 3.990 |
| gia_min_sach | 2.750 |
| gia_max_sach | 10.200 |
| ngay_gan_nhat | 2026-10-17 |
| so_tinh | 34 |
| so_don_vi_mua | 388 |

## 3. Sản phẩm có nhiều dòng bị gắn cờ nhất
Tiêu chí chọn: nhiều dòng `price_outlier` + `suspected_total` nhất trong các sản phẩm có từ 5 dòng sạch và không dùng chung model

| Trường | Giá trị |
|---|---|
| product_key | 177.494 |
| comparison_key | theo biểu đáp ứng yêu cầu kỹ thuật của e hsdt|theobiểuđápứngyêucầukỹthuậtcủaehsdt|cái |
| ten_hang | Theo biểu đáp ứng yêu cầu kỹ thuật của E-HSDT |
| manufacturer_key | theo biểu đáp ứng yêu cầu kỹ thuật của e hsdt |
| model_loose | theobiểuđápứngyêucầukỹthuậtcủaehsdt |
| model_goc | Theo biểu đáp ứng yêu cầu kỹ thuật của E-HSDT |
| unit_compare | cái |
| ten_thiet_bi | Bàn để ủi, cầu là quần áo |
| nhom_cap_1 | Vật tư, vật phẩm khác |
| nhom_cap_2 | Chưa phân loại |
| is_generic_model | không |
| so_dong_tat_ca | 36 |
| so_dong_sach | 27 |
| trung_vi_sach | 1.675.000 |
| p25_sach | 457.500 |
| p75_sach | 2.812.000 |
| gia_min_sach | 135.000 |
| gia_max_sach | 8.800.000 |
| ngay_gan_nhat | 2024-12-06 |
| so_tinh | 1 |
| so_don_vi_mua | 1 |

Các dòng bị gắn cờ của sản phẩm này (tối đa 6):

| ngay | so_luong | don_gia | price_flag | ty_le_so_voi_trung_vi_sach |
|---|---|---|---|---|
| 2024-12-06 | 1 | 85.200.000 | price_outlier | 50,87 |
| 2024-12-06 | 20 | 42.000 | price_outlier | 0,03 |
| 2024-12-06 | 20 | 60.000 | price_outlier | 0,04 |
| 2024-12-06 | 20 | 79.000 | price_outlier | 0,05 |
| 2024-12-06 | 30 | 89.000 | price_outlier | 0,05 |
| 2024-12-06 | 5 | 100.000 | price_outlier | 0,06 |

## Bảng đếm `price_flag` toàn bộ

| price_flag | Số dòng | Tỷ lệ | Ý nghĩa |
|---|---|---|---|
| none | 450.805 | 45,00% | sạch: dùng cho thống kê giá |
| price_outlier | 765 | 0,08% | giá lệch >= 10 lần hoặc <= 0,1 lần trung vị nhóm |
| suspected_total | 70 | 0,01% | nghi nhập thành tiền vào ô đơn giá |
| no_group | 190.424 | 19,01% | nhóm dưới 3 dòng, chưa đủ để so |
| not_evaluated | 359.642 | 35,90% | chưa định danh hoặc không có đơn giá > 0 |
| **Tổng** | **1.001.706** | 100% | số dòng `fact_trung_thau` |

`v_tra_cuu_gia` có 206.205 dòng (một dòng mỗi sản phẩm). `nhom_phan_tan` chưa làm (ngưỡng chưa chốt).

