# v3 — B siết bằng chứng, C chỉ gắn cờ (mô phỏng, chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858; 222.665 `comparison_key`). Script `reports/identity_fix_sim/v3/simulate_v3.py`, seed 20261112. Tiếp `reports/identity_fix_sim/REPORT.md` (v2). Mô phỏng trong bộ nhớ, không sửa `src/`, `config/`, dữ liệu; chưa là quy tắc áp vào config.

## 1. A (giữ nguyên v2)

Cùng thuật toán và số như v2: gộp 1.768 nhóm (hãng, model), 9.945 dòng đổi đơn vị (1,55%); cặp đạt 1.984, bị từ chối 302; kiểm được 2.286 cặp, không kiểm được 4.113. File: `A_unit_map.csv`, `A_examples_merged.csv`, `A_examples_rejected.csv`, `A_ratio_distribution.csv`.

## 2. B siết bằng chứng

- Model chung hợp lệ: `model_loose` có ≥1 chữ số, dài ≥5 ký tự, không is_generic (≥3 hãng), và không thuộc tiêu chí C (thận trọng: model nào có ≥1 dòng bị cờ `model_mo_ta` thì bỏ). Còn 113.309/151.329 model.
- Key hãng rác bị loại khỏi ứng viên: 1.644 key (chứa `làm từ`, `chất liệu`, `tên nhà sản xuất`, `tờ khai`/`tkhq`/`số đăng ký`/`đăng ký lưu hành`/`giấy phép`/`gpnk`/`sđk`, chuỗi ≥8 chữ số, hoặc dài >80 ký tự).
- Cạnh Union-Find chỉ tạo khi hai key chứa nhau trực tiếp (token sau chuẩn hóa thử như v2) **và** có model chung hợp lệ trực tiếp: 3.749 cặp hãng có model chung hợp lệ, **1.793 cạnh**.
- **1.112 cụm**; số tên mỗi cụm: 2 tên: 789, 3 tên: 196, 4 tên: 70, 5 tên: 24, 6 tên: 12, 7 tên: 5, 8 tên: 3, 9 tên: 6, 10 tên: 1, 11 tên: 1, 12 tên: 1, 17 tên: 2, 19 tên: 1, 35 tên: 1; cụm ≥3 tên: 323; **1.760 hãng đổi tên, 89.177 dòng đổi hãng** (13,87%). Đại diện = hãng nhiều dòng identified nhất.
- So với v2 (A+B): 204.754 key → v3 206.021.
- **Cụm nghi nối chuỗi** (có ≥2 thành viên không chứa nhau **và** không có model chung hợp lệ trực tiếp): **170 cụm**. Biến thể chặt (có cặp thành viên không phải cạnh trực tiếp, tức thiếu một trong hai điều kiện): 314 cụm. Danh sách cặp: `B_chain_suspects.csv`; cột `cum_nghi_noi_chuoi` trong `B_clusters.csv` và `merge_review_v3.csv`.

Kiểm tra cụ thể `nhựa y tế sài gòn` và `nhựa y tế việt nam`:

| mục | giá trị |
|---|---|
| `nhựa y tế sài gòn`: dòng identified | 236 |
| `nhựa y tế việt nam`: dòng identified | 13411 |
| chuẩn hóa thử (sài gòn / việt nam) | `nhựa sài gòn` / `nhựa` |
| model chung thô (mọi model hai hãng cùng có) | không; kr; kt01mpv; ohđk; ốnghútđiềukinh |
| model chung hợp lệ (v3) | không có |
| cụm (sài gòn / việt nam) | None / 2 |
| **cùng cụm?** | **KHÔNG** |

Cụm lớn nhất (10 cụm nhiều dòng):

