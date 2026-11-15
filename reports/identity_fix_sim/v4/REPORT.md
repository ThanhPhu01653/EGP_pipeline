# v4 — luật chung a (danh sách chặn) và b (tên ghép không làm cầu nối) trên mô phỏng v3 (chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858). Script `reports/identity_fix_sim/v4/simulate_v4.py`, seed 20261112. Mô phỏng trong bộ nhớ; **chưa ghi config, chưa chạy Silver, chưa nạp Gold**. Biến thể `v3` trong script tái hiện đúng mô phỏng v3 (assert: 1.112 cụm; 1.760 hãng đổi tên; 89.177 dòng). A và C giữ nguyên (xem `v3/REPORT.md`).

## Quy ước về `verdict` (chủ dự án chốt 12/11)

- File chuẩn: `reports/identity_fix_sim/v3/merge_review_v3.csv` (cột `verdict` do chủ dự án điền: `dong_y` | `tach` | `loai_ten`; cột `ten_can_tach_hoac_loai` chép từ bản gợi ý). Bản trong `reports/rules_tuning_v1/Claude outputs/` chỉ tham khảo, không dùng làm đầu vào.
- **verdict: Phú Thanh duyệt; 325 cụm dong_y duyệt theo nhóm dựa trên gợi ý** (dòng có `verdict` trống mà `goi_y_verdict` = `dong_y` coi là `dong_y`).
- Trạng thái lúc ghi báo cáo: cột `verdict` **vẫn trống ở cả 363 dòng**; chưa có cụm nào được áp. Bước ghi config và chạy Silver chờ chủ dự án điền xong `verdict`.

## Luật a: danh sách chặn

Một key hãng mà **mọi token** thuộc danh sách địa danh (cụm từ tên tỉnh/thành Trung Quốc, Việt Nam; 196 cụm) hoặc từ chung (117 token: `prime`, `suture`, `demo`, `sản xuất thương mại`, `medical`, `group`...) thì không được làm bí danh và không được làm cầu nối (cạnh có key đó bị bỏ). Danh sách nằm trong `simulate_v4.py` (`PLACE_PHRASES`, `GENERIC`). Địa danh khớp theo cụm từ, không theo token đơn ("an phú", "bình an", "gia hưng" là tên công ty, không bị chặn).

- Key bị chặn trong toàn Silver identified: 135 key (1.979 dòng); trong đó nằm trong cụm v3: **35 key** (`rule_a_blocked_keys.csv`).
- Cạnh bị bỏ: 36. **Cụm v3 bị đổi chỉ do luật a: 27** (10.208 dòng thuộc các cụm đó); số cụm sau: 1.098; dòng đổi hãng 88.087 (v3: 89.177).

## Luật b: tên ghép không làm cầu nối

Key là tên ghép nếu (i) có token `csh`, `nsx`, `oem`, `cho` hoặc cụm `hãng sản xuất`, `chủ sở hữu`; hoặc (ii) chứa trọn tên (key thành viên) của ≥2 cụm lõi khác nhau ở hai vị trí không chồng nhau (tên lồng nhau như `abbott` và `abbott ireland` không tính). Tên ghép **không nối hai cụm**: mỗi tên ghép chỉ được gắn vào một cụm (cụm có nhiều model chung hợp lệ nhất với nó); cạnh sang cụm khác và cạnh giữa hai tên ghép bị bỏ. Dấu `cho` đúng như yêu cầu (token riêng); có thể bắt nhầm tên thật chứa `cho`, cần soát.

- Key tên ghép: 1.957 (dấu hiệu: 721; chứa 2 cụm: 1.236); nằm trong cụm v3: **262 key** (`rule_b_compound_keys.csv`). Tên ghép bị gắn vào ≥2 cụm trong v3 và phải chọn một: 0.
- **Cụm v3 bị đổi chỉ do luật b: 131** (72.208 dòng); số cụm sau: 986; dòng đổi hãng 83.968.

## Tổng hợp

