# Đo nhu cầu bảng cầu nối Gold (nhà thầu, địa điểm)

Chỉ đọc Silver run `20261031_222552_210629` (1.001.706 dòng). Script: `reports/gold_prep/measure_bridges.py`; số liệu máy đọc: `summary.json`. Chưa sửa config/src/dữ liệu.

Quy ước: số phần tử = độ dài mảng JSON; "phân biệt" = sau list_distinct. Giá trị ước tính = `quantity × unit_price`, chỉ khi cả hai > 0 (1.000.134 dòng, 99,84%); tỷ trọng giá trị tính trên tổng giá trị của các dòng này. Giá trị ước tính **không** phải giá trúng thầu của hợp đồng: một số dòng có thể là tổng chứ không phải đơn giá (xem cờ `suspected_total`, hiếm).

Trạng thái chuỗi JSON (số dòng): sc_state: ok=1.001.705, null=1; sn_state: ok=1.001.705, null=1; lo_state: ok=1.001.706. NULL/không hợp lệ được tính vào nhóm 0 phần tử.

## 1. Nhà thầu

Số phần tử `supplier_codes_raw` mỗi dòng:

| Số phần tử | Số dòng | % |
|---|---:|---:|
| 0 | 1 | 0,00% |
| 1 | 1.001.705 | 100,00% |
| 2 | 0 | 0,00% |
| >=3 | 0 | 0,00% |

Số phần tử `supplier_names_raw` mỗi dòng:

| Số phần tử | Số dòng | % |
|---|---:|---:|
| 0 | 1 | 0,00% |
| 1 | 1.001.705 | 100,00% |
| 2 | 0 | 0,00% |
| >=3 | 0 | 0,00% |

- Dòng có số mã ≠ số tên: **0** (0,00%); trong đó mã > tên: 0, mã < tên: 0.
- Dòng có mã lặp trong cùng danh sách: **0** (0,00%). Dòng có ≥ 2 mã phân biệt: 0.
- Số mã nhà thầu phân biệt toàn tập: **2.711** (sau lower+trim: 2.711); phần tử mã rỗng: 0.
- Kiểm tra chéo trên chuỗi thô: dòng `supplier_codes_raw` chứa dấu phẩy = 0; `supplier_names_raw` chứa dấu phẩy giữa hai phần tử = 0.
- Dòng có đúng 1 mã nhưng tên chứa "liên danh": 61.058 (liên danh có thể bị gom về 1 mã, bảng cầu nối theo mã không tách được thành viên).
- Quy mô nếu làm bảng cầu nối (dòng, nhà thầu): 1.001.705 phần tử; 1.001.705 cặp phân biệt.

## 2. Địa điểm (`locations_raw`)

Khóa phần tử (đếm theo toàn bộ phần tử): `[districtCode, districtName, provCode, provName]` = 1.007.782; `[provCode, provName]` = 56.067; `[districtCode, districtName, provCode, provName, wardCode, wardName]` = 841.

5 mẫu (chọn theo hash(source_id), dòng có ≥ 1 phần tử):

- `37f2c524-6acf-4a8a-97d8-6a97f5992ce2`: `[{"provCode": "96", "provName": "Tỉnh Cà Mau", "districtCode": "31843", "districtName": "Xã Hồng Dân"}]`
- `46ae756e-5559-40a3-be1b-d76e6695242c`: `[{"provCode": "701", "provName": "TP. Hồ Chí Minh", "districtCode": "70125", "districtName": "Quận Gò Vấp"}]`
- `fd368e45-b8d5-4fc5-a803-6cd1859b9f0d`: `[{"provCode": "101", "provName": "Thành phố Hà Nội", "districtCode": "10107", "districtName": "Quận Hai Bà Trưng"}]`
- `57bf87c0-323c-4c7e-8938-cd02c02a3207`: `[{"provCode": "817", "provName": "Tỉnh Trà Vinh", "districtCode": "81701", "districtName": "Thành phố Trà Vinh"}]`
- `9522337a-a1c9-420b-b4b0-7dacd33068cf`: `[{"provCode": "701", "provName": "TP. Hồ Chí Minh", "districtCode": "70125", "districtName": "Quận Gò Vấp"}]`

