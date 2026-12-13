## Kết quả mốc 13/12

Chạy lại `chay_dap_an.py` và kiểm độc lập trên Gold lượt 13/12 (ngày mốc 2026-12-11, cửa sổ 36 tháng từ 2023-12-11; 28/11: ngày mốc 2026-11-28). `chay_dap_an.py` cần sửa nhỏ: `dap_an_tong_quan.sql` nay có các khối `@khoi` (chạy bởi `powerbi/tools/kiem_dap_an.py`) không có nhãn `#T`, script bỏ qua các khối này. Nhóm Phụ lục 01 nay có tên `Nhóm n: ...` thay mã `N0n`, nên các bảng theo nhóm cấp 2 ở dưới ghi tên mới (N03 = Nhóm 3, N09 = Nhóm 9). Kết quả đầy đủ: `dap_an_tong_quan_ketqua.txt`; mốc 28/11 giữ ở `ket_qua_2811/`.

**Kiểm độc lập (pandas)**: `kiem_doc_lap.py` (bản 28/11) ghi cứng số mong đợi và tên nhóm N03/N09 nên báo LỆCH ở mốc mới (đây là lệch của script, không phải của dữ liệu). Bản `kiem_doc_lap_1312.py` lấy số mong đợi từ `dap_an_tong_quan_ketqua.txt` và dùng tên nhóm mới: **TẤT CẢ KHỚP** (T6 11.789 / 978 / 3.268 / 880; T4(b) 11.873 sản phẩm, trung vị 1,07; T3 bốn nhóm HHI khớp từng số; T0 top 10 = 88,5%). Kết quả: `kiem_doc_lap_ketqua_1312.txt`.

**Giá trị ước tính** (quy tắc 05/12: chỉ cộng trên dòng đã kiểm giá, `price_flag = none`): 480.343 dòng có giá trị trong 480.344 dòng đã kiểm giá; tổng **115.366,9 tỷ đồng**. Số `gia_tri_uoc_tinh_ty_dong` của T1.1 (2.261.442,4 tỷ) cộng cả dòng `not_evaluated` nên bị một dòng lỗi quy mô chi phối (TBMT IB2300386139, 75,5%): không trích số đó.

| Năm | Dòng fact | Dòng đã kiểm giá | Giá trị ước tính trên dòng đã kiểm giá (tỷ đồng) |
|---|---:|---:|---:|
| 2023 | 175.880 | 0 | 0,0 |
| 2024 | 296.215 | 105.613 | 18.005,2 |
| 2025 | 308.524 | 201.797 | 46.344,4 |
| 2026 | 260.519 | 172.934 | 51.017,3 |

**Thẻ tổng** (T1.1)

28/11:

| ngay_dau | ngay_moc | so_lan_trung | so_don_vi_mua | so_nha_thau | so_san_pham_dinh_danh | so_dong_bi_loai_do_co_gia | so_dong_khong_co_gia_tri | so_dong_cong_gia_tri | gia_tri_uoc_tinh_ty_dong | gia_tri_bo_tbmt_top10_ty_dong |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023-01-31 | 2026-11-28 | 1031433 | 1905 | 2741 | 212599 | 826 | 21666 | 1008941 | 2257665.3 | 251707.6 |

13/12:

| ngay_dau | ngay_moc | so_lan_trung | so_don_vi_mua | so_nha_thau | so_san_pham_dinh_danh | so_dong_bi_loai_do_co_gia | so_dong_khong_co_gia_tri | so_dong_cong_gia_tri | gia_tri_uoc_tinh_ty_dong | gia_tri_bo_tbmt_top10_ty_dong |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023-01-31 | 2026-12-11 | 1041138 | 1912 | 2747 | 214214 | 833 | 21832 | 1018473 | 2261442.4 | 255484.7 |

**Cơ cấu theo nhóm cấp 1** (T2.1)

28/11:

| nhom_cap_1 | lan_trung | ty_trong_lan_trung_pct | gia_tri_ty_dong | ty_trong_gia_tri_pct | gia_tri_bo_tbmt_top10_ty_dong | ty_trong_bo_tbmt_top10_pct |
|---|---|---|---|---|---|---|
| Vật tư y tế | 341225 | 33.08 | 1963367.3 | 86.96 | 109795.9 | 43.62 |
| Vật tư, vật phẩm khác | 282293 | 27.37 | 198358.1 | 8.79 | 45971.9 | 18.26 |
| Hóa chất, sinh phẩm xét nghiệm | 369624 | 35.84 | 51847.7 | 2.3 | 51847.6 | 20.6 |
| Máy, thiết bị y tế | 38291 | 3.71 | 44092.2 | 1.95 | 44092.2 | 17.52 |

13/12:

| nhom_cap_1 | lan_trung | ty_trong_lan_trung_pct | gia_tri_ty_dong | ty_trong_gia_tri_pct | gia_tri_bo_tbmt_top10_ty_dong | ty_trong_bo_tbmt_top10_pct |
|---|---|---|---|---|---|---|
| Vật tư y tế | 345132 | 33.15 | 1964654.5 | 86.88 | 111083.1 | 43.48 |
| Vật tư, vật phẩm khác | 284813 | 27.36 | 198972.7 | 8.8 | 46586.4 | 18.23 |
| Hóa chất, sinh phẩm xét nghiệm | 372559 | 35.78 | 52330.9 | 2.31 | 52330.9 | 20.48 |
| Máy, thiết bị y tế | 38634 | 3.71 | 45484.3 | 2.01 | 45484.3 | 17.8 |

**Tỷ trọng top 10 dòng lớn nhất** (T0.2)

28/11:

| so_dong_co_gia_tri | tong_ty_dong | top10_ty_dong | top10_pct_tong | so_tbmt_chua_top10 | tbmt_chua_top10 | so_dong_cua_cac_tbmt_do | so_dong_con_lai | tong_con_lai_ty_dong | top10_con_lai_pct |
|---|---|---|---|---|---|---|---|---|---|
| 1008941 | 2257665.3 | 2001285.0 | 88.64 | 1 | IB2300386139 | 194 | 1008748 | 251707.6 | 0.9 |

13/12:

| so_dong_co_gia_tri | tong_ty_dong | top10_ty_dong | top10_pct_tong | so_tbmt_chua_top10 | tbmt_chua_top10 | so_dong_cua_cac_tbmt_do | so_dong_con_lai | tong_con_lai_ty_dong | top10_con_lai_pct |
|---|---|---|---|---|---|---|---|---|---|
| 1018473 | 2261442.4 | 2001285.0 | 88.5 | 1 | IB2300386139 | 194 | 1018280 | 255484.7 | 1.12 |

**Số nhóm cấp 2 đủ điều kiện (HHI)** (T3.2)

28/11:

| so_nhom_cap_2_co_dong_36t | du_dieu_kien | bi_loai | nhom_bi_loai |
|---|---|---|---|
| 20 | 20 | 0 |  |

13/12:

| so_nhom_cap_2_co_dong_36t | du_dieu_kien | bi_loai | nhom_bi_loai |
|---|---|---|---|
| 20 | 20 | 0 |  |

**HHI theo nhóm cấp 2 (36 tháng)** (T3.1; nhóm Phụ lục khớp theo số nhóm)

| Nhóm | Số nhà thầu 28/11 → 13/12 | HHI giá trị 28/11 → 13/12 | HHI lần trúng 28/11 → 13/12 |
|---|---|---|---|
| Nhóm 1: Bông, dung dịch sát khuẩn, rửa vết thương | 735 → 729 | 1220.0 → 1215.0 | 117.0 → 118.0 |
| Nhóm 2: Băng, gạc, vật liệu cầm máu, điều trị vết thương | 794 → 795 | 8020.0 → 8005.0 | 128.0 → 129.0 |
| Nhóm 3: Bơm, kim tiêm, dây truyền, găng tay và thiết bị y… | 1123 → 1121 | 9563.0 → 9559.0 | 100.0 → 100.0 |
| Nhóm 4: Ống thông, ống dẫn lưu, ống nối, dây nối, chạc nối… | 869 → 868 | 176.0 → 174.0 | 85.0 → 86.0 |
| Nhóm 5: Kim khâu, chỉ khâu, dao phẫu thuật | 777 → 776 | 221.0 → 219.0 | 94.0 → 94.0 |
| Nhóm 6: Vật liệu thay thế, vật liệu cấy ghép nhân tạo | 705 → 706 | 100.0 → 100.0 | 74.0 → 73.0 |
| Nhóm 7: Thiết bị y tế sử dụng trong một số chuyên khoa | 1051 → 1044 | 122.0 → 123.0 | 89.0 → 89.0 |
| Nhóm 8: Thiết bị y tế sử dụng trong chẩn đoán, điều trị khác | 744 → 737 | 7100.0 → 7089.0 | 70.0 → 70.0 |
| Nhóm 9: Các loại thiết bị y tế thay thế sử dụng trong một… | 110 → 108 | 5220.0 → 5201.0 | 204.0 → 207.0 |
| Chưa phân loại | 2129 → 2123 | 109.0 → 107.0 | 32.0 → 32.0 |
| Dung dịch rửa máy, khử khuẩn dụng cụ | 709 → 707 | 276.0 → 273.0 | 153.0 → 151.0 |
| Dụng cụ phẫu thuật, thủ thuật | 997 → 995 | 126.0 → 125.0 | 47.0 → 47.0 |
| Hóa chất, sinh phẩm xét nghiệm | 1135 → 1132 | 260.0 → 259.0 | 209.0 → 208.0 |
| Khác | 372 → 368 | 5930.0 → 5922.0 | 165.0 → 168.0 |
| Khí y tế | 142 → 141 | 1412.0 → 1373.0 | 722.0 → 724.0 |
| Linh kiện, phụ kiện máy | 773 → 775 | 458.0 → 425.0 | 194.0 → 193.0 |
| Máy, thiết bị y tế | 1351 → 1350 | 141.0 → 140.0 | 40.0 → 40.0 |
| Phim, giấy in | 546 → 547 | 352.0 → 350.0 | 164.0 → 167.0 |
| Vật tư phòng xét nghiệm | 796 → 795 | 405.0 → 403.0 | 103.0 → 104.0 |
| Đồ vải, trang phục | 508 → 504 | 9862.0 → 9860.0 | 251.0 → 255.0 |