| biến thể | số cụm | hãng đổi tên | dòng đổi hãng | cụm v3 bị đổi | dòng của cụm v3 bị đổi | dòng đổi đại diện so v3 | cụm nghi nối chuỗi |
|---|---|---|---|---|---|---|---|
| v3 (gốc) | 1.112 | 1.760 | 89.177 | 0 | 0 | 0 | 170 |
| v3+a | 1.098 | 1.725 | 88.087 | 27 | 10.208 | 1.124 | 165 |
| v3+b | 986 | 1.577 | 83.968 | 131 | 72.208 | 5.326 | 157 |
| v3+a+b | 1.018 | 1.618 | 86.796 | 108 | 26.934 | 2.532 | 157 |
| v3+a+b(chỉ dấu hiệu i) | 1.079 | 1.704 | 87.979 | 46 | 12.274 | 1.232 | 164 |

Dòng cuối là biến thể tham khảo: luật b chỉ dùng dấu hiệu (i), bỏ tiêu chí (ii) "chứa trọn tên hai cụm" (tiêu chí (ii) nhiễu hơn: xem top 30). Không dùng làm kết quả chính.

Kiểm tra `nhựa y tế sài gòn` và `nhựa y tế việt nam`: cùng cụm ở v3: không, v3+a: không, v3+b: không, v3+a+b: không, v3+a+b(chỉ dấu hiệu i): không.

## 30 cụm v3 đổi nhiều dòng nhất (v3 → v3+a+b)

`dong_doi_dai_dien` = số dòng identified có hãng đại diện khác nhau giữa v3 và v3+a+b (không phải tổng dòng của cụm). Đủ cột và chỗ điền `verdict`, `ghi_chu`: `rule_ab_top30_changes.csv`; mọi cụm bị đổi: `rule_ab_changed_clusters.csv`.