Mỗi phần tử là một object {provCode, provName, districtCode, districtName}: cấp tỉnh + cấp huyện; một dòng có thể có nhiều phần tử.

Số tỉnh phân biệt (theo `provCode`) mỗi dòng:

| Số tỉnh | Số dòng | % |
|---|---:|---:|
| 0 | 417 | 0,04% |
| 1 | 1.000.445 | 99,87% |
| 2 | 843 | 0,08% |
| >=3 | 1 | 0,00% |

Số phần tử địa điểm mỗi dòng (gồm cả huyện):

| Số phần tử | Số dòng | % |
|---|---:|---:|
| 0 | 417 | 0,04% |
| 1 | 984.843 | 98,32% |
| 2 | 11.189 | 1,12% |
| >=3 | 5.257 | 0,52% |

- Số tỉnh phân biệt toàn tập: **99** theo provCode (73 theo provName); mã tỉnh ứng với > 1 tên: 6; phần tử provCode rỗng: 0.
- Hai hệ mã tỉnh cùng tồn tại: mã 3 chữ số (vd 101 Hà Nội; 65 mã, 719.123 dòng) và mã 2 chữ số (vd 01 Hà Nội; 34 mã, 282.166 dòng); dòng trộn cả hai hệ: 0. Vì vậy số tỉnh theo provCode (99) cao hơn số tên: chuẩn hóa tên (bỏ tiền tố, gộp hoà/hòa) còn **67** giá trị, gồm cả "Toàn quốc" (239 dòng) và "Ngoài lãnh thổ Việt Nam" (232 dòng). Mã 2 chữ số nhiều khả năng là hệ sau sáp nhập tỉnh 2025 (suy từ tên, chưa kiểm nguồn); hai hệ chưa được ánh xạ về hệ cũ — cần bảng ánh xạ nếu Gold muốn một khóa tỉnh duy nhất.
- Dòng ≥ 2 tỉnh theo tên chuẩn hóa: 844; dòng ≥ 2 mã nhưng chỉ 1 tên (cùng tỉnh, khác mã/ khác viết): 0.
- Số huyện phân biệt (districtCode): 1.470. Dòng có nhiều phần tử hơn số tỉnh phân biệt (nhiều huyện cùng tỉnh): 15.794.
- Quy mô nếu làm bảng cầu nối (dòng, tỉnh): 1.002.165 cặp phân biệt (phần tử thô: 1.064.690).
- 10 tỉnh nhiều dòng nhất (theo tên chuẩn hóa): hà nội (203.627); hồ chí minh (156.719); nghệ an (37.616); cần thơ (34.814); đà nẵng (28.530); thanh hóa (27.401); thái nguyên (23.172); quảng ninh (22.861); hà tĩnh (16.365); bắc ninh (16.181).

## 3. Tỷ trọng theo giá trị ước tính

Tổng giá trị ước tính (dòng có quantity, unit_price > 0): 2.414.504.938.629.931.

| Nhóm | Số dòng | % dòng | Dòng có giá trị | Giá trị | % giá trị |
|---|---:|---:|---:|---:|---:|
| ≥ 2 phần tử mã nhà thầu | 0 | 0,00% | 0 | 0 | 0,00% |
| ≥ 2 mã nhà thầu phân biệt | 0 | 0,00% | 0 | 0 | 0,00% |
| ≥ 2 tỉnh phân biệt | 844 | 0,08% | 844 | 439.652.129.740 | 0,02% |
| cả hai (mã phân biệt ≥ 2 và ≥ 2 tỉnh) | 0 | 0,00% | 0 | 0 | 0,00% |

### 10 dòng mẫu: ≥ 2 nhà thầu (hash(source_id), chỉ dòng có giá trị)

| source_id | nhà thầu / tỉnh | quantity | unit_price | giá trị ước tính |
|---|---|---:|---:|---:|
| (không có dòng nào) | | | | |

### 10 dòng mẫu: ≥ 2 tỉnh

