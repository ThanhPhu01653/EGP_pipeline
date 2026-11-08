# Mức thanh toán BHYT (Phụ lục 01) so với đơn giá Silver

Chỉ đọc Silver run `20261031_222552_210629` (1.001.706 dòng). Script `reports/gold_prep/bhyt_payment.py`; số máy đọc `bhyt_payment_summary.json`; bảng `bhyt_payment_items.csv`, mẫu `bhyt_payment_samples.csv`. Chưa sửa config/src/dữ liệu.

## Cách khớp (đọc trước khi dùng số)

- Dùng cách khớp của `product_groups` (tách từ + khớp cụm liên tiếp trên `equipment_name`), mở xuống cấp mục: cụm khớp của mục = cụm danh từ đầu của tên mục (`alternatives()[0]` trong `build_product_group_rules.py`). `product_groups` hiện chỉ gán nhóm (N01–N09), **không** gán từng mục; phần gán mục là bước ghép thêm của khảo sát này, chưa có trong pipeline.
- Mỗi dòng gán cho mục có cụm khớp dài nhất (xét cả 351 mục); nhiều mục cùng độ dài tốt nhất → dòng 'mơ hồ', không gán. 'Khớp chồng' = mọi dòng chứa cụm của mục (một dòng có thể thuộc nhiều mục).
- Giá: chỉ dòng `unit_price > 0`; đơn giá thô chưa lọc `price_outlier`. 'Cùng đơn vị' = `unit_compare` (chữ thường) nằm trong cột `don_vi_tinh` của Phụ lục (Cái/Bộ/Hệ thống). Mức thanh toán là số tiền cho 1 stent/1 bộ/1 thủy tinh thể…; chỉ so được với đơn giá khi đơn vị Silver cùng loại.
- Độ chính xác của việc khớp mục **chưa đo**; các dòng mẫu dưới đây để chủ dự án soát.

Tổng: 20 mục có mức thanh toán; 12.277 dòng được gán cho các mục này (không trùng lặp giữa mục); 14.544 dòng chứa cụm của ít nhất một mục (khớp chồng, hợp); 18.747 tên thiết bị mơ hồ giữa nhiều mục (mọi mục, không chỉ 20 mục này).

## Bảng tổng hợp

