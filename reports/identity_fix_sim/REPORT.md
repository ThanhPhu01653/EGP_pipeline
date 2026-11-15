# Mô phỏng 3 sửa định danh: đơn vị đếm, hãng chứa nhau, model mô tả (chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858; 222.665 `comparison_key`). Script `reports/identity_fix_sim/simulate.py`, seed 20261112. Mô phỏng trong bộ nhớ, không sửa `src/`, `config/`, dữ liệu. Chỉ báo số; chưa là quy tắc được duyệt. Bối cảnh: `reports/key_fragmentation/product_split.csv`.

## A. Đơn vị đếm tương đương theo bằng chứng giá

- Nhóm đếm: cái, chiếc, cây, sợi, bộ, ống (trên `unit_compare` identified). `chiếc` đã được Silver ánh xạ vào `cái` nên không còn xuất hiện: số dòng theo đơn vị: cái 226.365, bộ 37.743, sợi 13.049, ống 9.990, cây 3.432.
- Giá = `unit_price` > 0 (642.064/642.858 dòng identified). Hai đơn vị gộp được khi cùng (`manufacturer_key`, `model_loose`), mỗi bên ≥2 dòng có giá, tỷ lệ trung vị trong [0.77; 1.3]. Tỷ lệ = trung vị đơn vị ít dòng / trung vị đơn vị nhiều dòng (hòa: theo thứ tự chữ). Gộp bắc cầu trong nhóm (Union-Find); đơn vị đại diện = đơn vị nhiều dòng nhất.
- Nhóm (hãng, model) có ≥2 đơn vị đếm: 5.684. Cặp đơn vị: kiểm được 2.286 (đủ ≥2 dòng giá mỗi bên); không kiểm được 4.113 (một bên <2 dòng giá, không gộp).
- **Gộp: 1.768 nhóm (hãng, model); 9.945 dòng đổi `unit_compare`** (1,55% identified). Cặp đạt: 1.984; bị từ chối vì lệch giá: 302.

Phân bố tỷ lệ giá của mọi cặp kiểm được (khoảng chấp nhận: [0,77; 1,3]):

| tỷ lệ | số cặp |
|---|---|
| [0; 0.5) | 35 |
| [0.5; 0.77) | 85 |
| [0.77; 0.9) | 212 |
| [0.9; 1) | 586 |
| [1; 1.1) | 906 |
| [1.1; 1.3] | 280 |
| [1.3; 2) | 129 |
| [2; 5) | 31 |
| ≥5 | 24 |

(Tổng trong khoảng chấp nhận: 1.984; bảng chia đoạn nửa mở nên đoạn 1,1–1,3 gồm cả 1,3.)

20 ví dụ gộp: `A_examples_merged.csv`; 20 ví dụ bị từ chối vì lệch giá: `A_examples_rejected.csv`; ánh xạ đơn vị đầy đủ: `A_unit_map.csv`. 5 ví dụ đầu mỗi loại:

| hãng | model | đơn vị chính (dòng; giá TV) | đơn vị kia (dòng; giá TV) | tỷ lệ |
|---|---|---|---|---|
| nhựa y tế việt nam | btk3eco | cái (171; 595) | ống (6; 646.5) | 1.0866 |
| tanaphar | kt18tnp | cái (47; 220) | cây (9; 189) | 0.8591 |
| kci manufacturing | m827505310 | bộ (29; 3e+06) | cái (3; 3e+06) | 1.0 |
| greetmed | gt017100 | cái (17; 2520) | sợi (10; 2262.5) | 0.8978 |
| wellmed international indust | 5003 | cái (22; 7853.5) | sợi (3; 7300) | 0.9295 |

| hãng | model | đơn vị chính (dòng; giá TV) | đơn vị kia (dòng; giá TV) | tỷ lệ (bị từ chối) |
|---|---|---|---|---|
| wenzhou jianda medical instr | ak20811 | cái (65; 144000) | bộ (28; 253375) | 1.7595 |
| wenzhou jianda medical instr | ak20812 | cái (41; 100000) | bộ (20; 280000) | 2.8 |
| gia hưng vi na | giahu009 | cái (36; 105000) | bộ (2; 272000) | 2.5905 |
| giant medical equipment guan | gmh21220sy | bộ (27; 320000) | cái (9; 240000) | 0.75 |
| balda medical | 12102137001 | cái (23; 801) | bộ (4; 1602) | 2.0 |