| source_id | nhà thầu / tỉnh | quantity | unit_price | giá trị ước tính |
|---|---|---:|---:|---:|
| e73ecfaf-1b78-466c-90eb-0d2328aa0cff | [101 Thành phố Hà Nội. 225 Tỉnh Quảng Ninh] | 300 | 13.000 | 3.900.000 |
| ecfce269-865d-4d23-80f5-a19bb51c2590 | [701 TP. Hồ Chí Minh. 101 Thành phố Hà Nội] | 2 | 730.000.000 | 1.460.000.000 |
| d75780d3-7569-4c8e-813f-602029c5013c | [101 Thành phố Hà Nội. 101 Thành phố Hà Nội. 103 Thành phố Hải Phòng] | 1 | 198.000.000 | 198.000.000 |
| 0ee2ee7a-8623-4659-99d5-fdfa4b183e74 | [101 Thành phố Hà Nội. 225 Tỉnh Quảng Ninh] | 9840 | 14.500 | 142.680.000 |
| 10f99f83-5c81-41ef-b789-669584da4d72 | [01 Thành phố Hà Nội. 79 Thành phố Hồ Chí Minh] | 11 | 61.500.000 | 676.500.000 |
| 8494e8ae-32e7-40f3-9680-130dffede7c6 | [101 Thành phố Hà Nội. 225 Tỉnh Quảng Ninh] | 5000 | 2.500 | 12.500.000 |
| fe17b51a-61b8-45af-b43d-3a833e9bd345 | [01 Thành phố Hà Nội. 79 Thành phố Hồ Chí Minh] | 1 | 118.000.000 | 118.000.000 |
| 839a2f70-0ab6-4936-a791-90d970c772ab | [101 Thành phố Hà Nội. 225 Tỉnh Quảng Ninh] | 252 | 44.605 | 11.240.460 |
| 743d839c-f3d0-4263-af75-fe26de4dc5ac | [101 Thành phố Hà Nội. 701 TP. Hồ Chí Minh] | 1 | 285.600.000 | 285.600.000 |
| aa40c767-651f-45f7-b2f2-b7be59471229 | [01 Thành phố Hà Nội. 79 Thành phố Hồ Chí Minh] | 1 | 21.000.000 | 21.000.000 |


## 4. Đề xuất giữ/bỏ (chủ dự án quyết)

Đề xuất chưa phải quyết định; dựa trên số ở trên.

- **bridge_supplier — đề xuất BỎ.** 1.001.705/1.001.706 dòng có đúng 1 mã, 0 dòng có ≥ 2 mã, 0 dòng mã/tên lệch số, 0 dòng mã lặp; cầu nối sẽ có 1.001.705 cặp = đúng số dòng, không thêm thông tin. Thay bằng `supplier_code` (FK) + `dim_supplier` (2.711 mã phân biệt) ngay trong fact. 1 dòng không có mã nhà thầu → NULL/'unknown'. Lưu ý: 61.058 dòng là liên danh nhưng chỉ có 1 mã (nguồn không tách thành viên) — bỏ cầu nối không làm mất gì có sẵn trong Silver, nhưng phân tích theo từng thành viên liên danh không làm được từ dữ liệu này. Tên nhà thầu của cùng một mã có thể khác nhau giữa các dòng (chưa đo ở báo cáo này).
- **bridge_location — đề xuất BỎ ở cấp tỉnh** (giữ cột tỉnh trong dim_location/fact). Chỉ 844 dòng (0,08%) có ≥ 2 tỉnh, chiếm 0,02% giá trị ước tính; 417 dòng không có tỉnh. Cách xử lý dòng ≥ 2 tỉnh để chủ dự án chọn: (a) lưu tỉnh đầu tiên + cờ `multi_province`; (b) lưu NULL/"nhiều tỉnh" + cờ; (c) giữ cầu nối chỉ cho 844 dòng này (phức tạp hơn lợi ích). Nếu cần cấp huyện: 16.446 dòng (1,64%) có ≥ 2 phần tử, phần lớn cùng tỉnh — đây là lý do chính nếu muốn giữ cầu nối huyện.
- Việc khác cần quyết trước khi dựng dim_location: thống nhất hai hệ mã tỉnh (3 chữ số cũ / 2 chữ số sau sáp nhập) và xử lý "Toàn quốc", "Ngoài lãnh thổ Việt Nam".
- Ngưỡng "nhỏ" do chủ dự án đặt; script không tự đặt ngưỡng.

