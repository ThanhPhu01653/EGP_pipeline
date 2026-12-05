# Phân tích mô tả thị trường trên Gold (T1–T6) và đáp án cho trang Power BI "Tổng quan" — 05/12/2026

Task: `docs/prompts/task_0512_phan_tich_mo_ta.md`. **Chỉ đọc**: không sửa `src/`, `config/`, `sql/gold/`, `scripts/`; không chạy Gold, Silver, crawler. File mới chỉ nằm trong `reports/tong_quan/`.

**Nhãn trạng thái**: SQL **đã chạy thật** trên PostgreSQL `gold` (kết nối được từ sandbox) và kết quả ở `dap_an_tong_quan_ketqua.txt`; T6, T3 (4 nhóm), T4(b), T0 **đã tính lại độc lập bằng pandas** (`kiem_doc_lap.py`, kết quả `kiem_doc_lap_ketqua.txt`: khớp hết). Chưa đối chiếu với Power BI (trang "Tổng quan" chưa dựng). Số chính thức sẽ chạy lại trên mốc 13/12.

## 0. Phạm vi và dữ liệu

- **Ngày mốc dữ liệu: 28/11/2026** (`MAX(dim_thoi_gian.ngay)` của fact; trùng `max(published_date)` của Silver). Kỳ dữ liệu 31/01/2023 đến 28/11/2026. Cửa sổ 36 tháng (T3–T6) = từ 28/11/2023 (`ngay >= mốc − 36 tháng`, cùng công thức `sql/gold/03_loai_hang.sql`).
- **Dữ liệu**: Gold lượt 29/11 (1.031.433 dòng fact) từ Silver run `20261129_213201_453812`; loại hàng v5 (lượt 06/12 sẽ nạp luật mới và đổi các số có "loại hàng": T4, T5).
- **Dữ liệu thô vs đã làm sạch**: phân tích chạy trên Gold (hãng, nhóm, đơn vị đã chuẩn hóa); nhà thầu theo mã (`contractor_key`), nhà thầu là đơn vị trúng thầu, thường là nhà phân phối, **không phải hãng sản xuất**.
- Mọi "giá trị ước tính" = số lượng × đơn giá, **không phải giá trị hợp đồng**.

## 1. Cảnh báo chặn trước (T0): 10 dòng giá trị lớn nhất chiếm 88,64% tổng

Theo nguyên tắc 2, đo trước khi cộng giá trị. Tổng giá trị ước tính sau khi bỏ cờ `price_outlier`, `suspected_total` (826 dòng): **2.257.665,3 tỷ đồng**. 10 dòng lớn nhất cộng **2.001.285,0 tỷ = 88,64%** (ngưỡng 5%), **cả 10 dòng cùng một thông báo mời thầu `IB2300386139`** (tháng 9/2024; 194 dòng; không dòng nào được định danh nên cờ giá là `not_evaluated`, không bị loại). Dòng đầu: số lượng 1.500.000 × đơn giá 1.138.500.000 đ = **1.707.750 tỷ đồng (75,64%)**, nhóm N03.

| Hạng | fact_id | Số lượng | Đơn giá (đ) | Giá trị (tỷ đồng) | % tổng | Nhóm |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 473832 | 1.500.000 | 1.138.500.000 | 1.707.750,0 | 75,64 | N03 |
| 2 | 474467 | 700.000 | 210.700.000 | 147.490,0 | 6,53 | Đồ vải, trang phục |
| 3 | 366844 | 500.000 | 184.000.000 | 92.000,0 | 4,08 | N02 |
| 4 | 390309 | 100.000 | 280.000.000 | 28.000,0 | 1,24 | N03 |
| 5 | 480232 | 200.000 | 48.405.000 | 9.681,0 | 0,43 | N08 |
| 6 | 409040 | 150.000 | 49.500.000 | 7.425,0 | 0,33 | N02 |
| 7 | 471785 | 100.000 | 40.400.000 | 4.040,0 | 0,18 | N02 |
| 8 | 356224 | 25.000 | 71.725.000 | 1.793,1 | 0,08 | N03 |
| 9 | 406115 | 50.000 | 31.500.000 | 1.575,0 | 0,07 | Khác |
| 10 | 409277 | 15.000 | 102.060.000 | 1.530,9 | 0,07 | Chưa phân loại |

