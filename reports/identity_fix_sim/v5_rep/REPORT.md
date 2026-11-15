# Luật chọn tên đại diện cụm hãng (quyết định 15/11, Phú Thanh) — kết quả áp dụng

Luật: đại diện = thành viên có nhiều dòng identified nhất, **bỏ qua** tên chứa từ chỉ địa điểm sản xuất (`factory, plant, office, facility, division, operations, manufacturing, nhà máy, chi nhánh`; danh sách ở `config/alias_representative_rules.json`, khớp nguyên token). Mọi tên của cụm đều chứa các từ này thì giữ luật cũ. Hòa: theo thứ tự chữ. Code: `identity_fixes.choose_representative` (+ `load_representative_rules`, `has_location_word`); sinh lại alias: `regen_aliases.py` (đã chạy với `--write`).

Silver chạy lại: run **`20261115_145502_505214`** (thay run trung gian `20261115_142158_233364`, cùng ngày). Kiểm bất biến (so hai bộ Parquet cùng truy vấn DuckDB 1GB, 1 luồng):

| chỉ số | trước (run 20261115_142158_233364) | sau (run 20261115_145502_505214) | |
|---|---|---|---|
| dòng Silver | 1.001.706 | 1.001.706 | giữ nguyên |
| identified | 642.858 | 642.858 | giữ nguyên |
| số `comparison_key` | 206.205 | 206.205 | giữ nguyên |
| key chỉ 1 dòng | 132.408 | 132.408 | giữ nguyên |
| key ≥10 dòng | 11.199 | 11.199 | giữ nguyên |
| dòng ở key ≥10 | 296.235 | 296.235 | giữ nguyên |
| % dòng identified ở key ≥10 | 46,08 | 46,08 | giữ nguyên |
| key ≥100 dòng | 289 | 289 | giữ nguyên |
| key lớn nhất (dòng) | 863 | 863 | giữ nguyên |
| `manufacturer_key` accepted | 19.756 | 19.756 | giữ nguyên |
| dòng identified có cờ `model_mo_ta` | 30.624 | 30.624 | giữ nguyên |

Đối chiếu từng dòng (ghép `source_id`, `verify_label_only.txt`): 0 dòng đổi `identity_tier`, `unit_compare`, `model_loose`, `model_mo_ta`, `product_group_*`; 22.078 dòng đổi `manufacturer_key` (nhãn), 21.351 dòng đổi `comparison_key` (chỉ phần hãng); 0 dòng đổi `comparison_key` mà không đổi `manufacturer_key`; không có nhãn mới nào nhận từ hai nhãn cũ khác nhau (không gộp thêm). 27 cặp nhãn cũ → mới: `silver_label_changes.csv`.

## Số cụm đổi đại diện: **27 / 1.079** cụm (v4b/B_clusters_v4b.csv)

Alias v4b 1.675 → v5 1.675 (số khóa nguồn không đổi, 83 dòng alias đổi khóa hoặc đích); 9 alias gốc (trong 144) phải đổi đích vì đích cũ là tên nhà máy: `config_retargeted_base_aliases.csv`; config vẫn 1.819 alias, không dây chuyền, không tự trỏ (assert + test). Danh sách đầy đủ 27 cụm: `rep_changes.csv`.

## 30 cụm lớn nhất (theo tổng dòng): đại diện cũ → mới

| # | số tên | tổng dòng | đại diện cũ | đại diện mới |
|---|---|---|---|---|
| 1 | 12 | 33.154 | roche diagnostic | (giữ) |
| 2 | 6 | 13.454 | nhựa y tế việt nam | (giữ) |
| 3 | 9 | 12.177 | beckman coulter | (giữ) |
| 4 | 3 | 7.964 | mti diagnostic | (giữ) |
| 5 | 35 | 7.201 | b braun surgical | (giữ) |
| 6 | 3 | 6.522 | randox laboratories | (giữ) |
| 7 | 6 | 6.477 | siemens healthcare diagnostic | (giữ) |
| 8 | 2 | 5.990 | erba lachema | (giữ) |
| 9 | 3 | 5.968 | shenzhen mindray bio medical electronics | (giữ) |
| 10 | 5 | 5.922 | ningbo greetmed medical instrument | (giữ) |
| 11 | 5 | 5.762 | đầu tư và thương mại an lành | (giữ) |
| 12 | 2 | 5.437 | abbott ireland diagnostic division | abbott ireland |
| 13 | 17 | 5.187 | abbott | (giữ) |
| 14 | 2 | 4.966 | chỉ phẫu thuật cpt | (giữ) |
| 15 | 2 | 4.541 | biosystems | (giữ) |
| 16 | 6 | 4.353 | nam khoa | (giữ) |
| 17 | 9 | 4.227 | sysmex | (giữ) |
| 18 | 4 | 3.958 | tosoh | (giữ) |
| 19 | 5 | 3.807 | tanaphar | (giữ) |
| 20 | 2 | 3.638 | instrumentation laboratory | (giữ) |
| 21 | 6 | 3.631 | medicon hellas | (giữ) |
| 22 | 9 | 3.573 | nhà máy trang thiết bị y tế usm healthcare | usm healthcare |
| 23 | 7 | 3.345 | covidien | (giữ) |
| 24 | 11 | 3.125 | merck | (giữ) |
| 25 | 5 | 3.122 | đầu tư y tế an phú | (giữ) |
| 26 | 4 | 3.106 | fujirebio diagnostic | (giữ) |
| 27 | 3 | 3.080 | công nghệ lavitec | (giữ) |
| 28 | 17 | 2.996 | ashitaka factory of terumo | terumo việt nam |
| 29 | 2 | 2.829 | orthon innovations | (giữ) |
| 30 | 4 | 2.819 | vật tư y tế hồng thiện mỹ | (giữ) |