## Hạn chế

- Giá trị ước tính dùng `unit_price` thô, chưa loại `price_outlier`/`suspected_total`, chưa quy đổi đơn vị; chỉ dùng để ước tỷ trọng.
- "Nhà thầu" đếm theo mã trong mảng JSON; chưa kiểm tra mã trùng giữa các thông báo hay mã có/không tiền tố `vn`.
- Mẫu 10 dòng chọn theo hash, chưa soát tay.

## Tóm tắt các khảo sát tiếp theo (2026-11-08)

Cùng Silver run `20261031_222552_210629`; chỉ đọc. Chi tiết ở các file riêng (không ghi đè phần A, B ở trên).

- **Mức thanh toán BHYT** — `BHYT_PAYMENT.md`, `bhyt_payment_items.csv`, `bhyt_payment_samples.csv`, script `bhyt_payment.py`. 20 mục có mức; khớp mức mục bằng cụm danh từ đầu của tên mục (mở rộng cách khớp của `product_groups`, chưa có trong pipeline): 12.277 dòng gán (không trùng giữa mục), 14.544 dòng chứa cụm của ≥1 mục. Mẫu 5 dòng/mục cho thấy khớp lẫn mặt hàng ở N06.02.010, N06.04.053, N06.04.054 (khớp vai: 5/5 mẫu là vít/neo), N06.06.090, và máy có khử/phá rung lẫn vào N07.01.401/.403; N07.01.404 không gán được dòng nào; N06.06.090 không có dòng cùng đơn vị. Mục khớp tốt trên mẫu: các stent .020/.030/.050/.080, khớp háng .051/.052, thủy tinh thể, máy tạo nhịp 2 buồng. Độ chính xác khớp cấp mục chưa đo; chủ dự án soát mẫu.
- **Hạ tầng Gold** — `GOLD_INFRA.md`. Repo không có Dockerfile/compose; container hiện tại là sandbox Hermes (PID 1 `sleep infinity`, `/project` là bind 9p từ `D:\`), không có cron/psql. Đề xuất compose riêng (`postgres` + `pipeline`, named volume, cổng `127.0.0.1:5432`, mật khẩu trong `.env`). `INSTALL postgres; LOAD postgres;` trong DuckDB 2.0.0 **thành công**; `ATTACH` tới server không tồn tại lỗi connection refused (nguyên văn trong file). Tên service không phân giải từ sandbox Hermes (khác mạng) → dùng `host.docker.internal:5432`. Cron không bù lịch khi máy tắt. Phải sửa lỗi đường dẫn checkpoint của crawler (phần B) trước khi bật cron.
- **Độ phủ giá tham khảo 12 tháng** — `REFERENCE_PRICE_COVERAGE.md`, `reference_price_coverage.json`, script `reference_price_coverage.py`. Mốc 2026-10-17, cửa sổ (2025-10-17, 2026-10-17], 260.610 dòng identified có giá > 0. (a) `comparison_key`: 113.508 sản phẩm; ≥3 kết quả 20.263 sản phẩm (17,85%) chiếm 58,28% dòng; ≥5: 10.159 (8,95%), 45,23% dòng; ≥3 đơn vị mua khác nhau: 18.245 sản phẩm, 55,24% dòng. (b) `manufacturer_key|model_loose|base_unit`: 112.837 sản phẩm; ≥3: 18,01% sản phẩm, 58,58% dòng; ≥5: 9,04%, 45,51%. (c) nhóm cấp 1+2: 20 nhóm, mọi nhóm ≥5 kết quả (chỉ là ngữ cảnh, 16,27% dòng trong cửa sổ thuộc 'Chưa phân loại').