Có thể là nhập sai (số lượng và đơn giá rất lớn, chưa kiểm với văn bản thầu): **chủ dự án xem và quyết** có loại tender này khỏi phân tích giá trị hay không. Tôi **không loại**; mọi bảng giá trị dưới đây báo hai cột: (i) **theo định nghĩa** và (ii) **biến thể nhạy** "bỏ TBMT chứa top 10" (bỏ 194 dòng của `IB2300386139`; còn 1.008.748 dòng, tổng 251.707,6 tỷ; top 10 của phần còn lại chỉ 0,90%, đạt ngưỡng). Số theo **số lần trúng** được báo bên cạnh ở mọi bảng và không bị ảnh hưởng. Cờ giá hiện chỉ áp cho dòng đã định danh, nên loại sai số này không bị bắt; đây là điểm cần quyết ở Gold, không sửa trong task này.

## 2. T1 — Quy mô và xu hướng

Định nghĩa: lần trúng = số dòng fact; đơn vị mua, nhà thầu = số khóa khác −1; sản phẩm định danh = `product_key` khác −1; giá trị bỏ dòng cờ giá và dòng `gia_tri_uoc_tinh` rỗng. Số đủ điều kiện: 1.008.941 dòng cộng được; bị loại 826 dòng cờ giá và 21.666 dòng không có giá trị (đơn vị chưa chuẩn hóa hoặc thiếu giá).

| Thẻ tổng (31/01/2023 – 28/11/2026) | Giá trị |
|---|---|
| Lần trúng | 1.031.433 |
| Đơn vị mua | 1.905 |
| Nhà thầu | 2.741 |
| Sản phẩm định danh | 212.599 |
| Giá trị ước tính theo định nghĩa | 2.257.665,3 tỷ đồng |
| Giá trị ước tính bỏ TBMT chứa top 10 | 251.707,6 tỷ đồng |

| Năm | Lần trúng | Giá trị theo định nghĩa (tỷ đồng) | Giá trị bỏ TBMT top 10 (tỷ đồng) |
|---|---:|---:|---:|
| 2023 (11 tháng, thiếu 02/2023) | 175.880 | 31.785,2 | 31.785,2 |
| 2024 | 296.215 | 2.065.862,2 | 59.904,5 |
| 2025 | 308.524 | 75.298,5 | 75.298,5 |
| 2026 (đến 28/11) | 250.814 | 84.719,1 | 84.719,1 |

Diễn giải: số lần trúng tăng từ vài nghìn mỗi tháng (04/2023: 3.493) lên 20–40 nghìn mỗi tháng từ cuối 2023, đỉnh vào tháng 12 hằng năm (35.829 vào 12/2023; 39.831 vào 12/2024; 30.994 vào 12/2025), thường thấp vào tháng 02 (2024, 2026). Theo định nghĩa, tháng 09/2024 có giá trị 2.010.537,9 tỷ do một thông báo thầu; bỏ TBMT đó còn 4.580,2 tỷ. Từ 2024 đến nay giá trị bỏ TBMT top 10 tăng (59,9 nghìn tỷ → 75,3 nghìn tỷ → 84,7 nghìn tỷ mới đến 28/11) trong khi số lần trúng gần như đi ngang, nên giá trị trung bình mỗi lần trúng tăng; chưa kiểm xem do cơ cấu hàng hay còn dòng nhập sai.
Giới hạn: các tháng đầu (01/2023: 80 dòng; 02/2023: 0 dòng) phản ánh độ phủ nguồn dữ liệu, chưa kiểm nguyên nhân; tháng 11/2026 chưa đủ tháng. Kiểm: tổng lần trúng 46 tháng = 1.031.433 = số dòng fact.

## 3. T2 — Cơ cấu theo nhóm hàng (toàn kỳ)

Nhóm cấp 2 của "Vật tư y tế" là mã Phụ lục 01 danh mục vật tư y tế BHYT (N01–N09): N01 Bông, dung dịch sát khuẩn; N02 Băng, gạc, cầm máu; N03 Bơm kim tiêm, dây truyền, găng tay, thiết bị chăm sóc; N04 Ống thông, dẫn lưu, catheter; N05 Kim, chỉ khâu, dao mổ; N06 Vật liệu thay thế, cấy ghép; N07 Thiết bị theo chuyên khoa; N08 Thiết bị chẩn đoán, điều trị khác; N09 Thiết bị thay thế dùng trong thiết bị chẩn đoán.