Trong 30 cụm lớn nhất có 3 cụm đổi.

## Cụm trong `v4b/rep_names_suspect.csv`: 27 / 106 đổi

| cụm v4b | số tên | tổng dòng | đại diện cũ | đại diện mới |
|---|---|---|---|---|
| 12 | 2 | 5.437 | abbott ireland diagnostic division | abbott ireland |
| 22 | 9 | 3.573 | nhà máy trang thiết bị y tế usm healthcare | usm healthcare |
| 28 | 17 | 2.996 | ashitaka factory of terumo | terumo việt nam |
| 63 | 8 | 1.495 | fujifilm material manufacturing | fujifilm |
| 75 | 4 | 1.129 | arkray factory | arkray |
| 84 | 7 | 974 | nipro corporation odate factory | nipro |
| 96 | 4 | 885 | medtronic puerto rico operations | medtronic sofamor danek deggendorf |
| 122 | 2 | 708 | citotest labware manufacturing | citotest |
| 123 | 7 | 699 | fresenius medical care deutschland gmbh st wendel plant | fresenius medical care |
| 133 | 4 | 630 | điện tử và công nghệ sinh học tesla việt nam chi nhánh hà nội | tesla |
| 150 | 7 | 554 | smith nephew inc endoscopy division | smith nephew |
| 164 | 4 | 491 | giải pháp y sinh abt chi nhánh long hậu | abt |
| 177 | 2 | 432 | abbott diagnostic medical co ltd chiba plant | abbott diagnostic medical |
| 246 | 2 | 280 | techno path manufacturing | techno path |
| 283 | 2 | 238 | chi nhánh công ty tnhh dược phẩm quốc tế tại long an | chi công ty tnhh dược phẩm quốc tế tại long an |
| 373 | 2 | 164 | shandong chengwu medical product factory | shandong chengwu |
| 377 | 3 | 161 | smiths healthcare manufacturing de c v | smiths medical asd |
| 478 | 3 | 108 | welford manufacturing m | welford |
| 479 | 3 | 107 | dược hậu giang chi nhánh nhà máy dược phẩm dhg tại hậu giang | dược phẩm dhg |
| 504 | 2 | 99 | cathay manufacturing | cathay |
| 659 | 2 | 47 | vincent medical manufacturing | vincent medical |
| 694 | 3 | 41 | kubota manufacturing | kubota |
| 711 | 2 | 35 | hospitech manufacturing services | hospitech |
| 721 | 3 | 33 | arthrex inc hoặc arthrex manufacturing inc hoặc pearsalls | arthrex inc hoặc pearsalls |
| 867 | 2 | 15 | formosa biomedical technology corp yilan factory | formosa biomedical technology |
| 878 | 2 | 14 | chi nhánh công ty tnhh dược phẩm nam sơn | dược phẩm nam sơn |
| 997 | 2 | 6 | nhà máy phacogen | phacogen |

79 cụm còn lại giữ đại diện: tên dài nhưng không chứa từ trong danh sách (vd tên dài chỉ vì ghi đủ pháp nhân), hoặc mọi tên đều chứa từ → giữ luật cũ. Bảng đầy đủ: `rep_suspect_old_new.csv`.

## Điểm cần chủ dự án để ý (luật đã áp đúng chữ, chưa chỉnh)

- Cụm 96: `medtronic puerto rico operations` (649) → `medtronic sofamor danek deggendorf` (97): cả 3 tên còn lại của cụm có chữ `operations` (bị bỏ qua) trừ `medtronic sofamor danek deggendorf` (97 dòng), nên tên đó (một nhà máy ở Đức, không có tên trần `medtronic`) thành đại diện.
- Cụm 377: `smiths healthcare manufacturing de c v` → `smiths medical asd`; cụm 721: → `arthrex inc hoặc pearsalls` (tên ghép "hoặc" còn nằm trong cụm).
- Cụm 283: đại diện mới `chi công ty tnhh dược phẩm quốc tế ...` (5 dòng, biến thể gõ thiếu chữ "nhánh" của tên cũ "chi nhánh công ty ... tại long an" 233 dòng; không khớp cụm "chi nhánh" nên không bị bỏ qua).
- Cụm 28: `ashitaka factory of terumo` → `terumo việt nam` (không có tên trần `terumo` trong cụm).
- `fujifilm material manufacturing` không còn là đại diện nên thành khóa nguồn alias; 8 dòng `needs_review`/pending (`oem_relationship_v1`) vẫn giữ nhãn cũ (`manufacturer_rule` = oem_relationship_v1, không qua alias; chưa tìm hiểu sâu cơ chế). Không ảnh hưởng `comparison_key` vì chỉ dòng identified có key.

## Gold mẫu và test

- `gold_load.py --sample 24` chạy KHÔNG truyền `--silver-run`: in `Run Silver: 20261115_145502_505214 (tự lấy: run duy nhất trong Silver)`, 18/18 điều kiện đạt, 25.041 dòng (`gold_sample24_output.txt`, `reports/gold_load/reconcile_20261115_150434_sample.json`).
- Test: `python -m unittest discover -s tests` → 225 test OK (trước 210 + 1 fail). Test `dược phẩm dhg mtv` qua mà không sửa test: đại diện mới `dược phẩm dhg`.
- Silver chạy 444,9 s (7,4 phút); RAM đỉnh tiến trình 1.212 MB (`silver_run_output.txt`).