## B. Gộp hãng theo tên chứa nhau + model chung

- Chuẩn hóa thử trên `manufacturer_key`: bỏ cụm `trang thiết bị y tế`, `thiết bị y tế`, `vật tư y tế`, `dược phẩm`, `vtyt`, `y tế` (chỉ khi còn ≥1 token); bỏ token `cp`, `cpdp`, `ctcp`, `phàn`, `phân`, `tnhh`; bỏ `việt nam` ở cuối (khi còn ≥1 token).
- Ứng viên: cặp key mà tập token (sau chuẩn hóa thử) của một bên nằm trọn trong bên kia (gồm bằng nhau) **và** có ≥1 `model_loose` chung (bỏ is_generic: 5.747 model có ≥3 hãng; bỏ model <4 ký tự). Vì model không generic chỉ có ở ≤2 hãng, cặp có model chung đi thẳng từ model: 5.135 cặp hãng có ≥1 model chung hợp lệ; **2.269 cặp** thỏa tên chứa nhau.
- Union-Find: **1.350 cụm**; số tên mỗi cụm: 2 tên: 944, 3 tên: 232, 4 tên: 97, 5 tên: 36, 6 tên: 12, 7 tên: 6, 8 tên: 3, 9 tên: 5, 10 tên: 5, 11 tên: 2, 12 tên: 4, 19 tên: 1, 25 tên: 1, 34 tên: 1, 41 tên: 1; **2.224 hãng đổi tên, 95.511 dòng identified đổi hãng** (14,86%). Đại diện = hãng nhiều dòng identified nhất. Chỉ xét hãng có dòng identified.
- `merge_review_v2.csv`: 40 cụm lớn nhất (theo số dòng identified) + 40 cụm ngẫu nhiên (lấy từ cụm còn lại), cột `verdict`, `ghi_chu` để trống; `dau_hieu_may` chỉ là cờ tự động. Đủ cụm ở `B_clusters.csv`.

10 cụm nhiều dòng nhất:

| # | số tên | dòng | model chung | tên (dòng) |
|---|---|---|---|---|
| 1 | 12 | 33.154 | 264 | roche diagnostic (29306) / roche diagnostic suzhou (2975) / roche (365) |
| 2 | 12 | 13.700 | 22 | nhựa y tế việt nam (13411) / nhựa y tế sài gòn (236) / cổ phàn nhựa y tế việt nam (16) |
| 3 | 10 | 12.178 | 17 | beckman coulter (9193) / beckman coulter ireland (2788) / beckman coulter mishima k k (106) |
| 4 | 3 | 7.964 | 21 | mti diagnostic (7915) / mti (48) / mti diagnostic nhà máy lắp ráp shenzhen corley bio medical (1) |
| 5 | 41 | 7.270 | 263 | b braun surgical (1431) / aesculap (1136) / b braun medical industries (756) |
| 6 | 3 | 6.522 | 109 | randox laboratories (4796) / randox (1724) / randox laboratiories (2) |
| 7 | 6 | 6.477 | 166 | siemens healthcare diagnostic (3332) / siemens healthcare diagnostic product (1586) / siemens (977) |
| 8 | 2 | 5.990 | 113 | erba lachema (5288) / erba (702) |
| 9 | 3 | 5.968 | 481 | shenzhen mindray bio medical electronics (3834) / mindray (2129) / shenzhen mindray bio medical electronics co ltd mindray (5) |
| 10 | 7 | 5.925 | 64 | ningbo greetmed medical instrument (4040) / greetmed (1036) / ningbo greetmed (774) |

## C. Model dạng mô tả (chỉ đếm, chưa loại ở mục A, B)

Trên 642.858 dòng identified (heuristic, chưa soát tay). Tiêu chí: (vn3) `model_raw` có ≥3 từ tiếng Việt có dấu (từ chứa ký tự có dấu/đ); (eq) `model_raw` ≥2 token và ≥60% token xuất hiện trong `equipment_name`; (phrase) chứa `không có`, từ `theo` đứng riêng, hoặc `các cỡ`.

| tiêu chí | số dòng identified | % identified |
|---|---|---|
| vn3: ≥3 từ có dấu | 21.379 | 3,33% |
| eq: trùng phần lớn equipment_name | 13.910 | 2,16% |
| phrase: không có / theo / các cỡ | 1.622 | 0,25% |
| **hợp (loại ở kịch bản A+B+C)** | **30.624** | 4,76% |