| Nhóm cấp 1 | Lần trúng | % lần trúng | Giá trị theo định nghĩa | Giá trị bỏ TBMT top 10 (tỷ đồng; %) |
|---|---:|---:|---:|---:|
| Hóa chất, sinh phẩm xét nghiệm | 369.624 | 35,84 | 51.847,7 tỷ (2,30) | 51.847,6 (20,60) |
| Vật tư y tế | 341.225 | 33,08 | 1.963.367,3 tỷ (86,96) | 109.795,9 (43,62) |
| Vật tư, vật phẩm khác | 282.293 | 27,37 | 198.358,1 tỷ (8,79) | 45.971,9 (18,26) |
| Máy, thiết bị y tế | 38.291 | 3,71 | 44.092,2 tỷ (1,95) | 44.092,2 (17,52) |

Nhóm cấp 2 lớn nhất theo lần trúng: Hóa chất, sinh phẩm xét nghiệm 35,84%; "Chưa phân loại" **14,33%** (147.823 dòng; giá trị 1,22% theo định nghĩa, 9,94% bỏ TBMT); N07 9,14%; N03 6,50%. Theo giá trị bỏ TBMT top 10: N03 4,84% (1.749.844,0 tỷ theo định nghĩa là 77,51% do `IB2300386139`), Hóa chất 20,60%, Máy 17,52%, N06 14,82%, N07 14,56%, "Chưa phân loại" 9,94%. Bảng 20 nhóm cấp 2 đầy đủ: `dap_an_tong_quan_ketqua.txt` mục T2.2.

Diễn giải: hóa chất và vật tư chiếm phần lớn số lần trúng; theo giá trị thì máy, thiết bị chiếm tỷ trọng lớn hơn nhiều so với số lần trúng (3,71% lần trúng, 17,52% giá trị bỏ TBMT top 10) vì đơn giá cao. Thứ tự theo giá trị theo định nghĩa không dùng được (một thông báo thầu chi phối N03). Kiểm: tổng tỷ trọng lần trúng 100,000000, tổng tỷ trọng giá trị 100,000000.
Giới hạn: 14,33% lần trúng chưa phân loại (không bỏ); giá trị của chúng tính theo `gia_tri_uoc_tinh` như mọi dòng khác.

## 4. T3 — Tập trung nguồn cung theo nhóm cấp 2 (36 tháng)

- **Ngưỡng**: nhóm có ≥ 30 lần trúng và ≥ 30 dòng có giá trị trong 36 tháng; **20/20 nhóm đủ điều kiện, 0 bị loại**. Bỏ 1 dòng nhà thầu −1. HHI = Σ (thị phần %)², thị phần theo nhà thầu trong nhóm; báo theo giá trị ước tính và theo số lần trúng.
- Kiểm: tổng thị phần mỗi nhóm = 100,0000; mọi HHI trong [0; 10.000]; HHI theo giá trị tính lại bằng pandas cho 4 nhóm (N03, Hóa chất, Khí y tế, N09) khớp.

| Nhóm cấp 2 | Lần trúng 36T | Nhà thầu | Top 5 theo giá trị (%) | HHI giá trị | HHI giá trị bỏ TBMT top 10 | HHI lần trúng |
|---|---:|---:|---:|---:|---:|---:|
| Hóa chất, sinh phẩm xét nghiệm | 322.546 | 1.135 | 25,0 | 260 | 260 | 209 |
| N07 | 83.844 | 1.051 | 17,3 | 122 | 122 | 89 |
| Chưa phân loại | 122.913 | 2.129 | 18,0 | 109 | 76 | 32 |
| Máy, thiết bị y tế | 34.041 | 1.351 | 19,7 | 141 | 141 | 40 |
| N06 | 29.628 | 705 | 12,4 | 100 | 100 | 74 |
| N03 | 57.207 | 1.123 | 99,4 | **9.563** | 82 | 100 |
| N02 | 28.267 | 794 | 97,5 | **8.020** | 243 | 128 |
| Đồ vải, trang phục | 7.224 | 508 | 99,6 | **9.862** | 524 | 251 |
| N08 | 11.081 | 744 | 87,7 | **7.100** | 215 | 70 |
| Khác | 4.413 | 372 | 96,7 | **5.930** | 230 | 165 |
| N09 | 286 | 110 | 85,4 | **5.220** | 5.220 | 204 |
| Khí y tế | 1.680 | 142 | 70,7 | 1.412 | 1.412 | 722 |
| N01 | 15.934 | 735 | 63,2 | 1.220 | 174 | 117 |