| Mã | Mục (rút gọn) | Mức (đồng) / ĐV Phụ lục | Dòng gán | Khớp chồng | Mơ hồ | Top 3 unit_compare (dòng giá>0) | Cùng ĐV: n, trung vị, % > mức | Mọi ĐV: trung vị, % > mức |
|---|---|---|---:|---:|---:|---|---|---|
| N06.02.010 | Stent động mạch vành loại thường (không phủ t ⚠cụm chung | 20.000.000 / Cái | 128 | 645 | 5 | cái 126, gói 2 | 126, 39.680.000, 94,4% | 39.500.000, 93,0% |
| N06.02.020 | Stent động mạch vành phủ thuốc các loại, các  | 36.000.000 / Cái | 512 | 512 | 0 | cái 511, bộ 1 | 511, 38.300.000, 65,8% | 38.300.000, 65,8% |
| N06.02.030 | Stent động mạch thận các loại, các cỡ | 20.000.000 / Cái | 57 | 57 | 0 | cái 57 | 57, 17.900.000, 17,5% | 17.900.000, 17,5% |
| N06.02.040 | Stent động mạch chi các loại, các cỡ | 20.000.000 / Cái | 79 | 79 | 0 | cái 79 | 79, 29.900.000, 91,1% | 29.900.000, 91,1% |
| N06.02.050 | Stent động mạch cảnh các loại, các cỡ | 30.000.000 / Cái | 118 | 118 | 0 | cái 118 | 118, 26.500.000, 4,2% | 26.500.000, 4,2% |
| N06.02.060 | Stent graft động mạch chủ ngực các loại, các  | 260.000.000 / Cái | 79 | 79 | 0 | cái 51, bộ 26, hộp 1 | 51, 265.000.000, 56,9% | 265.000.000, 69,2% |
| N06.02.070 | Stent graft động mạch chủ bụng các loại, các  | 280.000.000 / Cái | 76 | 76 | 0 | cái 52, bộ 21, (NULL) 1 | 52, 285.000.000, 50,0% | 290.000.000, 60,0% |
| N06.02.080 | Stent nội mạch làm thay đổi hướng dòng chảy c | 220.000.000 / Cái | 59 | 59 | 0 | cái 59 | 59, 176.000.000, 6,8% | 176.000.000, 6,8% |
| N06.02.090 | Khung giá đỡ (stent có màng bọc, cover stent) | 70.000.000 / Cái | 1.833 | 2.133 | 28 | cái 1.766, bộ 66, (NULL) 1 | 1.766, 37.400.000, 9,7% | 37.500.000, 12,9% |
| N06.03.010 | Thủy tinh thể nhân tạo các loại, các cỡ ⚠cụm chung | 3.000.000 / Cái | 2.383 | 2.387 | 0 | cái 2.253, (NULL) 67, ống 25 | 2.253, 3.000.000, 42,3% | 3.000.000, 41,5% |
| N06.04.051 | Khớp háng toàn phần các loại, các cỡ | 45.000.000 / Bộ | 2.869 | 2.869 | 0 | bộ 2.821, cái 45, (NULL) 3 | 2.821, 64.000.000, 96,1% | 63.960.000, 95,5% |
| N06.04.052 | Khớp háng bán phần các loại, các cỡ | 35.000.000 / Bộ | 1.753 | 1.753 | 0 | bộ 1.721, cái 30, (NULL) 2 | 1.721, 43.200.000, 90,3% | 43.110.000, 90,0% |
| N06.04.053 | Khớp gối các loại, các cỡ | 45.000.000 / Bộ | 718 | 1.360 | 640 | bộ 521, cái 176, máy 6 | 521, 54.540.000, 71,2% | 51.200.000, 56,9% |
| N06.04.054 | Khớp vai các loại, các cỡ | 35.000.000 / Bộ | 648 | 955 | 182 | cái 527, bộ 106, (NULL) 5 | 106, 330.000, 32,1% | 7.900.000, 8,2% |
| N06.06.090 | Hệ thống điện cực (Máy) kích thích não sâu, b | 240.000.000 / Hệ thống | 4 | 4 | 0 | hộp 3, bộ 1 | 0 dòng cùng ĐV | 1.630.535, 25,0% |
| N07.01.401 | Máy tạo nhịp 1 buồng | 42.000.000 / Bộ | 303 | 303 | 0 | bộ 256, cái 45, (NULL) 1 | 256, 50.000.000, 93,4% | 50.000.000, 89,4% |
| N07.01.402 | Máy tạo nhịp 2 buồng | 70.000.000 / Bộ | 468 | 468 | 0 | bộ 391, cái 77 | 391, 95.000.000, 99,2% | 91.850.000, 97,9% |
| N07.01.403 | Máy tạo nhịp 3 buồng tái đồng bộ cơ tim trong | 240.000.000 / Bộ | 15 | 15 | 0 | bộ 12, cái 3 | 12, 255.000.000, 83,3% | 255.000.000, 80,0% |
| N07.01.404 | Máy tạo nhịp có phá rung cấy vào cơ thể ⚠cụm chung | 260.000.000 / Bộ | 0 | 2.081 | 1.264 | — | 0 dòng cùng ĐV | — |
| N07.06.030 | Bộ dụng cụ đổ xi măng các loại, các cỡ, bao g | 40.000.000 / Bộ | 175 | 175 | 0 | bộ 154, cái 16, (NULL) 2 | 154, 18.000.000, 23,4% | 17.640.000, 23,4% |

⚠cụm chung = cụm khớp của mục là phần con của cụm mục khác (vd 'stent động mạch vành' ⊂ '… phủ thuốc'; 'máy tạo nhịp' ⊂ '… 1 buồng'); dòng gán cho mục này là dòng không khớp cụm dài hơn, có thể không đúng loại.

## Mục không so được hoặc so kém tin cậy

- Không có dòng nào được gán: N07.01.404 (Máy tạo nhịp có phá rung cấy vào cơ thể).
- Có dòng nhưng không dòng nào cùng đơn vị với Phụ lục: N06.06.090.
- Dưới 50% dòng cùng đơn vị với Phụ lục: N06.04.054 (16,4%).
- Mục có điều kiện thanh toán ngoài số tiền (cột `ghi_chu`): N06.02.080, N06.06.090, N07.01.403 — mức chỉ áp dụng trong trường hợp ghi chú; đơn giá trúng thầu không phản ánh điều kiện đó.
- Mức thanh toán của Phụ lục là mức tối đa quỹ BHYT thanh toán cho vật tư; đơn giá trúng thầu so với mức này chỉ là tham khảo, không kết luận vượt/không vượt quy định (đơn giá có thể gồm hoặc không gồm phụ kiện/thuế phí). Đây là diễn giải của người viết báo cáo, chưa kiểm với văn bản.
- Mục 'Hệ thống điện cực kích thích não sâu' (N06.06.090) có đơn vị 'Hệ thống'; cụm khớp là 'hệ thống điện cực', rộng hơn mặt hàng (điện cực chung) → cần soát.

## 5 dòng mẫu mỗi mục (chọn theo hash(source_id), tên khác nhau, giá > 0)

### N06.02.010 — Stent động mạch vành loại thường (không phủ thuốc) các loại, các cỡ (mức 20.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent động mạch vành`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent động mạch vành các loại các cỡ | — | cái / cái | 38.000.000 | 1,9× |
| khung giá đỡ (stent) động mạch vành bọc thuốc loại i | medtronic ireland | cái / cái | 44.190.000 | 2,21× |
| khung giá đỡ (stent) động mạch vành có màng bọc | bentley innomed gmbh | cái / cái | 55.000.000 | 2,75× |
| khung giá đỡ (stent) động mạch vành không polymer, phủ thuốc amphilimus | cid s.p.a | cái / cái | 38.300.000 | 1,92× |
| gòn chèn sheath đặt stent động mạch vành | — | gói / gói | 7.980 | 0,0× |

### N06.02.020 — Stent động mạch vành phủ thuốc các loại, các cỡ (mức 36.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent động mạch vành phủ thuốc`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| khung giá đỡ (stent) động mạch vành phủ thuốc biolimus a9 trộn polymer | biosensors interventional tech | cái / cái | 40.000.000 | 1,11× |
| khung giá đỡ (stent) động mạch vành phủ thuốc zotarolimus trộn polymer | medtronic ireland | cái / cái | 44.190.000 | 1,23× |
| stent động mạch vành phủ thuốc | — | cái / cái | 19.000.000 | 0,53× |
| stent động mạch vành phủ thuốc sirolimus dài tới 58mm | scitech produtos medicos sa | cái / cái | 34.000.000 | 0,94× |
| khung giá đỡ (stent) động mạch vành phủ thuốc sirolimus trộn polymer | — | cái / cái | 40.200.000 | 1,12× |

### N06.02.030 — Stent động mạch thận các loại, các cỡ (mức 20.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent động mạch thận`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent động mạch thận | abbott vascular | cái / cái | 21.000.000 | 1,05× |
| stent động mạch thận các loại, các cỡ | — | cái / cái | 21.000.000 | 1,05× |
| stent động mạch thận các cỡ | — | cái / cái | 17.900.000 | 0,9× |
| khung giá đỡ (stent) động mạch thận loại 2 | biotronik ag | cái / cái | 17.900.000 | 0,9× |
| stent động mạch thận, các cỡ. | biotronik ag | cái / cái | 18.500.000 | 0,93× |

### N06.02.040 — Stent động mạch chi các loại, các cỡ (mức 20.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent động mạch chi`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent động mạch chi các loại, các cỡ | — | cái / cái | 20.000.000 | 1,0× |
| stent động mạch chi tự bung các cỡ | life vascular devices (lvd) bi | cái / cái | 24.500.000 | 1,23× |
| stent động mạch chi các loại, các cỡ (2) | medtronic inc. | cái / cái | 28.500.000 | 1,43× |
| stent động mạch chi có phủ thuốc | — | cái / cái | 39.500.000 | 1,98× |
| khung giá đỡ (stent) động mạch chi loại tự nở có phủ thuốc | ý | cái / cái | 39.000.000 | 1,95× |

### N06.02.050 — Stent động mạch cảnh các loại, các cỡ (mức 30.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent động mạch cảnh`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent động mạch cảnh | ev3, inc./ medtronic, inc. | cái / cái | 26.500.000 | 0,88× |
| giá đỡ stent động mạch cảnh loại tự nở, có chứng nhận fda hoặc ce | abbott vascular | cái / cái | 28.000.000 | 0,93× |
| giá đỡ (stent) động mạch cảnh. | — | cái / cái | 26.500.000 | 0,88× |
| giá đỡ (stent) động mạch cảnh | ev3 inc | cái / cái | 26.500.000 | 0,88× |
| stent động mạch cảnh các cỡ dành cho tổn thương đơn giản | ev3 inc. | cái / cái | 26.500.000 | 0,88× |

### N06.02.060 — Stent graft động mạch chủ ngực các loại, các cỡ (mức 260.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent graft động mạch chủ ngực`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent graft động mạch chủ ngực | jotec gmbh | bộ / bộ | 265.000.000 | 1,02× |
| stent graft động mạch chủ ngực các loại, các cỡ với 2 thiết kế khác nhau | jotec gmbh | cái / cái | 265.000.000 | 1,02× |
| bộ stent graft động mạch chủ ngực và phụ kiện | — | cái / cái | 265.000.000 | 1,02× |
| stent graft động mạch chủ ngực, loại bổ sung | jotec gmbh | cái / cái | 70.000.000 | 0,27× |
| stent graft động mạch chủ ngực không có khung kim loại trần các loại, các cỡ | bolton medical, inc. | cái / cái | 265.000.000 | 1,02× |

### N06.02.070 — Stent graft động mạch chủ bụng các loại, các cỡ (mức 280.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent graft động mạch chủ bụng`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| stent graft động mạch chủ bụng, loại bổ sung | — | cái / cái | 78.000.000 | 0,28× |
| stent graft phụ nối dài, cho động mạch chủ bụng, dùng kèm theo bộ stent graft động mạch ch | — | bộ / bộ | 65.000.000 | 0,23× |
| stent graft động mạch chủ bụng, loại bổ sung, đường kính 10 → 28mm | medtronic ireland | cái / cái | 78.000.000 | 0,28× |
| stent graft động mạch chủ bụng loại nối dài, dùng để nối dài cho stent graft động mạch chủ | medtronic ireland | cái / cái | 78.000.000 | 0,28× |
| stent graft động mạch chủ bụng loại bổ sung | jotec gmbh | cái / cái | 70.000.000 | 0,25× |

### N06.02.080 — Stent nội mạch làm thay đổi hướng dòng chảy các loại, các cỡ (mức 220.000.000, ĐV Phụ lục: Cái; cụm khớp: `stent nội mạch làm thay đổi hướng dòng chảy`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| giá đỡ (stent) nội mạch làm thay đổi hướng dòng chảy | micro therapeutics, inc. dba e | cái / cái | 177.000.000 | 0,8× |
| khung giá đỡ (stent) nội mạch làm thay đổi hướng dòng chảy | — | cái / cái | 220.000.000 | 1,0× |
| stent nội mạch làm thay đổi hướng dòng chảy các loại, các cỡ | phenox gmbh | cái / cái | 175.000.000 | 0,8× |
| stent nội mạch làm thay đổi hướng dòng chảy, đường kính 2.5 → 5.0mm, dài 10 → 35mm | micro therapeutics inc dba ev3 | cái / cái | 176.000.000 | 0,8× |
| stent nội mạch làm thay đổi hướng dòng chảy mạch não | micro therapeutics, inc. dba e | cái / cái | 176.000.000 | 0,8× |

### N06.02.090 — Khung giá đỡ (stent có màng bọc, cover stent) các loại, các cỡ (mức 70.000.000, ĐV Phụ lục: Cái; cụm khớp: `khung giá đỡ`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| khung giá đỡ can thiệp mạch máu ngoại biên | boston scientific corporation | cái / cái | 31.500.000 | 0,45× |
| khung giá đỡ động mạch vành phủ thuốc(phủ thuốc ridaforolimus. chất liệu cobalt-chromium,  | medinol ltd | cái / cái | 38.500.000 | 0,55× |
| khung giá đỡ mạch vành có lớp phủ hoạt tính sinh học, chất liệu cobalt-chromium. | hexacath | cái / cái | 28.500.000 | 0,41× |
| khung giá đỡ mạch chi nhớ hình tự bung dùng cho mạch máu ngoại biên sử dụng dây dẫn 0.018' | abbott vascular | cái / cái | 29.000.000 | 0,41× |
| khung giá đỡ động mạch vành phủ thuốc độ giãn nở cao có polymer | life vascular devices biotech  | cái / cái | 36.200.000 | 0,52× |

### N06.03.010 — Thủy tinh thể nhân tạo các loại, các cỡ (mức 3.000.000, ĐV Phụ lục: Cái; cụm khớp: `thủy tinh thể nhân tạo`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| thủy tinh thể nhân tạo mềm đơn tiêu, một mảnh tăng cường thị lực trung gian | ophtec bv | cái / cái | 5.180.000 | 1,73× |
| thủy tinh thể nhân tạo | cristalens industrie | chiếc / cái | 2.940.000 | 0,98× |
| thủy tinh thể nhân tạo mềm đa tiêu cự | sifi s.p.a | cái / cái | 21.500.000 | 7,17× |
| thủy tinh thể nhân tạo kỵ nước, đơn tiêu cự, 01 mảnh loại 1 | md tech s.r.l | cái / cái | 2.450.000 | 0,82× |
| thuỷ tinh thể nhân tạo mềm đa tiêu | — | cái / cái | 21.500.000 | 7,17× |

### N06.04.051 — Khớp háng toàn phần các loại, các cỡ (mức 45.000.000, ĐV Phụ lục: Bộ; cụm khớp: `khớp háng tòan phần`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| khớp háng toàn phần không xi măng phủ ha (cocr on pe) | biotech gmbh | bộ / bộ | 57.000.000 | 1,27× |
| khớp háng toàn phần không xi măng chuyển động kép, phủ ha toàn chuôi | — | bộ / bộ | 64.800.000 | 1,44× |
| khớp háng toàn phần không xi măng ceramic on ceramic | groupe lepine | bộ / bộ | 69.950.000 | 1,55× |
| khớp háng toàn phần không xi măng chỏm 32mm | microport orthopedics inc | bộ / bộ | 52.500.000 | 1,17× |
| khớp háng toàn phần không xi măng | signature orthopaedics europe  | bộ / bộ | 55.500.000 | 1,23× |

### N06.04.052 — Khớp háng bán phần các loại, các cỡ (mức 35.000.000, ĐV Phụ lục: Bộ; cụm khớp: `khớp háng bán phần`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| bộ khớp háng bán phần- chuôi dài không xi măng, góc cổ chuôi 130 độ | — | bộ / bộ | 58.290.000 | 1,67× |
| khớp háng bán phần chuôi có xi măng, 2 trục linh động | corin ltd/ osartis gmbh | bộ / bộ | 35.000.000 | 1,0× |
| khớp háng bán phần không xi măng chuôi phủ ha hoặc không, chống lún góc ccd | — | bộ / bộ | 40.000.000 | 1,14× |
| khớp háng bán phần không xi măng chuôi dài, phủ ha toàn phần. | amplitude | bộ / bộ | 52.000.000 | 1,49× |
| khớp háng bán phần không xi măng chuôi dài | — | bộ / bộ | 48.500.000 | 1,39× |

### N06.04.053 — Khớp gối các loại, các cỡ (mức 45.000.000, ĐV Phụ lục: Bộ; cụm khớp: `khớp gối`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| nẹp khóa bao quanh ổ khớp (gối), đầu dưới xương đùi | intrauma s.p.a | cái / cái | 13.000.000 | 0,29× |
| khớp gối toàn phần cố định, gập gối tối đa 160 độ các cỡ | aesculap ag | bộ / bộ | 70.000.000 | 1,56× |
| vít tự tiêu cố định dây chằng chéo khớp gối các cỡ | — | cái / cái | 3.850.000 | 0,09× |
| dụng cụ tập khớp gối inox | công ty tnhh sản xuất thương m | cái / cái | 15.840.000 | 0,35× |
| khớp gối toàn phần | united orthopedic corporation/ | bộ / bộ | 58.000.000 | 1,29× |

### N06.04.054 — Khớp vai các loại, các cỡ (mức 35.000.000, ĐV Phụ lục: Bộ; cụm khớp: `khớp vai`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| vít chỉ tự tiêu khâu chóp xoay khớp vai đường kính ≤6.5mm, kèm 2 sợi chỉ | — | cái / cái | 5.625.000 | 0,16× |
| vít neo sử dụng trong khâu hàng ngoài chóp xoay khớp vai | smith& nephew inc | cái / cái | 11.000.000 | 0,31× |
| vít chỉ neo tự tiêu khớp vai các cỡ | parcus medical llc | cái / cái | 12.000.000 | 0,34× |
| vít chốt neo khớp vai đường kính 5.5mm | — | cái / cái | 8.900.000 | 0,25× |
| vít tự tiêu khâu khớp vai các cỡ | — | cái / cái | 5.625.000 | 0,16× |

### N06.06.090 — Hệ thống điện cực (Máy) kích thích não sâu, bao gồm: - Máy phát kích thích não s (mức 240.000.000, ĐV Phụ lục: Hệ thống; cụm khớp: `hệ thống điện cực`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| dung dịch rửa hệ thống điện cực chọn lọc ion | roche diagnostics gmbh, đức | hộp / hộp | 1.630.535 | 0,01× |
| hệ thống điện cực kích thích não sâu, loại có thể sạc (thay mới) | beijing pins medical co., ltd. | bộ / bộ | 640.000.000 | 2,67× |

### N07.01.401 — Máy tạo nhịp 1 buồng (mức 42.000.000, ĐV Phụ lục: Bộ; cụm khớp: `máy tạo nhịp 1 buồng`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| bộ máy tạo nhịp 1 buồng, đáp ứng tầng số | medtronic singapore operations | bộ / bộ | 40.040.000 | 0,95× |
| bộ máy tạo nhịp 1 buồng có đáp ứng tần số,( cho phép chụp mri toàn thân có chương trình ch | — | bộ / bộ | 61.550.000 | 1,47× |
| bộ máy tạo nhịp 1 buồng, tương thích cộng hưởng từ, có thể điều chỉnh không dây | biotronik se&co.kg | bộ / bộ | 71.400.000 | 1,7× |
| bộ máy tạo nhịp 1 buồng có khử rung, tương thích mri toàn thân 3 tesla, chức năng sốc thôn | — | bộ / bộ | 340.000.000 | 8,1× |
| máy tạo nhịp 1 buồng không dây cố định bằng móc, chức năng đồng bộ nhĩ thất | — | cái / cái | 350.000.000 | 8,33× |

### N07.01.402 — Máy tạo nhịp 2 buồng (mức 70.000.000, ĐV Phụ lục: Bộ; cụm khớp: `máy tạo nhịp 2 buồng`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| bộ máy tạo nhịp 2 buồng nhịp thích ứng điều chỉnh máy wireless | — | bộ / bộ | 107.500.000 | 1,54× |
| máy tạo nhịp 2 buồng có đáp ứng và tương thích mri. | — | cái / cái | 79.000.000 | 1,13× |
| máy tạo nhịp 2 buồng có đáp ứng tần số với chức năng tự động kiểm tra ngưỡng thất cho mỗi  | — | bộ / bộ | 95.000.000 | 1,36× |
| máy tạo nhịp 2 buồng có đáp ứng nhịp theo vận động, trọng lượng 19 → 20g | máy chính: st. jude medical ca | bộ / bộ | 95.000.000 | 1,36× |
| bộ máy tạo nhịp 2 buồng đáp ứng tần số tương thích mri | - thân máy chính: boston scien | bộ / bộ | 80.000.000 | 1,14× |

### N07.01.403 — Máy tạo nhịp 3 buồng tái đồng bộ cơ tim trong điều trị suy tim (mức 240.000.000, ĐV Phụ lục: Bộ; cụm khớp: `máy tạo nhịp 3 buồng tái đồng bộ cơ tim`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| máy tạo nhịp 3 buồng tái đồng bộ cơ tim trong điều trị suy tim | medtronic europe sarl | bộ / bộ | 255.000.000 | 1,06× |
| bộ máy tạo nhịp 3 buồng tái đồng bộ cơ tim trong điều trị suy tim | medtronic europe sarl | bộ / bộ | 255.000.000 | 1,06× |
| máy tạo nhịp 3 buồng tái đồng bộ cơ tim | — | bộ / bộ | 219.000.000 | 0,91× |
| máy tạo nhịp 3 buồng tái đồng bộ cơ tim, có phá rung (crt-d), tương thích mri, bề dày 10mm | biotronik se&co.kg | cái / cái | 400.000.000 | 1,67× |
| máy tạo nhịp 3 buồng tái đồng bộ cơ tim, có phá rung (crt-d), tương thích mri | biotronik se&co.kg | cái / cái | 390.000.000 | 1,62× |

### N07.01.404 — Máy tạo nhịp có phá rung cấy vào cơ thể (mức 260.000.000, ĐV Phụ lục: Bộ; cụm khớp: `máy tạo nhịp`)

(không có dòng mẫu)

### N07.06.030 — Bộ dụng cụ đổ xi măng các loại, các cỡ, bao gồm: - Kim - Xi măng, bộ trộn, dụng  (mức 40.000.000, ĐV Phụ lục: Bộ; cụm khớp: `bộ dụng cụ đổ xi măng`)

| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |
|---|---|---|---:|---:|
| bộ dụng cụ đổ xi măng không bóng tạo hình thân đốt sống | teknimed sas; adria s.r.l | bộ / bộ | 13.000.000 | 0,33× |
| bộ dụng cụ đổ xi măng loại 1 bóng | bm korea co.,ltd | bộ / bộ | 16.500.000 | 0,41× |
| kim chọc dò dùng trong bộ dụng cụ đổ xi măng tạo hình thân đốt sống. cản quang 35% | — | cái / cái | 3.500.000 | 0,09× |
| bộ dụng cụ đổ xi măng sử dụng bóng có eo | ke152, a08e, cx01b: medtronic  | bộ / bộ | 53.900.000 | 1,35× |
| bộ dụng cụ đổ xi măng tạo hình thân đốt sống không bóng (có bộ trộn bơm áp lực đẩy xi măng | taeyeon medical co., ltd.; jia | bộ / bộ | 16.500.000 | 0,41× |

## Nhận xét sơ bộ của người viết khi đọc các dòng mẫu (chưa phải soát chính thức)

Các nhận xét dưới đây viết tay sau khi đọc bảng mẫu ở trên, không do script sinh; chủ dự án soát lại.

- **Khớp tốt (mẫu đúng loại, đúng đơn vị)**: N06.02.020, .030, .050, .080 (stent), N06.04.051, .052 (khớp háng), N06.03.010 (thủy tinh thể; giá trải rộng, vd thủy tinh thể đa tiêu 7,17× mức), N07.01.402, N06.02.030/.050/.080.
- **Khớp lẫn mặt hàng khác**: N06.02.010 (5 mẫu: 3 stent có/bọc thuốc, 1 phụ kiện 'gòn chèn sheath', 1 stent không rõ loại) → trung vị và % > mức của mục này **không dùng được**; N06.04.054 khớp vai (5/5 mẫu là vít/neo chỉ khâu chóp xoay, không phải khớp vai) → không dùng được; N06.04.053 khớp gối (3/5 mẫu là nẹp/vít/dụng cụ tập); N06.06.090 (1/2 là dung dịch rửa máy xét nghiệm).
- **Lẫn máy có khử/phá rung hoặc không dây**: N07.01.401 (2/5 mẫu: máy 1 buồng có khử rung 8,1× mức, máy không dây 8,3× mức) và N07.01.403 (2/5 mẫu là CRT-D có phá rung ≈ 1,6× mức; mục 404 mới là máy có phá rung). Mục 404 không gán được dòng nào vì cụm 'máy tạo nhịp' trùng với các mục cùng cụm → % > mức của 401/403 bị kéo lên bởi máy loại khác. N06.02.060/.070 có nhiều dòng 'loại bổ sung', 'nối dài' giá ≈ 0,25–0,28× mức (bộ phận phụ, không phải stent graft chính); N06.02.090 'khung giá đỡ' chủ yếu là stent mạch vành/ngoại biên thường, ít khung có màng bọc → % ≤ mức là kết quả của khớp rộng, không phải bằng chứng giá thấp; N07.06.030 (xi măng) mẫu 1 là kim chọc dò (phụ kiện, đơn vị cái).
- Kết luận: chỉ nên dùng số trung vị/% > mức cho mục có mẫu đúng loại; các mục khớp lẫn cần thêm từ khóa loại trừ hoặc soát tay trước khi lên dashboard.

## Hạn chế

- Khớp theo cụm danh từ đầu của tên mục là thô: tên Silver ngắn hơn/khác cụm (vd 'Stent mạch vành' thiếu 'động') không khớp → số dòng là cận dưới; ngược lại cụm chung có thể kéo nhầm mặt hàng (phụ kiện, bộ dụng cụ…). Chưa đo độ chính xác ở cấp mục.
- Đơn giá chưa quy đổi quy cách ('hộp 5 cái'…) trừ khi đã thành `unit_compare`; cột 'Cùng ĐV' chỉ giữ dòng có `unit_compare` đúng bằng đơn vị Phụ lục.
- Không lọc outlier/`suspected_total`; trung vị đã giảm ảnh hưởng nhưng % > mức vẫn nhạy với giá nhập sai.