| # | cụm v3 | tên (dòng) trong v3 | dòng đổi | nguyên nhân | mảnh mới |
|---|---|---|---|---|---|
| 1 | 83 | huaian helen medical instrument (541) / huaian angel medical instrument (334) / huaian helen (153) … (6 tên) | 362 | luat_a: huaian | huaian [rời cụm] ## huaian angel medical instrument / huaian angel medical ## huaian helen medical instrument / huaian helen |
| 2 | 43 | prime tech surgico (1822) / prime (165) / prime tech (75) … (6 tên) | 307 | luat_a: prime; prime tech \| luat_b: prime tech surgico cán dao mổ huai | prime tech surgico / prime [rời cụm] |
| 3 | 162 | ethicon endo surgery de c v planta ii (261) / ethicon endo surgery de c v planta ii npa de mexico s de r l de c v (140) / npa de mexico s de r l de c v (115) … (5 tên) | 257 | luat_b: ethicon endo surgery de c v planta ii npa de mexico s de r l d | ethicon endo surgery de c v planta ii npa de mexico s de r l de c v / npa de mexico s de r l de c v ## ethicon endo surgery de c v planta ii [rời cụm] |
| 4 | 101 | medtronic puerto rico operations (649) / 1 medtronic puerto rico operations co 2 medtronic sofamor danek deggendorf (118) / medtronic sofamor danek deggendorf (97) … (4 tên) | 236 | luat_b: medtronic sofamor danek deggendorf gmbh medtronic puerto rico  | medtronic puerto rico operations / 1 medtronic puerto rico operations co 2 medtronic sofamor danek deggendorf [rời cụm] |
| 5 | 289 | jiangsu angel medical instrument (90) / jiangsu (87) / jiangsu angel (32) … (5 tên) | 150 | luat_a: jiangsu | jiangsu angel medical instrument / jiangsu [rời cụm] ## jiangsu angel / jiangsu angel instrument |
| 6 | 50 | tianjin grand paper industry (1548) / tianjin grand paper (287) / tianjin (108) … (4 tên) | 108 | luat_a: tianjin | tianjin grand paper industry / tianjin grand paper ## tianjin [rời cụm] |
| 7 | 388 | st jude medical costa rica ltda (72) / abbott medical st jude medical costa rica ltda (36) / st jude medical st jude medical costa rica ltda (24) … (6 tên) | 89 | luat_b: st jude medical costa rica ltda st jude medical brasil ltda; a | st jude medical costa rica ltda / abbott medical st jude medical costa rica ltda [rời cụm] |
| 8 | 354 | sensa core medical instrumentation (99) / sensa core (83) | 83 | luat_b: sensa core medical instrumentation | sensa core medical instrumentation / sensa core [rời cụm] |
| 9 | 184 | viant medical (360) / medtronic perfusion system viant medical (47) / viant medical inc medtronic grand rapids (20) … (4 tên) | 70 | luat_b: medtronic perfusion system viant medical; viant medical inc me | viant medical / medtronic perfusion system viant medical [rời cụm] |
| 10 | 378 | integra neurosciences pr (104) / integra neurosciences pr cho integra lifesciences ireland (59) / intetgra neurosciences pr cho integra lifesciences ireland (3) | 62 | luat_b: intetgra neurosciences pr cho integra lifesciences ireland; in | integra neurosciences pr / integra neurosciences pr cho integra lifesciences ireland [rời cụm] |
| 11 | 282 | sharma (198) / sharma ortho system (52) | 52 | luat_b: sharma ortho system | sharma / sharma ortho system [rời cụm] |
| 12 | 381 | ortho technology (115) / ortho technology inc ortho organizers (26) / ortho organizers inc ortho technology (24) | 50 | luat_b: ortho organizers inc ortho technology; ortho technology inc or | ortho technology / ortho technology inc ortho organizers [rời cụm] |
| 13 | 338 | biotech (142) / create biotech (48) | 48 | luat_a: biotech | biotech / create biotech [rời cụm] |
| 14 | 586 | fujifilm irvine scientific (35) / fujifilm irvine scientific inc fisi (23) / irvine scientific (17) | 40 | luat_b: fujifilm irvine scientific inc fisi; fujifilm irvine scientifi | fujifilm irvine scientific / fujifilm irvine scientific inc fisi [rời cụm] |
| 15 | 326 | rudolf riester (167) / riester (34) | 34 | luat_b: rudolf riester | rudolf riester / riester [rời cụm] |
| 16 | 344 | nolato treff (157) / nolato treff ag thụy sỹ hamilton bonaduz (30) | 30 | luat_b: nolato treff ag thụy sỹ hamilton bonaduz | nolato treff / nolato treff ag thụy sỹ hamilton bonaduz [rời cụm] |
| 17 | 312 | găng tay bình phước (183) / bình phước (28) / găng tay bình phước công ty tnhh thương mại dịch vụ mb regentox việt nam (2) | 28 | luat_a: bình phước | bình phước [rời cụm] ## găng tay bình phước / găng tay bình phước công ty tnhh thương mại dịch vụ mb regentox việt nam |
| 18 | 644 | nunc a s thermo fisher scientific (28) / nunc a s (27) | 27 | luat_b: nunc a s thermo fisher scientific | nunc a s thermo fisher scientific / nunc a s [rời cụm] |
| 19 | 591 | philips medizin systeme böblingen (46) / philips medizin systeme böblingen gmbh philips medical system boeblingen (26) | 26 | luat_b: philips medizin systeme böblingen gmbh philips medical system  | philips medizin systeme böblingen / philips medizin systeme böblingen gmbh philips medical system boeblingen [rời cụm] |
| 20 | 409 | hoya lamphun ltd thái lan thiết kế và phát triển hoya medical (129) / hoya lamphun (22) | 22 | luat_b: hoya lamphun ltd thái lan thiết kế và phát triển hoya medical | hoya lamphun ltd thái lan thiết kế và phát triển hoya medical / hoya lamphun [rời cụm] |
| 21 | 711 | pakgent bioscience suzhou (20) / pakgent bioscience (12) / pakgent (9) | 21 | luat_b: pakgent bioscience suzhou; pakgent bioscience | pakgent bioscience suzhou / pakgent bioscience [rời cụm] |
| 22 | 33 | ventana medical system (2661) / ventana medical system inc roche diagnostic suzhou (21) | 21 | luat_b: ventana medical system inc roche diagnostic suzhou | ventana medical system / ventana medical system inc roche diagnostic suzhou [rời cụm] |
| 23 | 98 | taizhou kangjian medical equipment (622) / taizhou kangjian (245) / taizhou (20) … (4 tên) | 20 | luat_a: taizhou | taizhou [rời cụm] ## taizhou kangjian medical equipment / taizhou kangjian |
| 24 | 761 | arrow international cr a s (14) / arrow international cr a s arrow internacional de chihuahua s a de c v (9) / arrow international cr a s séc arrow internacional de chihuahua s a de c v (6) … (4 tên) | 16 | luat_b: arrow international cr a s arrow internacional de chihuahua s  | arrow international cr a s / arrow international cr a s arrow internacional de chihuahua s a de c v [rời cụm] |
| 25 | 100 | medtronic mexico s de r l de cv (874) / medtronic heart valves division medtronic mexico s de r l de cv (16) | 16 | luat_b: medtronic heart valves division medtronic mexico s de r l de c | medtronic mexico s de r l de cv / medtronic heart valves division medtronic mexico s de r l de cv [rời cụm] |
| 26 | 60 | fisher diagnostic (1563) / siemens healthcare diagnostic manufacturing ltd fisher diagnostic (10) / fisher diagnostic chủ sỡ hữu abbott laboratories diagnostic division (4) | 14 | luat_b: fisher diagnostic chủ sỡ hữu abbott laboratories diagnostic di | fisher diagnostic / siemens healthcare diagnostic manufacturing ltd fisher diagnostic [rời cụm] |
| 27 | 570 | new deantronics taiwan (67) / covidien new deantronics taiwan (14) | 14 | luat_b: covidien new deantronics taiwan | new deantronics taiwan / covidien new deantronics taiwan [rời cụm] |
| 28 | 208 | shenzhen medke technology (340) / shenzhen medke (16) / shenzhen (14) … (4 tên) | 14 | luat_a: shenzhen | shenzhen medke technology / shenzhen medke ## shenzhen [rời cụm] |
| 29 | 657 | goodman medical ireland (39) / goodman co ltd goodman research center goodman medical ireland (13) | 13 | luat_b: goodman co ltd goodman research center goodman medical ireland | goodman medical ireland / goodman co ltd goodman research center goodman medical ireland [rời cụm] |
| 30 | 529 | dược vật tư y tế hải dương (83) / dược vtyt hải dương (12) | 12 | luat_a: dược vật tư y tế hải dương; dược vtyt hải dương | dược vật tư y tế hải dương / dược vtyt hải dương [rời cụm] |