(7 nhóm còn lại, HHI giá trị từ 126 đến 458 và HHI lần trúng từ 47 đến 194: xem T3.1.)

**Ngưỡng diễn giải HHI** (tra và trích nguồn, không tự đặt): Bộ Tư pháp Hoa Kỳ (Antitrust Division, trang "Herfindahl-Hirschman Index"): thị trường có HHI từ **1.000 đến 1.800** là tập trung vừa (*moderately concentrated*), trên **1.800** là tập trung cao (*highly concentrated*), theo Hướng dẫn sáp nhập 2023 của DOJ và FTC, mục 2.1. Việt Nam: Nghị định 35/2020/NĐ-CP, Điều 2 khoản 4 định nghĩa "tổng bình phương mức thị phần" (cách tính HHI); Điều 14 khoản 2 điểm b, c dùng mốc **1.800** (và biên độ tăng 100) để quyết định tập trung kinh tế được thực hiện hay phải thẩm định chính thức. Ngưỡng này áp cho thẩm định tập trung kinh tế trên "thị trường liên quan", **không phải** nhóm hàng cấp 2 của đồ án; tôi chỉ dùng làm thang tham chiếu, không kết luận pháp lý.

Diễn giải: theo **số lần trúng**, cả 20 nhóm đều có HHI dưới 1.000 (cao nhất Khí y tế 722), tức nguồn cung phân tán giữa hàng trăm đến hơn hai nghìn nhà thầu; top 5 nhà thầu chiếm từ 7% (Máy, thiết bị y tế… và "Chưa phân loại") đến 52% (Khí y tế) số lần trúng. Theo **giá trị theo định nghĩa**, 6 nhóm vượt 1.800 (N03, Đồ vải, N02, N08, Khác, N09) và 2 nhóm ở mức 1.000–1.800 (Khí y tế, N01), nhưng trừ N09 và Khí y tế, các nhóm này đổi hẳn khi bỏ thông báo thầu `IB2300386139`: bỏ TBMT đó, chỉ N09 (5.220; 286 lần trúng, tổng 7,7 tỷ) và Khí y tế (1.412) còn ≥ 1.000. Không kết luận nhóm nào "tập trung" từ HHI giá trị khi chưa duyệt các dòng lớn.
Giới hạn: nhà thầu là đơn vị trúng thầu (nhà phân phối), không phải hãng sản xuất; không gộp nhà thầu cùng tập đoàn; thị phần theo giá trị bị chi phối bởi vài dòng lớn; nhóm nhỏ (N09: 286 lần trúng) có HHI không ổn định.

## 5. T4 — Độ phân tán giá P75/P25 (36 tháng, dòng sạch)

- **Số đủ điều kiện** (≥ 10 dòng sạch): (a) **308/433 cặp** (loại hàng, đơn vị gốc), 125 bị loại; (b) **11.683/46.448 sản phẩm**, 34.765 bị loại.
- Nhóm cấp 1 của cặp lấy từ loại hàng (đổi tên cấp 2 sang cấp 1), của sản phẩm lấy từ `v_tra_cuu_gia.nhom_cap_1`.

| Nhóm cấp 1 | (a) số cặp | (a) trung vị P75/P25 | (b) số sản phẩm | (b) trung vị P75/P25 |
|---|---:|---:|---:|---:|
| Hóa chất, sinh phẩm xét nghiệm | 185 | 1,92 | 5.083 | 1,05 |
| Máy, thiết bị y tế | 12 | 1,49 | 236 | 1,18 |
| Vật tư y tế | 58 | 1,53 | 4.218 | 1,07 |
| Vật tư, vật phẩm khác | 53 | 1,51 | 2.146 | 1,14 |
| **Tất cả** | **308** | **1,65** (P25–P75 của các cặp: 1,35–2,28) | **11.683** | **1,07** (1,00–1,21) |

**So (a) với (b) trong cùng cặp** (211 cặp có ≥ 2 sản phẩm đủ điều kiện): trung vị tỷ số của cặp 1,79; trung vị tỷ số của các sản phẩm trong cặp 1,12; tỷ lệ (a)/(b) trung vị **1,49**; tỷ số cặp lớn hơn tỷ số sản phẩm ở 206/211 cặp. Riêng hóa chất: 1,97 so với 1,05 (tỷ lệ 1,82; 132/135 cặp).