| # | số tên | dòng | model chung | nghi nối chuỗi | tên (dòng) |
|---|---|---|---|---|---|
| 1 | 12 | 33.154 | 264 | có | roche diagnostic (29306) / roche diagnostic suzhou (2975) / roche (365) |
| 2 | 6 | 13.454 | 11 | có | nhựa y tế việt nam (13411) / cổ phàn nhựa y tế việt nam (16) / nhựa vtyt việt nam mpv (13) |
| 3 | 9 | 12.177 | 16 | có | beckman coulter (9193) / beckman coulter ireland (2788) / beckman coulter mishima k k (106) |
| 4 | 3 | 7.964 | 21 |  | mti diagnostic (7915) / mti (48) / mti diagnostic nhà máy lắp ráp shenzhen corley bio medical (1) |
| 5 | 35 | 7.201 | 233 | có | b braun surgical (1431) / aesculap (1136) / b braun medical industries (756) |
| 6 | 3 | 6.522 | 108 | có | randox laboratories (4796) / randox (1724) / randox laboratiories (2) |
| 7 | 6 | 6.477 | 164 | có | siemens healthcare diagnostic (3332) / siemens healthcare diagnostic product (1586) / siemens (977) |
| 8 | 2 | 5.990 | 95 |  | erba lachema (5288) / erba (702) |
| 9 | 3 | 5.968 | 395 |  | shenzhen mindray bio medical electronics (3834) / mindray (2129) / shenzhen mindray bio medical electronics co ltd mindray (5) |
| 10 | 5 | 5.922 | 44 |  | ningbo greetmed medical instrument (4040) / greetmed (1036) / ningbo greetmed (774) |

Cụm có nhiều tên nhất:

| # | số tên | dòng | nghi nối chuỗi | tên (3 đầu) |
|---|---|---|---|---|
| 5 | 35 | 7.201 | có | b braun surgical / aesculap / b braun medical industries |
| 73 | 19 | 1.245 | có | thermo fisher scientific / fisher / life technologie |
| 13 | 17 | 5.187 | có | abbott / abbott diagnostic korea / abbott medical |
| 29 | 17 | 2.996 | có | ashitaka factory of terumo / terumo việt nam / terumo |
| 1 | 12 | 33.154 | có | roche diagnostic / roche diagnostic suzhou / roche |

## 3. C: chỉ gắn cờ `model_mo_ta` (không loại khỏi identified)

Tiêu chí như v2 (≥3 từ có dấu; ≥60% token trùng `equipment_name`; chứa `không có`/`theo`/`các cỡ`). Dòng có cờ: **30.624** (4,76% identified): vn3 21.379, eq 13.910, phrase 1.622 (chồng lấn). Số model_loose bị coi là mô tả (dùng để loại khỏi bằng chứng B): 17.974. Không dòng nào bị loại; B0 dưới đây vẫn giữ 642.858 dòng. `C_flag_counts.csv`.

## 4. Tác động A và A+B (bản siết)

| kịch bản | dòng identified | số key | key 1 dòng | key ≥10 (dòng, %) | key ≥100 (dòng, %) |
|---|---|---|---|---|---|
| 0_hien_tai | 642.858 | 222.665 | 144.677 | 10.784 (270.469; 42,07%) | 216 (35.180; 5,47%) |
| A | 642.858 | 220.786 | 144.677 | 10.825 (275.920; 42,92%) | 234 (39.066; 6,08%) |
| A+B_v3 | 642.858 | 206.021 | 132.079 | 11.191 (296.258; 46,08%) | 290 (48.386; 7,53%) |

Đối chiếu v2 (B chưa siết, cùng A): A+B có 204.754 key; key ≥10: 11.216; key ≥100: 292.

Top 50 key (đủ ở `D_b0_top50.csv`):

| kịch bản | tổng dòng top 50 | key trùng top 50 hiện tại |
|---|---|---|
| 0_hien_tai | 14.343 | 50 |
| A | 15.430 | 45 |
| A+B_v3 | 16.305 | 41 |

30 mặt hàng đầu của `product_split.csv` (giai đoạn ≥ 2024-10-01; `D_top30_items.csv`). Tổng key của 30 mặt hàng: trước 4.424, A 4.300, A+B v3 3.948.