## Tác động B0 (A + B với luật a, b)

| kịch bản | số key | key 1 dòng | key ≥10 (dòng; %) | key ≥100 (dòng; %) |
|---|---|---|---|---|
| 0_hien_tai | 222.665 | 144.677 | 10.784 (270.469; 42,07%) | 216 (35.180; 5,47%) |
| A | 220.786 | 144.677 | 10.825 (275.920; 42,92%) | 234 (39.066; 6,08%) |
| A+B_v3 | 206.021 | 132.079 | 11.191 (296.258; 46,08%) | 290 (48.386; 7,53%) |
| A+B_v4 (luật a, b) | 206.560 | 132.633 | 11.177 (295.794; 46,01%) | 289 (48.283; 7,51%) |

## Giới hạn

- Danh sách chặn là heuristic do tôi soạn từ tên tỉnh/thành và từ chung phổ biến; có thể thiếu hoặc chặn thừa (xem `rule_a_blocked_keys.csv`). Luật b với token `cho` có thể bắt nhầm.
- Chưa soát tay; cụm v3 đã được chủ dự án duyệt theo nhóm sẽ bị luật a, b ảnh hưởng nên cần đối chiếu 30 cụm đầu trước khi ghi config.
- Chưa ghi config, chưa chạy lại Silver, chưa chạy `gold_load.py --sample 24`, chưa chạy `report_facts` và test sau thay đổi (không có thay đổi mã/config trong bước này).
