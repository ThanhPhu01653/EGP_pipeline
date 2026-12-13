| Nhóm | Chỉ số | Mốc 28/11 | Nguồn số cũ | Mốc 13/12 | Đổi (số đầu tiên của ô) | Cách đếm / ghi chú |
|---|---|---|---|---|---|---|
| Quy mô | Số dòng (fact Gold = Silver) | 1.031.433 | khung_chuong_1 dòng 18; thay_doi_v2_0512.md (v2, 28/11) | 1.041.138 | +0.9% | `gold.fact_trung_thau` count(*); bằng Silver run 20261213_022504_307584 |
| Quy mô | Đơn vị mua | 1.905 | thay_doi_v2_0512.md (v2, 28/11) | 1.912 | +0.4% | Silver count(distinct buyer_code) |
| Quy mô | Nhà thầu | 2.741 | thay_doi_v2_0512.md (v2, 28/11) | 2.747 | +0.2% | Gold count(distinct contractor_key) với contractor_key <> -1 (chưa kiểm cách đếm 28/11; dim_nha_thau có 2.748 dòng gồm dòng -1) |
| Quy mô | Tệp Silver | 188 | khung_chuong_2 dòng 48 | 190 | +1.1% | reconcile_20261213_023011.json silver_files_total |
| Quy mô | Ngày dữ liệu mới nhất | 28/11/2026 | khung_chuong_1 dòng 18 | 11/12/2026 (published_date lớn nhất); 12/12/2026 (etl.etl_run_log.latest_data_date) | — | Silver max(published_date); log ghi ngày kết thúc cửa sổ crawl |
| Quy mô | Sản phẩm so sánh (comparison_key identified) | 212.599 | khung_mo_dau dòng 51 | 214.214 | +0.8% | Gold dim_san_pham (product_key <> -1) = Silver count(distinct comparison_key) 214.214 |
| Định danh | Dòng identified / toàn kỳ | 64,95% | thay_doi_v2_0512.md (v2, 28/11) | 65,24% | +0.29 điểm | 679.255 / 1.041.138 |
| Định danh | Dòng chưa định danh (product_key = -1) | 361.501 | khung_chuong_2 dòng 20 | 361.883 | +0.1% | Gold fact product_key = -1 (= 1.041.138 - 679.255) |
| Định danh | Identified năm 2024 (Bảng 1.6) | 52,12% | thay_doi_v2_0512.md (v2, 28/11) | 52,12% | +0.00 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Định danh | Identified năm 2025 (Bảng 1.6) | 91,79% | thay_doi_v2_0512.md (v2, 28/11) | 91,79% | +0.00 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Định danh | Identified năm 2026 (Bảng 1.6) | 92,65% | thay_doi_v2_0512.md (v2, 28/11) | 92,77% | +0.12 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Quy mô | Năm 2026: dòng / đơn vị mua / xuất xứ chuẩn hóa | 250.814 / 1.090 / 96,28% | thay_doi_v2_0512.md (v2, 28/11) | 260.519 / 1.114 / 96,36% | — | reports/yearly_coverage/yearly_coverage.csv (2026 đến 11/12) |
| Quy mô | Toàn kỳ: xuất xứ chuẩn hóa | 81,74% | thay_doi_v2_0512.md (v2, 28/11) | 81,9% | +0.16 điểm | reports/yearly_coverage/yearly_coverage.csv, hàng TOÀN KỲ |
| Nhóm hàng | Cấp 1: Hóa chất, sinh phẩm xét nghiệm | 35,84% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 35,78% | -0.06 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Vật tư y tế | 33,08% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 33,15% | +0.07 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Vật tư, vật phẩm khác | 27,37% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 27,36% | -0.01 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Máy, thiết bị y tế | 3,71% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 3,71% | +0.00 điểm | Silver product_group_l1 / số dòng |
| Giới hạn nguồn | Thiếu cả hãng và model | 29,23% | thay_doi_v2_0512.md (v2, 28/11) | 28,96% (301.497 dòng) | — | Silver manufacturer_status='empty' và model_status='empty' |
| Giới hạn nguồn | Số lưu hành không rỗng | 5,94% | thay_doi_v2_0512.md (v2, 28/11) | 5,98% | +0.04 điểm | registration_number_raw không rỗng |
| Giới hạn nguồn | Chủng loại (category_raw) không rỗng | 3,00% | thay_doi_v2_0512.md (v2, 28/11) | 2,97% | -0.03 điểm | category_raw không rỗng (định nghĩa suy ra; trên Silver 23/11 cho 2,99%) |
| Giới hạn nguồn | Mã HS hợp lệ | 44,98% | thay_doi_v2_0512.md (v2, 28/11) | 44,85% | -0.13 điểm | reports/hs_survey/summary.json |
| Định danh | Cách ghi hãng (giá trị hãng sau làm sạch) | 44.592 | thay_doi_v2_0512.md (v2, 28/11) | 44.902 | +0.7% | Silver count(distinct manufacturer) |
| Định danh | Khóa hãng (accepted) | 20.186 (23/11) | khung_chuong_1 dòng 201 | 20.318 | — | Silver count(distinct manufacturer_key) với accepted; Gold dim_hang 20.319 dòng gồm dòng -1 |
| Định danh | Model 'KR': cách ghi hãng → khóa hãng | 76 → 3 (23/11) | khung_chuong_1 dòng 201 | 76 → 3 | — | Silver, model_match_key = 'kr' |
| Định danh | Model nhiều mã (trên dòng identified) | 10,53% | thay_doi_v2_0512.md (v2, 28/11) | 10,54% | +0.01 điểm | model_nhieu_ma và identified / identified (định nghĩa suy ra; trên Silver 23/11 cho 10,57%) |
| Định danh | Dòng thuộc cặp (hãng, model) có nhiều đơn vị | 52,71% | thay_doi_v2_0512.md (v2, 28/11) | 52,72% | +0.01 điểm | reports/key_strictness/summary.json `pct_dong_identified` |
| Chuẩn hóa | Xuất xứ dạng dài chưa tự gán | 100.219 | thay_doi_v2_0512.md (v2, 28/11) | 100.220 | +0.0% | origin_status = needs_review, origin_reason 'Có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán' (khớp: Silver 23/11 cho 100.199) |
| Chuẩn hóa | Tên ngắt nhiều dòng | 6.919 | thay_doi_v2_0512.md (v2, 28/11) | 6.919 | +0.0% | equipment_name_raw chứa xuống dòng (khớp đúng: Silver 23/11 cũng cho 6.919) |
| Chuẩn hóa | 300 tên phổ biến nhất: phủ số dòng | 8,77% | thay_doi_v2_0512.md (v2, 28/11) | 8,75% | -0.02 điểm | top 300 `equipment_name` / số dòng (Silver 23/11 cho 8,76%) |
| Chuẩn hóa | Số tên khác nhau (equipment_name) | 367.023 | thay_doi_v2_0512.md (v2, 28/11) | 368.943 | +0.5% | count(distinct equipment_name) |
| Chuẩn hóa | Khối lượng ≥ 1 triệu | 2.266 | thay_doi_v2_0512.md (v2, 28/11) | 2.336 (KHÔNG so được) | — | quantity ≥ 1.000.000 trên Silver; định nghĩa 28/11 không tái dựng được (Silver 23/11 cho 2.313, lớn hơn 2.266 của 28/11) |
| Giá | Cờ none | 472.164 | khung_chuong_2 dòng 111 (Gold 29/11) | 480.344 | +1.7% | reconcile price_flag_counts |
| Giá | Cờ price_outlier | 756 | khung_chuong_2 dòng 111 | 764 | +1.1% | reconcile price_flag_counts |
| Giá | Cờ suspected_total | 70 | khung_chuong_2 dòng 111 | 69 | -1.4% | reconcile price_flag_counts |
| Giá | Cờ no_group | 196.126 | khung_chuong_2 dòng 111 | 197.260 | +0.6% | reconcile price_flag_counts |
| Giá | Cờ not_evaluated | 362.317 | khung_chuong_2 dòng 111 | 362.701 | +0.1% | reconcile price_flag_counts |
| Giá | Dòng sạch (none) / toàn bộ | 45,8% | khung_chuong_2 dòng 111 | 46,1% | +0.30 điểm | 480.344 / 1.041.138 |
| Loại hàng | Số loại hàng có sản phẩm | 176 (v6, Gold 29/11 là v5) | khung_mo_dau dòng 173 | 172 | — | Gold: count(distinct loai_hang_key <> -1) của sản phẩm có trong fact (v7 + luật bao bì) |
| Loại hàng | Phủ loại hàng / dòng identified | 18,07% (v6, đo trên Silver 23/11) | khung_mo_dau dòng 173 | 17,89% | — | Gold: 121.496 dòng fact có loại hàng / 679.255 dòng identified (mẫu số khác v6 vì Silver khác; v7 đo 17,85% trên Silver 06/12) |
| Loại hàng | Sản phẩm bị luật lệch giá loại | — | REPORT_v7 (161 sản phẩm, trước luật bao bì) | 123 sản phẩm / 31 loại hàng | — | reconcile `loai_hang_lech_gia`; 38 sản phẩm được giữ nhờ bỏ qua đơn vị bao bì |
| Vận hành | Thời gian lượt tự động | 18 phút 21 giây (29/11: crawl 494 s, Silver 307 s, Gold 298 s) | khung_mo_dau dòng 55 | 19 phút 15 giây (13/12: crawl 480 s, Silver 307 s, Gold 365 s) | — | logs/pipeline_20261213_021701.log; etl.etl_run_log 02:17:01 → 02:36:16 |
| Kiểm thử 20 | Trả lời được theo loại hàng | 19/20 | khung_mo_dau dòng 54 | 19/20 (mặt hàng 20 không có loại hàng theo đơn vị này) | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Cách A: số dòng cho 20 từ khóa; khác đơn vị | 9.657; 63,4% (6.118) | khung_chuong_1 dòng 172 | 9.661; 63,8% (6.166) | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Tỷ số trung vị A/B: trung vị; khoảng | 1,6; 0,32 → 8.500 | khung_chuong_1 dòng 172 | 1,52; 0,32 → 8.587 | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Cholesterol: A dòng / trung vị A; B dòng sạch / trung vị B | 2.300 / 992.500 đ; 161 / 5.240 | khung_mo_dau dòng 94 | 2.312 / 1.162.003 đ; 159 / 5.240 | — | kiem_thu_20_ketqua.csv (mốc 11/12/2026) |
| Phân tích mô tả | Độ phân tán P75/P25 theo cặp (loại hàng, đơn vị gốc) | 1,65 (308 cặp; P25–P75 1,35–2,28) | khung_chuong_2 dòng 117 | 1,67 (306 cặp; 1,35–2,34) | — | reports/tong_quan/REPORT.md mục "Kết quả mốc 13/12" (T4.2) |
| Phân tích mô tả | Độ phân tán P75/P25 theo sản phẩm | 1,07 (11.683 sản phẩm) | khung_chuong_2 dòng 117 | 1,07 (11.873 sản phẩm; 1,00–1,21) | — | T4.3 |
| Phân tích mô tả | Top 10 dòng lớn nhất / tổng giá trị (cả dòng chưa kiểm giá) | 88,64% | reports/tong_quan/REPORT.md mục 1 | 88,5% | -0.14 điểm | T0.2; không trích số này làm giá trị thị trường |
| Phân tích mô tả | Giá trị ước tính trên dòng đã kiểm giá (price_flag = none) | — | reports/tong_quan (quy tắc 05/12) | 115.366,9 tỷ đồng (480.343 dòng) | — | truy vấn trong so_sanh_moc_1312.py |