Diễn giải: giá của một sản phẩm cụ thể rất ổn định (khoảng giữa P25–P75 chỉ chênh khoảng 7% theo trung vị), trong khi trong một loại hàng cùng đơn vị khoảng đó rộng khoảng 65–80%; phần lớn độ phân tán là do trộn nhiều sản phẩm và hãng khác nhau trong một loại hàng, đặc biệt ở hóa chất. Nói cách khác, so giá phải xuống mức sản phẩm hoặc hãng thì khoảng giá mới hẹp.
Giới hạn: (b) chỉ gồm sản phẩm có ≥ 10 lần trúng sạch (25% số sản phẩm có dòng sạch), thiên về hàng bán nhiều; cả (a) và (b) gồm biến động theo thời gian trong 36 tháng; sản phẩm có nhiều mã model chưa được lọc.

## 6. T5 — Chênh giá theo nhóm nước sản xuất (36 tháng, dòng sạch)

- **Số đủ điều kiện**: **235/433 cặp** có ≥ 2 nhóm nước (khác "Chưa xác định") với mỗi nhóm ≥ 3 dòng sạch; 198 bị loại (4 cặp không nhóm nào đủ 3 dòng, phần còn lại chỉ có 1 nhóm đủ). Chỉ 0,65% dòng sạch có nhóm "Chưa xác định".
- Tỷ số = trung vị nhóm / trung vị mọi dòng sạch của cặp.

| Nhóm nước | Số cặp | Trung vị tỷ số | P25–P75 | Số cặp nhóm đắt hơn / rẻ hơn trung vị cặp |
|---|---:|---:|---|---|
| G7 | 173 | **1,097** | 1,000–1,420 | 117 / 37 |
| Khác | 164 | 1,002 | 0,806–1,568 | 82 / 78 |
| Việt Nam | 86 | 0,993 | 0,830–1,074 | 34 / 45 |
| EU ngoài G7 | 121 | 0,991 | 0,823–1,303 | 51 / 63 |
| Trung Quốc | 173 | **0,934** | 0,735–1,046 | 53 / 110 |

Diễn giải: hàng G7 có trung vị giá cao hơn khoảng 10% so với trung vị cặp, hàng Trung Quốc thấp hơn khoảng 7%; Việt Nam, EU ngoài G7 và "Khác" gần mức trung vị. Đây là quan sát, **không phải nhân quả**: trong một loại hàng, các nước thường cung cấp những sản phẩm và phân khúc khác nhau.
Giới hạn: nhóm nước không phải phân nhóm theo Thông tư 57/2025; ngưỡng chỉ ≥ 3 dòng mỗi nhóm nên trung vị nhóm nhỏ còn nhiễu; khoảng P25–P75 rộng (0,735–1,046 ở Trung Quốc).

## 7. T6 — Giá theo số lượng mua (36 tháng, dòng sạch)

- **Số đủ điều kiện**: 46.448 sản phẩm có dòng sạch; 34.765 bị loại vì < 10 dòng; 83 bị loại vì số lượng có < 3 giá trị khác nhau; **11.600 đủ điều kiện**; **956 không tính được hệ số** (giá không đổi trong 36 tháng, tương quan không xác định), còn **10.644 sản phẩm có hệ số**. Dòng có `so_luong` ≤ 0 hoặc rỗng không dùng.
- Hệ số Spearman giữa số lượng và giá theo đơn vị gốc, hạng trung bình khi trùng; SQL (`corr` trên hạng) khớp pandas (11.600; 956; 3.222; 859).

| Chỉ số | Giá trị |
|---|---|
| Trung vị hệ số | **−0,137** |
| Sản phẩm có hệ số ≤ −0,3 | 3.222 (**30,27%**) |
| Sản phẩm có hệ số ≥ 0,3 | 859 (**8,07%**) |
| Theo nhóm: Vật tư y tế (3.471 sp) | trung vị −0,237; 41,52% ≤ −0,3; 5,59% ≥ 0,3 |
| Hóa chất, sinh phẩm (4.943 sp) | trung vị −0,058; 20,68% ≤ −0,3; 10,22% ≥ 0,3 |
| Vật tư, vật phẩm khác (2.038 sp) | trung vị −0,193; 35,23% ≤ −0,3; 6,82% ≥ 0,3 |
| Máy, thiết bị y tế (192 sp) | trung vị −0,127; 21,35% ≤ −0,3; 10,94% ≥ 0,3 |

