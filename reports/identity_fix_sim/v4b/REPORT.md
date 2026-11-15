# v4b — v3 + verdict tay + luật a (tên trần) + luật b (dấu hiệu) + luật gia công (mô phỏng, chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858; 222.665 `comparison_key`). Script `reports/identity_fix_sim/v4b/simulate_v4b.py`. Mô phỏng trong bộ nhớ; bước này **không ghi config**. Biến thể `v3` tái hiện đúng 1.112 cụm / 89.177 dòng (assert).

## Đầu vào và quy tắc

- `v3/merge_review_v3.csv`: 363 dòng, verdict `dong_y` 326, `tach` 10, `loai_ten` 27; nguồn: Phu_ghi_chu_xac_nhan_15_11 19, duyet_theo_nhom_15_11 325, theo_goi_y_Phu_xac_nhan_15_11 19. Cả 363 cụm khớp đúng cụm v3 (so theo tên) và đúng cách đánh số `cluster_id`.
- `tach` và `loai_ten` xử lý giống nhau: tên trong `ten_can_tach_hoac_loai` rời cụm, đứng riêng, không làm bí danh và không làm cầu nối. Tên khớp đúng key trước; nếu không có và không có ghi chú `(trần)` thì khớp chuỗi con trong các thành viên của cụm (vd `npa de mexico` → mọi key có chuỗi này; `tên ghép huaian helen`). Chi tiết từng mục: `manual_exclusions.csv` (mục không khớp được: 0).
- **Verdict tay ưu tiên hơn luật a, b**: luật a, b chỉ áp cho 749 cụm v3 chưa soát tay (363 cụm đã soát giữ theo verdict). Cụm `dong_y` giữ nguyên như v3.
- **Luật a (sửa)**: chỉ chặn tên trần: key là đúng một địa danh (cụm từ tên tỉnh/thành Trung Quốc, Việt Nam; 196 cụm) hoặc thuộc {biotech, demo, prime, suture, sản xuất thương mại}. Không chặn dạng ngành + địa danh (`dược vật tư y tế hải dương`...).
- **Luật b (sửa)**: chỉ dùng dấu hiệu `csh`, `nsx`, `hãng sản xuất`, `chủ sở hữu`, `oem`, `cho`, `hoặc` (bỏ tiêu chí "chứa tên hai cụm").
- **Luật gia công (chốt 15/11)**: công ty con cùng chủ sở hữu thì gộp (B. Braun–Aesculap, Abbott–St. Jude); tên ghép gia công "A sản xuất cho B" đứng riêng (không gộp vào A, không gộp vào B); tên trần của mỗi hãng vẫn ở cụm của hãng đó. Trong mô phỏng: tên ghép (dấu hiệu) bị loại khỏi mọi cạnh trong cụm chưa soát.

## Kết quả

| biến thể | số cụm | hãng đổi tên | dòng đổi hãng | cụm v3 bị đổi do verdict tay | cụm v3 bị đổi do luật a, b (chưa soát) |
|---|---|---|---|---|---|
| v3 | 1.112 | 1.760 | 89.177 | 0 | 0 |
| v3+tay | 1.103 | 1.699 | 86.899 | 37 | 0 |
| v3+a+b (không tay) | 1.088 | 1.736 | 89.082 | 0 | 24 |
| v3+tay+a | 1.099 | 1.695 | 86.845 | 37 | 4 |
| v3+tay+b | 1.083 | 1.679 | 86.858 | 37 | 20 |
| v4b = v3+tay+a+b | 1.079 | 1.675 | 86.804 | 37 | 24 |

**v4b**: 1.079 cụm; 1.675 hãng đổi tên; **86.804 dòng đổi hãng** (13,50%); **24 cụm v3 bị đổi do luật a+b** (luật a riêng: 4; luật b riêng: 20); 37 cụm v3 bị đổi do verdict tay.
`nhựa y tế sài gòn` chung cụm với `nhựa y tế việt nam`: không.

### B0

| kịch bản | số key | key 1 dòng | key ≥10 (dòng; %) | key ≥100 (dòng; %) |
|---|---|---|---|---|
| 0_hien_tai | 222.665 | 144.677 | 10.784 (270.469; 42,07%) | 216 (35.180; 5,47%) |
| A | 220.786 | 144.677 | 10.825 (275.920; 42,92%) | 234 (39.066; 6,08%) |
| A+B_v3 | 206.021 | 132.079 | 11.191 (296.258; 46,08%) | 290 (48.386; 7,53%) |
| A+B_v3+tay | 206.511 | 132.502 | 11.186 (295.613; 45,98%) | 288 (47.953; 7,46%) |
| A+B_v4b (tay + luật a, b) | 206.542 | 132.547 | 11.186 (295.606; 45,98%) | 288 (47.953; 7,46%) |

### Key bị luật a chặn (tên trần)

Toàn Silver identified có 47 key thuộc luật a (1.019 dòng); 4 nằm trong cụm v3 chưa soát (bị loại khỏi cạnh). Đủ danh sách: `rule_a_blocked_keys.csv`. Key nằm trong cụm chưa soát:

| key | dòng | cụm v3 | lý do |
|---|---|---|---|
| biotech | 142 | 338 | từ chung cố định |
| suzhou | 34 | 726 | địa danh |
| fujian | 4 | 1039 | địa danh |
| hebei | 2 | 712 | địa danh |