30 ví dụ (chọn có seed; `C_examples.csv`), 12 đầu:

| tiêu chí | equipment_name | model_raw |
|---|---|---|
| vn3 | bộ máy tạo nhịp 02 buồng có nhịp đáp ứng vận động, | - Máy chính: PM2272
- Dây điện cực: 2088TC (2 cái)
- Dụng cụ mở đườn |
| vn3 | hệ thống holter nhịp tim 24h | Ký mã hiệu/ Nhãn mác sản phẩm (bộ ghi): SEER 1000 |
| vn3 | khớp háng bán phần tự định vị tâm xoay không xi mă | + Đầu chỏm: 4120100xx (xx=41,42,43,44,45,46,47,48,49,50,51,52,53,54,55 |
| vn3 | quả lọc hấp phụ (thể tích hấp phụ: 250ml) | Quả lọc máu hấp phụ dùng một lần (MG250) |
| vn3 | máy đốt và dò thần kinh rfa | Model/Ký mã hiệu máy chính: CRG-ADVANCED |
| vn3 | cáng tay khung inox mặt bạt | Tên thương mại: Cáng tay; Model: A66 |
| vn3 | cung cấp và lắp đặt hệ thống ống đồng và phụ kiện  | Van chặn đường ống D28: 2800.28/ 66.1358 Van chặn đường ống D22:2800.2 |
| vn3 | bộ máy tạo nhịp 2 buồng có đáp ứng tần số, chụp mr | Thân máy chính: X3DR01 Phụ kiện: 383069; 5076-52; C315HIS/C315HIS02; 6 |
| eq | thuốc thử nhóm máu ab (anti ab) | Anti-AB (IgM) |
| eq | dd rửa máy (m- 30e e-z clean ser) | M-30E E-Z Cleanser |
| eq | canxi hydroxid | Canxi hydroxid |
| eq | chất kiểm chứng cho khí máu level 2 | Control level 2 |

## D. Tác động lên B0 và 30 mặt hàng đầu

Kịch bản áp lần lượt: A (đổi `unit_compare` theo `A_unit_map.csv`), A+B (thêm đổi hãng theo cụm; ánh xạ đơn vị của A tính trước trên hãng gốc, không tính lại sau gộp hãng), A+B+C (thêm: dòng model mô tả bị loại khỏi identified). % dòng tính trên số dòng identified của chính kịch bản.

| kịch bản | dòng identified | số key | key 1 dòng | key ≥10 (dòng, %) | key ≥100 (dòng, %) |
|---|---|---|---|---|---|
| 0_hien_tai | 642.858 | 222.665 | 144.677 | 10.784 (270.469; 42,07%) | 216 (35.180; 5,47%) |
| A | 642.858 | 220.786 | 144.677 | 10.825 (275.920; 42,92%) | 234 (39.066; 6,08%) |
| A+B | 642.858 | 204.754 | 130.844 | 11.216 (297.572; 46,29%) | 292 (48.823; 7,59%) |
| A+B+C | 612.234 | 185.033 | 114.848 | 11.000 (293.426; 47,93%) | 291 (48.653; 7,95%) |

Top 50 key theo kịch bản (đủ ở `D_b0_top50.csv`): tổng dòng của top 50 và số key trùng top 50 hiện tại:

| kịch bản | tổng dòng top 50 | số key trùng top 50 hiện tại |
|---|---|---|
| 0_hien_tai | 14.343 | 50 |
| A | 15.430 | 45 |
| A+B | 16.370 | 41 |
| A+B+C | 16.322 | 41 |

30 mặt hàng đầu của `product_split.csv` (30 tên khớp đúng bảng đã xuất; giai đoạn ≥ 2024-10-01; số key và số dòng key lớn nhất trong phạm vi tên + giai đoạn; đủ ở `D_top30_items.csv`). Tổng số key của 30 mặt hàng: trước 4.424, A 4.300, A+B 3.918, A+B+C 3.497.

| # | mặt hàng | key trước | lớn nhất | key A | lớn nhất | key A+B | lớn nhất | key A+B+C | lớn nhất |
|---|---|---|---|---|---|---|---|---|---|
| 1 | gel siêu âm | 222 | 170 | 222 | 170 | 187 | 170 | 163 | 170 |
| 2 | dung dịch pha loãng | 319 | 17 | 319 | 17 | 304 | 19 | 300 | 19 |
| 3 | dung dịch rửa | 279 | 76 | 279 | 76 | 273 | 76 | 266 | 76 |
| 4 | dây truyền máu | 165 | 80 | 136 | 127 | 126 | 128 | 117 | 128 |
| 5 | cồn 70 độ | 188 | 53 | 188 | 53 | 158 | 53 | 108 | 38 |
| 6 | đầu côn vàng | 108 | 151 | 107 | 151 | 97 | 174 | 83 | 174 |
| 7 | túi đựng nước tiểu | 85 | 179 | 81 | 192 | 74 | 192 | 68 | 192 |
| 8 | trang thiết bị y tế | 420 | 1 | 420 | 1 | 420 | 1 | 420 | 1 |
| 9 | dây truyền dịch | 170 | 23 | 135 | 44 | 128 | 44 | 111 | 44 |
| 10 | đầu côn xanh | 102 | 140 | 101 | 140 | 92 | 164 | 77 | 164 |
| 11 | dây garo | 104 | 75 | 92 | 87 | 79 | 145 | 58 | 145 |
| 12 | dây nối bơm tiêm điện | 134 | 116 | 126 | 127 | 119 | 128 | 112 | 128 |
| 13 | dung dịch rửa máy | 228 | 11 | 228 | 11 | 221 | 11 | 216 | 11 |
| 14 | khẩu trang y tế | 194 | 22 | 194 | 22 | 172 | 24 | 136 | 24 |
| 15 | giấy điện tim 6 cần | 145 | 22 | 145 | 22 | 135 | 22 | 118 | 22 |
| 16 | gel bôi trơn | 109 | 56 | 109 | 56 | 102 | 56 | 89 | 56 |
| 17 | que thử đường huyết | 166 | 20 | 165 | 20 | 156 | 21 | 151 | 21 |
| 18 | bơm tiêm 5ml | 46 | 86 | 41 | 87 | 35 | 87 | 29 | 87 |
| 19 | đè lưỡi gỗ | 88 | 100 | 82 | 106 | 72 | 106 | 47 | 106 |
| 20 | cồn 90 độ | 139 | 24 | 139 | 24 | 119 | 29 | 79 | 29 |
| 21 | dung dịch sát khuẩn tay nhanh | 156 | 21 | 156 | 21 | 133 | 24 | 128 | 24 |
| 22 | bộ nhuộm gram | 77 | 63 | 77 | 63 | 67 | 101 | 63 | 101 |
| 23 | cồn tuyệt đối | 142 | 21 | 142 | 21 | 120 | 32 | 92 | 32 |
| 24 | lam kính | 137 | 27 | 137 | 27 | 110 | 38 | 102 | 38 |
| 25 | bao cao su | 80 | 54 | 80 | 54 | 65 | 55 | 57 | 55 |
| 26 | kẹp rốn | 31 | 196 | 30 | 196 | 26 | 207 | 18 | 207 |
| 27 | kim chích máu | 120 | 40 | 117 | 40 | 102 | 41 | 92 | 41 |
| 28 | bơm tiêm 10ml | 43 | 81 | 38 | 83 | 35 | 83 | 31 | 83 |
| 29 | giấy in nhiệt | 157 | 16 | 157 | 16 | 142 | 16 | 122 | 16 |
| 30 | ống nghiệm heparin | 70 | 64 | 57 | 77 | 49 | 78 | 44 | 78 |

## Giới hạn

- Tất cả là mô phỏng chưa soát tay. Giá trung vị gần nhau chưa chứng minh cùng sản phẩm (vd. bộ 2 chiếc giá bằng 2 lần chiếc sẽ bị từ chối, nhưng cái ≈ bộ có thể là sai tên đơn vị của hồ sơ); chỉ ≥2 dòng giá mỗi bên là bằng chứng mỏng.
- B: tên chứa nhau + model chung vẫn có thể nối hai pháp nhân khác nhau (vd. công ty mẹ và công ty con); cụm 1 token sau chuẩn hóa dễ nhiễu. Cần soát `merge_review_v2.csv`.
- C: tiêu chí là heuristic; `theo`, tên model tiếng Việt có dấu vẫn có thể là model thật. Mục C chưa quyết định loại; chỉ ở kịch bản A+B+C là giả định.
- Kịch bản không chạy lại Silver và không kiểm tác động lên Gold, độ chính xác (chưa có mẫu soát), hay trạng thái `identity_tier` thật.