Diễn giải: giá có xu hướng giảm khi mua nhiều (cùng một sản phẩm), rõ nhất ở vật tư y tế (41,5% sản phẩm có hệ số ≤ −0,3, so với 5,6% hệ số ≥ 0,3), yếu ở hóa chất. Mua nhiều chưa hẳn rẻ hơn: 61,7% sản phẩm có hệ số trong khoảng (−0,3; 0,3).
Giới hạn: tương quan, không phải nhân quả (số lượng lớn thường đi cùng đơn vị mua, vùng, thời điểm khác nhau); 956 sản phẩm giá không đổi bị bỏ khỏi trung vị (tính chúng là 0 thì trung vị tiến gần 0 hơn); số lượng là của gói thầu theo đơn vị đã chuẩn hóa.

## 8. Kiểm tra đã chạy

| Kiểm | Kết quả |
|---|---|
| T1: tổng lần trúng theo tháng = số dòng fact | 1.031.433 = 1.031.433 |
| T2: tổng tỷ trọng = 100% | lần trúng 100,000000; giá trị 100,000000 |
| T3: thị phần mỗi nhóm cộng = 100% và HHI trong [0; 10.000] | 20/20 nhóm: tổng thị phần 100,0000; HHI nhỏ nhất 32, lớn nhất 9.862 |
| T3, T4(b), T6, T0 tính lại độc lập bằng pandas (`kiem_doc_lap.py`) | KHỚP: HHI 4 nhóm; 11.683 sản phẩm và trung vị 1,07; T6 11.600 / 956 / 3.222 / 859; top 10 = 88,64% |
| Số bị loại theo từng ngưỡng | T3 0/20 nhóm; T4 125 cặp và 34.765 sản phẩm; T5 198 cặp; T6 34.765 + 83 + 956 sản phẩm |
| Không chạy `pytest`, không chạy Gold | đúng yêu cầu task |

## 9. Đề xuất visual cho trang "Tổng quan" (không dùng tiêu đề dạng câu hỏi)

Mọi measure giá dùng cửa sổ 36 tháng tính từ ngày mốc, so giá bên trong cặp (loại hàng, đơn vị gốc) hoặc sản phẩm; mọi giá trị ghi "ước tính, không phải giá trị hợp đồng".

1. **Thẻ tổng (T1.1)**: năm thẻ — Lần trúng, Đơn vị mua, Nhà thầu, Sản phẩm định danh, Giá trị ước tính; ghi chú dưới thẻ giá trị "bỏ dòng cờ giá; chưa loại TBMT IB2300386139". Measure: `Lần trúng` (số dòng fact), `Đơn vị mua` (DISTINCTCOUNT buyer_key bỏ −1), `Nhà thầu` (bỏ −1), `Sản phẩm định danh`, `Giá trị ước tính` = tổng `gia_tri_uoc_tinh` với `price_flag` ngoài {price_outlier, suspected_total}.
2. **Quy mô theo tháng (T1.2)**: biểu đồ cột (lần trúng) + đường (đơn vị mua, trục phụ) trục `dim_thoi_gian[nam_thang]`; giá trị ước tính theo tháng ở một biểu đồ cột riêng kèm measure `Giá trị bỏ TBMT top 10` để tháng 09/2024 không phá thang. Measure thêm: `Giá trị ước tính (bỏ TBMT top 10)`.
3. **Cơ cấu nhóm hàng (T2)**: cột ngang 100% theo nhóm cấp 2 (hoặc cấp 1 với drill xuống cấp 2), hai ô cạnh nhau: tỷ trọng lần trúng và tỷ trọng giá trị; sắp theo giá trị. Measure: `% lần trúng`, `% giá trị ước tính` (ALLSELECTED), `Số lần trúng`. Luôn hiện nhóm "Chưa phân loại" (14,33% lần trúng).
4. **Tập trung nguồn cung (T3)**: cột ngang theo nhóm cấp 2 với `HHI theo lần trúng` (và `HHI theo giá trị` ở chế độ đổi qua lại), đường tham chiếu 1.000 và 1.800 (Analytics), tooltip: số nhà thầu, top 5 (%). Measure: `Thị phần nhà thầu (lần trúng)`, `HHI lần trúng` = SUMX(nhà thầu, (100 × thị phần)^2) trong ngữ cảnh nhóm và cửa sổ 36 tháng, `HHI giá trị`, `Top 5 nhà thầu %`, `Số nhà thầu`. Ghi chú: HHI của hướng dẫn cạnh tranh, dùng làm thang tham chiếu.
5. **Độ phân tán giá (T4)**: cột cụm theo nhóm cấp 1, hai cột mỗi nhóm: trung vị P75/P25 theo cặp (loại hàng, đơn vị gốc) và theo sản phẩm. Measure: `Tỷ số P75/P25` (từ `v_tra_cuu_loai_hang` có ≥ 10 dòng sạch và từ `v_tra_cuu_gia`; cần cửa sổ 36 tháng nên tính trên fact), `Trung vị tỷ số theo nhóm` (MEDIANX trên bảng cặp/sản phẩm), `Số cặp`, `Số sản phẩm`.
6. **Chênh giá theo nhóm nước (T5)**: cột ngang theo nhóm nước, giá trị `Trung vị tỷ số nhóm/cặp`, đường tham chiếu 1,0, tooltip số cặp. Measure: `Tỷ số trung vị nhóm / cặp`, `Số cặp đủ điều kiện` (≥ 2 nhóm, mỗi nhóm ≥ 3 dòng sạch). Ghi chú "quan sát, không phải nhân quả; nhóm nước không phải phân nhóm TT 57/2025".