**Độ phân tán giá: số cặp và sản phẩm đủ điều kiện** (T4.1)

28/11:

| cap_co_dong_sach_36t | cap_du_dieu_kien | cap_bi_loai_duoi_10 | san_pham_co_dong_sach_36t | san_pham_du_dieu_kien | san_pham_bi_loai_duoi_10 |
|---|---|---|---|---|---|
| 433 | 308 | 125 | 46448 | 11683 | 34765 |

13/12:

| cap_co_dong_sach_36t | cap_du_dieu_kien | cap_bi_loai_duoi_10 | san_pham_co_dong_sach_36t | san_pham_du_dieu_kien | san_pham_bi_loai_duoi_10 |
|---|---|---|---|---|---|
| 431 | 306 | 125 | 47062 | 11873 | 35189 |

**Trung vị P75/P25 theo cặp (loại hàng, đơn vị gốc)** (T4.2)

28/11:

| nhom_cap_1 | so_cap | ty_so_p25_cac_cap | ty_so_trung_vi | ty_so_p75_cac_cap | ty_so_max |
|---|---|---|---|---|---|
| TẤT CẢ | 308 | 1.35 | 1.65 | 2.28 | 221.6 |

13/12:

| nhom_cap_1 | so_cap | ty_so_p25_cac_cap | ty_so_trung_vi | ty_so_p75_cac_cap | ty_so_max |
|---|---|---|---|---|---|
| TẤT CẢ | 306 | 1.35 | 1.67 | 2.34 | 29.4 |

**Trung vị P75/P25 theo sản phẩm** (T4.3)

28/11:

| nhom_cap_1 | so_san_pham | ty_so_p25_cac_sp | ty_so_trung_vi | ty_so_p75_cac_sp | ty_so_max |
|---|---|---|---|---|---|
| TẤT CẢ | 11683 | 1.0 | 1.07 | 1.21 | 42.0 |

13/12:

| nhom_cap_1 | so_san_pham | ty_so_p25_cac_sp | ty_so_trung_vi | ty_so_p75_cac_sp | ty_so_max |
|---|---|---|---|---|---|
| TẤT CẢ | 11873 | 1.0 | 1.07 | 1.21 | 42.0 |

**Chênh giá theo nhóm nước: số cặp** (T5.1)

28/11:

| cap_co_dong_sach_36t | cap_co_it_nhat_mot_dong_co_nuoc | cap_co_it_nhat_1_nhom_du_3_dong | cap_du_dieu_kien | cap_bi_loai | pct_dong_sach_chua_xac_dinh_nuoc |
|---|---|---|---|---|---|
| 433 | 433 | 429 | 235 | 198 | 0.65 |

13/12:

| cap_co_dong_sach_36t | cap_co_it_nhat_mot_dong_co_nuoc | cap_co_it_nhat_1_nhom_du_3_dong | cap_du_dieu_kien | cap_bi_loai | pct_dong_sach_chua_xac_dinh_nuoc |
|---|---|---|---|---|---|
| 431 | 431 | 427 | 234 | 197 | 0.62 |

**Giá theo số lượng mua (Spearman)** (T6.1)

28/11:

| san_pham_co_dong_sach_36t | bi_loai_duoi_10_dong | bi_loai_so_luong_duoi_3_gia_tri | du_dieu_kien | he_so_null_bo_di | so_san_pham_co_he_so | he_so_trung_vi | ty_le_he_so_nho_hon_bang_am_0_3_pct | ty_le_he_so_lon_hon_bang_0_3_pct | so_sp_am | so_sp_duong |
|---|---|---|---|---|---|---|---|---|---|---|
| 46448 | 34765 | 83 | 11600 | 956 | 10644 | -0.1368 | 30.27 | 8.07 | 3222 | 859 |

13/12:

| san_pham_co_dong_sach_36t | bi_loai_duoi_10_dong | bi_loai_so_luong_duoi_3_gia_tri | du_dieu_kien | he_so_null_bo_di | so_san_pham_co_he_so | he_so_trung_vi | ty_le_he_so_nho_hon_bang_am_0_3_pct | ty_le_he_so_lon_hon_bang_0_3_pct | so_sp_am | so_sp_duong |
|---|---|---|---|---|---|---|---|---|---|---|
| 47062 | 35189 | 84 | 11789 | 978 | 10811 | -0.1376 | 30.23 | 8.14 | 3268 | 880 |