### Key bị luật b (tên ghép dấu hiệu) tách khỏi cụm chưa soát: 20 key

Đủ danh sách cùng luật a: `rule_ab_affected_keys.csv`. 15 key nhiều dòng nhất:

| key | dòng | cụm v3 |
|---|---|---|
| hãng chủ sở hữu và sản xuất diagon | 9 | 91 |
| chủ sở hữu bruker daltonics gmbh co kg cơ sở sản xuất invivo biotech services | 6 | 962 |
| hsx dsrv inc csh siemens healthcare diagnostic product | 4 | 620 |
| vitaltec corporation hoặc covidien | 3 | 747 |
| số lưu hành 03 2022 dsc hãng sản xuất unisis | 3 | 577 |
| hãng chủ sở hữu và sản xuất vanguard diagnostic p | 3 | 861 |
| nouvag ag hãng csh richard wolf | 2 | 606 |
| new erie scientific llc cho hologic | 2 | 729 |
| hãng sản xuất máy chính progetti | 1 | 563 |
| tên chủ sở hữu nipro india corporation pvt ltd ấn độ hãng sản xuất nipro india | 1 | 1045 |
| quanta system spa hãng csh ems electro medical system | 1 | 486 |
| nsx biosphere medical sa pháp csh merit medical system | 1 | 508 |
| gebr renggli ag hoặc clinico medical sp z o o blonie k wroclawia | 1 | 1061 |
| bioteque medical phil inc csh bioteque | 1 | 1057 |
| biomet orthopedics và zimmer gmbh hoặc zimmer manufacturing b v mỹ và thụy sĩ | 1 | 1076 |

### Cụm v3 chưa soát bị đổi bởi luật a, b (10 cụm đổi nhiều dòng nhất)

Đủ: `rule_ab_changed_clusters.csv`.

| cụm v3 | số tên | dòng đổi | nguyên nhân | tên (dòng) |
|---|---|---|---|---|
| 338 | 2 | 48 | luat_a: biotech | biotech (142) \|\| create biotech (48) |
| 91 | 2 | 9 | luat_b: hãng chủ sở hữu và sản xuất diagon | diagon (937) \|\| hãng chủ sở hữu và sản xuất diagon (9) |
| 620 | 2 | 4 | luat_b: hsx dsrv inc csh siemens healthcare diagnostic product | dsrv (60) \|\| hsx dsrv inc csh siemens healthcare diagnostic product (4) |
| 747 | 2 | 3 | luat_b: vitaltec corporation hoặc covidien | vitaltec (30) \|\| vitaltec corporation hoặc covidien (3) |
| 577 | 2 | 3 | luat_b: số lưu hành 03 2022 dsc hãng sản xuất unisis | unisis (75) \|\| số lưu hành 03 2022 dsc hãng sản xuất unisis (3) |
| 962 | 2 | 3 | luat_b: chủ sở hữu bruker daltonics gmbh co kg cơ sở sản xuất invivo biotech ser | chủ sở hữu bruker daltonics gmbh co kg cơ sở sản xuất invivo biotech services (6) \|\| invivo biotech services ( |
| 726 | 2 | 3 | luat_a: suzhou | suzhou (34) \|\| suzhou weighi equipment (3) |
| 861 | 2 | 3 | luat_b: hãng chủ sở hữu và sản xuất vanguard diagnostic p | vanguard diagnostic p (15) \|\| hãng chủ sở hữu và sản xuất vanguard diagnostic p (3) |
| 606 | 2 | 2 | luat_b: nouvag ag hãng csh richard wolf | nouvag (66) \|\| nouvag ag hãng csh richard wolf (2) |
| 729 | 2 | 2 | luat_b: new erie scientific llc cho hologic | hologic (33) \|\| new erie scientific llc cho hologic (2) |

### Cổng dừng

| điều kiện | giá trị | ngưỡng dừng | vi phạm |
|---|---|---|---|
| số cụm v3 bị đổi do luật a+b | 24 | > 60 | không |
| % dòng ở key ≥10 | 45,98% | < 45% | không |
| key ≥1.000 dòng bị luật a/b tác động (bị loại khỏi cạnh hoặc đổi đại diện) | 0 bị loại khỏi cạnh; 0 đổi đại diện | ≥ 1 | không |

Kết luận cổng: **QUA**. Số dòng đổi đại diện do luật a, b so với v3+tay: 95 (24 key).

## Thông tin thêm

- 35 key trong cụm đã soát `dong_y` thuộc tên trần/dấu hiệu tên ghép; do verdict tay ưu tiên nên vẫn gộp như v3 (`info_dong_y_clusters_with_blocked_or_compound.csv`). Nếu chủ dự án muốn luật gia công áp cả vào các cụm này thì cần quyết định riêng.
- Bí danh cuối cùng (key → đại diện) của v4b: `alias_map_v4b.csv` (chưa ghi vào config).

## Giới hạn

- Mô phỏng chưa kiểm tay phần luật a, b (cụm chưa soát). Khớp chuỗi con cho mục `ten_can_tach_hoac_loai` không có key đúng là suy luận; xem `manual_exclusions.csv`.
- Chưa ghi config, chưa chạy Silver/Gold mẫu/test trong bước này.