T6 (Spearman theo từng sản phẩm) nặng cho DAX nên đề xuất giữ ở báo cáo, không đặt lên trang; nếu cần, tính sẵn ở Gold (việc sau code freeze).

## 10. Việc cần chủ dự án quyết hoặc làm tiếp

1. **Xem tender `IB2300386139`** (bảng ở mục 1) và quyết loại hay giữ khỏi mọi bảng giá trị; trang Power BI cần một chú thích hoặc bộ lọc tương ứng.
2. **Gold nên có cách bắt loại sai số này** (cờ giá chưa áp cho dòng chưa định danh): ghi vào danh sách hạn chế, không làm trước code freeze.
3. Sau lượt Task Scheduler 06/12 và lượt chốt 13/12, chạy lại `chay_dap_an.py` và `kiem_doc_lap.py` rồi cập nhật báo cáo.

## 11. Nguồn

Trang đã mở cho ngưỡng HHI:
- U.S. Department of Justice, Antitrust Division, "Herfindahl-Hirschman Index": https://www.justice.gov/atr/herfindahl-hirschman-index (đã mở; HHI 1.000–1.800 tập trung vừa, trên 1.800 tập trung cao, dẫn Merger Guidelines §2.1, 2023).
- U.S. DOJ, 2023 Merger Guidelines, mục 2.1 (Guideline 1): https://www.justice.gov/atr/merger-guidelines/applying-merger-guidelines/guideline-1 (đã mở; ghi chú về ngưỡng 1.000/1.800 và biên 100 từ bản 1982). Bản PDF của FTC, "Merger Guidelines 2023" (https://www.ftc.gov/system/files/ftc_gov/pdf/2023_merger_guidelines_final_12.18.2023.pdf): tôi chỉ thấy đoạn trích trong kết quả tìm kiếm, **chưa mở**.
- Nghị định 35/2020/NĐ-CP (Điều 2 khoản 4, Điều 14 khoản 2): đọc toàn văn qua bản đăng lại https://vnlawfirm.vn/van-ban/nghi-dinh-35-2020-nd-cp-huong-dan-luat-canh-tranh (trang của hãng luật, **không phải cổng pháp luật chính thức**; cần đối chiếu cổng chính thức trước khi trích trong báo cáo). Có thông tin Nghị quyết 66.18/2026/NQ-CP điều chỉnh các ngưỡng thông báo tập trung kinh tế từ 01/07/2026 (chỉ thấy trong kết quả tìm kiếm, chưa mở, chưa kiểm xem có đổi ngưỡng HHI 1.800 không).

## 12. File

`dap_an_tong_quan.sql` (T0–T6, 18 câu lệnh), `chay_dap_an.py` (chạy chỉ đọc, ghi `dap_an_tong_quan_ketqua.txt`), `kiem_doc_lap.py` và `kiem_doc_lap_ketqua.txt`, `REPORT.md`. Chạy lại: `PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tong_quan/chay_dap_an.py` (và `kiem_doc_lap.py`). Trên Windows có thể chạy `dap_an_tong_quan.sql` bằng `psql -f`.