| # | mặt hàng | key trước | lớn nhất | key A | lớn nhất | key A+B v3 | lớn nhất |
|---|---|---|---|---|---|---|---|
| 1 | gel siêu âm | 222 | 170 | 222 | 170 | 195 | 170 |
| 2 | dung dịch pha loãng | 319 | 17 | 319 | 17 | 305 | 19 |
| 3 | dung dịch rửa | 279 | 76 | 279 | 76 | 273 | 76 |
| 4 | dây truyền máu | 165 | 80 | 136 | 127 | 126 | 128 |
| 5 | cồn 70 độ | 188 | 53 | 188 | 53 | 160 | 53 |
| 6 | đầu côn vàng | 108 | 151 | 107 | 151 | 97 | 174 |
| 7 | túi đựng nước tiểu | 85 | 179 | 81 | 192 | 75 | 192 |
| 8 | trang thiết bị y tế | 420 | 1 | 420 | 1 | 420 | 1 |
| 9 | dây truyền dịch | 170 | 23 | 135 | 44 | 128 | 44 |
| 10 | đầu côn xanh | 102 | 140 | 101 | 140 | 92 | 164 |
| 11 | dây garo | 104 | 75 | 92 | 87 | 81 | 145 |
| 12 | dây nối bơm tiêm điện | 134 | 116 | 126 | 127 | 119 | 128 |
| 13 | dung dịch rửa máy | 228 | 11 | 228 | 11 | 222 | 11 |
| 14 | khẩu trang y tế | 194 | 22 | 194 | 22 | 175 | 24 |
| 15 | giấy điện tim 6 cần | 145 | 22 | 145 | 22 | 135 | 22 |
| 16 | gel bôi trơn | 109 | 56 | 109 | 56 | 105 | 56 |
| 17 | que thử đường huyết | 166 | 20 | 165 | 20 | 156 | 21 |
| 18 | bơm tiêm 5ml | 46 | 86 | 41 | 87 | 35 | 87 |
| 19 | đè lưỡi gỗ | 88 | 100 | 82 | 106 | 75 | 106 |
| 20 | cồn 90 độ | 139 | 24 | 139 | 24 | 120 | 29 |
| 21 | dung dịch sát khuẩn tay nhanh | 156 | 21 | 156 | 21 | 133 | 24 |
| 22 | bộ nhuộm gram | 77 | 63 | 77 | 63 | 67 | 101 |
| 23 | cồn tuyệt đối | 142 | 21 | 142 | 21 | 120 | 32 |
| 24 | lam kính | 137 | 27 | 137 | 27 | 110 | 38 |
| 25 | bao cao su | 80 | 54 | 80 | 54 | 69 | 54 |
| 26 | kẹp rốn | 31 | 196 | 30 | 196 | 27 | 196 |
| 27 | kim chích máu | 120 | 40 | 117 | 40 | 102 | 41 |
| 28 | bơm tiêm 10ml | 43 | 81 | 38 | 83 | 35 | 83 |
| 29 | giấy in nhiệt | 157 | 16 | 157 | 16 | 142 | 16 |
| 30 | ống nghiệm heparin | 70 | 64 | 57 | 77 | 49 | 78 |

## 5. File soát tay

`merge_review_v3.csv`: toàn bộ 323 cụm ≥3 tên + 40 cụm 2 tên ngẫu nhiên (`random.Random(20261112)`); cột `cum_nghi_noi_chuoi`, `so_cap_khong_canh_truc_tiep`, `dau_hieu_may` là cờ tự động; `verdict`, `ghi_chu` để trống.

## Giới hạn

- Mô phỏng chưa soát tay; model chung hợp lệ vẫn chỉ là gợi ý. Bỏ model có cờ C và model <5 ký tự/không có chữ số làm B bỏ sót nhiều cặp thật (an toàn hơn, nhưng số key giảm ít hơn).
- Chuẩn hóa tên là heuristic; cụm 1 token sau chuẩn hóa vẫn nhiễu. `cum_nghi_noi_chuoi` chỉ phát hiện cấu trúc cụm, không chứng minh đúng/sai về chủ sở hữu.
- Không chạy lại Silver; không kiểm tác động lên Gold hay độ chính xác.
