# v4b — kết quả áp dụng vào Silver (15/11/2026)

Thực hiện sau khi mô phỏng v4b qua cổng dừng (`gate_check.csv`). Silver run **`20261115_142158_233364`** (thay `20261031_222552_210629`); bản sao Silver cũ: `data/silver_backup_20261031_222552_210629/` (ngoài git).

## Trước và sau (cùng truy vấn DuckDB trên hai bộ Parquet)

| chỉ số | trước (run 20261031_222552_210629) | sau (run 20261115_142158_233364) | mô phỏng v4b |
|---|---|---|---|
| dòng Silver / identified | 1.001.706 / 642.858 | 1.001.706 / 642.858 | không đổi |
| số `comparison_key` | 222.665 | **206.205** | 206.542 |
| key chỉ 1 dòng | 144.677 (64,98%) | 132.408 (64,21%) | 132.547 |
| key ≥10 dòng | 10.784 key; 270.469 dòng = **42,07%** | 11.199 key; 296.235 dòng = **46,08%** | 11.186 key; 45,98% |
| key ≥100 dòng | **216** (35.180 dòng; 5,47%) | **289** (48.112 dòng; 7,48%) | 288 |
| key lớn nhất | 754 dòng | 863 dòng | |
| `manufacturer_key` accepted | 21.431 | 19.756 | |
| cột `model_mo_ta` | không có | 36.850 dòng có cờ (30.624 identified) | 30.624 identified |

Đối chiếu từng dòng (`verify_silver_after.txt`, ghép theo `source_id`, 1.001.706 dòng): chỉ đổi `manufacturer_key` (90.167 dòng), `manufacturer_rule` (88.906), `unit_compare` (10.500), `comparison_key` (95.624), `product_group_l1/l2/source` (4.678 / 6.020 / 5.935; do `key_majority` theo key mới), `transform_run_id`; `identity_tier`, đơn vị chuẩn, giá, tên không đổi; `comparison_key` = hãng|model|`unit_compare` ở mọi dòng identified (0 lệch). Ví dụ: `nhựa y tế sài gòn|kr|cái` 27 dòng vẫn tách khỏi `nhựa y tế việt nam|kr|cái` 352 dòng.

## Thời gian và RAM (Silver đầy đủ, 183 chunk)

- Thời gian: **510 s (8,5 phút)** (run mới) so với ~430 s (7,2 phút) của run `20261031_222552_210629` (log 15:25:52 → 15:33:02 UTC): +19%; nguyên nhân dự kiến là bước hậu xử lý A và cờ C trên từng dòng, chưa đo riêng thời gian từng bước.
- RAM đỉnh tiến trình Silver (`ru_maxrss` của tiến trình con): **1.203 MB**; ngay sau bước A: 1.076 MB. RAM đỉnh của run trước **không được ghi lại** nên không so được; bước A dùng đúng cơ chế đọc/ghi của `apply_key_majority` (pyarrow đọc từng file Parquet, không pandas).

## `gold_load.py --sample 24` (KHÔNG chạy toàn bộ)

`--silver-run 20261115_142158_233364` bắt buộc (mã vẫn mặc định run cũ nên lần gọi đầu dừng với "Silver không chỉ có run ..."; không sửa `gold_load.py`). Kết quả: **18/18 điều kiện đạt**, 25.041 dòng, không lỗi vì cột `model_mo_ta` (`reports/gold_load/reconcile_20261115_143122_sample.json`). `gold_staging` chứa kết quả mẫu này; schema `gold` vẫn chưa tồn tại.

## 23 đích alias cũ được viết lại (cũ → mới)

Khóa nguồn alias giữ nguyên; chỉ đích đổi vì đích cũ nay là hãng bị gộp (tránh dây chuyền). Alias chỉ tra một lần.

| # | khóa nguồn | đích cũ | đích mới |
|---|---|---|---|
| 1 | aesculap chifa sp z o o ul | aesculap chifa | b braun surgical |
| 2 | archem saglik sanayi ve ticaret a s | archem sağlık sanayi ve tic a ş | archem |
| 3 | archem sağlık san ve tic a ş | archem sağlık sanayi ve tic a ş | archem |
| 4 | archem saglik sanayi ve tic a s | archem sağlık sanayi ve tic a ş | archem |
| 5 | thương mại thiết bị y tế nhật minh | thương mại và thiết bị y tế nhật minh | nhật minh |
| 6 | tianjin grandpaper | tianjin grand paper | tianjin grand paper industry |
| 7 | becton dickinson | becton dickinson and | becton dickinson and company bd |
| 8 | siemens healthcare diagnostic inc walpole usa | siemens healthcare diagnostic inc walpole | siemens healthcare diagnostic |
| 9 | mani inc takanezawa factory mani hanoi co ltd pho yen factory nhật bản | mani inc takanezawa factory mani hanoi co ltd pho yen factory | mani |
| 10 | mani inc takanezawa factort mani hanoi co ltd pho yen factory | mani inc takanezawa factory mani hanoi co ltd pho yen factory | mani |
| 11 | ningbo great moutain | ningbo great mountain | ningbo great mountain medical instrument |
| 12 | fujifilm healthcare manufacturing corporation kashiwa office | fujifilm healthcare manufacturing corporation sano office | fujifilm material manufacturing |
| 13 | fujifilm healthcare manufacturing corporation hanamaki office | fujifilm healthcare manufacturing corporation sano office | fujifilm material manufacturing |
| 14 | dv và tm nam khoa | dv tm nam khoa | nam khoa |
| 15 | bilimsel tibbi | bilimsel tıbbi | bilimsel tıbbi ürünler |
| 16 | tm dv giấy hải anh | tmdv giấy hải anh | hải anh |
| 17 | suzhou xinrong best instrumentco | suzhou xinrong best instrument | suzhou xinrong best medical instrument |
| 18 | terumo bct việt nam | terumo bct vietnam | ashitaka factory of terumo |
| 19 | medtronic puerto rico operations co medtronic sofamor danek deggendorf | 1 medtronic puerto rico operations co 2 medtronic sofamor danek deggendorf | medtronic puerto rico operations |
| 20 | hoá chất và ttbyt thuận phát | hóa chất và ttbyt thuận phát | hóa chất và trang thiết bị y tế thuận phát |
| 21 | turkuaz medikal kozmetik ve dis ticaret ltd sti | turkuaz medikal kozmetik ve dis tic ltd sti | turkuaz |
| 22 | omron healthcare manufacturing việt nam | omron healthcare manufacturing vietnam | omron |
| 23 | ttb y tế thời thanh bình | ttbyt thời thanh bình | thời thanh bình |

Lưu ý (ví dụ cần soát): `fujifilm healthcare manufacturing corporation kashiwa office/hanamaki office` → `fujifilm material manufacturing`; `terumo bct việt nam` → `ashitaka factory of terumo`; `becton dickinson and` → `becton dickinson and company bd`.

## Test thất bại trước khi sửa (alias mới đụng giá trị test): giá trị cũ → giá trị mới → luật → đúng/sai

Trước khi đổi alias: 179/179 OK. Sau: 4 assertion fail (3 hàm) trong `tests/test_identity_rules.py`.

| # | test (giá trị) | cũ → mới | luật gây ra | kết luận |
|---|---|---|---|---|
| 1 | `test_manufacturer_real_parentheses_content_not_removed` (`Roche Diagnostics (Suzhou) Ltd`) | `roche diagnostic suzhou` → `roche diagnostic` (rule `manufacturer_alias_v1`) | gộp hãng theo chủ sở hữu (thay quy tắc 25/10); nhà máy cùng chủ | **Đúng luật** → đã sửa test |
| 2 | `test_manufacturer_real_hyphenated_country_cut_with_separator` (`beckman coulter ireland inc., ai-len`) | `beckman coulter ireland` → `beckman coulter` (rule country_strip → alias; `manufacturer_country_cut` vẫn `ai len`) | gộp công ty con cùng chủ (cụm Beckman, `dong_y`) | **Đúng luật** → đã sửa test (giữ kiểm tra cắt tên nước) |
| 3 | `test_manufacturer_v15_vietnamese_new_phrases_both_ends` (`tổng công ty cổ phần y tế danameco`) | `y tế danameco` → `danameco` | alias `y tế danameco` → `danameco` (cụm ngành + tên, đại diện ngắn) | **Đúng luật** → đã sửa test |
| 4 | cùng test (`dược phẩm dhg mtv`) | `dược phẩm dhg` → `dược hậu giang chi nhánh nhà máy dược phẩm dhg tại hậu giang` | gộp hãng; đại diện cụm = key nhiều dòng nhất | **Đại diện dài, có chữ chi nhánh/nhà máy** → **KHÔNG sửa test**, còn fail, chờ chủ dự án quyết cách chọn tên đại diện |

## Cách hiện tại chọn tên đại diện của cụm

Đại diện = thành viên có **nhiều dòng identified nhất** trong cụm; hòa thì theo thứ tự chữ (`identity_fixes.choose_representative`, đúng như mô phỏng v2–v4b). Không xét độ dài, không xét chữ như nhà máy/chi nhánh/địa chỉ. Hệ quả: 106/1.079 cụm (38.174 dòng) có đại diện dài >40 ký tự hoặc chứa factory/plant/office/chi nhánh/nhà máy/division/manufacturing/operations...: `rep_names_suspect.csv`. Chưa đổi luật chọn tên.

## 30 cụm lớn nhất (theo tổng dòng) và tên đại diện hiện tại

| # | số tên | tổng dòng | đại diện hiện tại (dòng) | đánh dấu dài/nhà máy | vài tên còn lại |
|---|---|---|---|---|---|
| 1 | 12 | 33.154 | roche diagnostic (29.306) |  | roche diagnostic suzhou (2975) || roche (365) || roche diagnostic international (296) |
| 2 | 6 | 13.454 | nhựa y tế việt nam (13.411) |  | cổ phàn nhựa y tế việt nam (16) || nhựa vtyt việt nam mpv (13) || nhựa việt nam (11) |
| 3 | 9 | 12.177 | beckman coulter (9.193) |  | beckman coulter ireland (2788) || beckman coulter mishima k k (106) || beckman coulter laboratory system suzho |
| 4 | 3 | 7.964 | mti diagnostic (7.915) |  | mti (48) || mti diagnostic nhà máy lắp ráp shenzhen corley bio medical (1) |
| 5 | 35 | 7.201 | b braun surgical (1.431) |  | aesculap (1136) || b braun medical industries (756) || b braun việt nam (620) |
| 6 | 3 | 6.522 | randox laboratories (4.796) |  | randox (1724) || randox laboratiories (2) |
| 7 | 6 | 6.477 | siemens healthcare diagnostic (3.332) |  | siemens healthcare diagnostic product (1586) || siemens (977) || siemens healthcare diagnostic inc walpole (29 |
| 8 | 2 | 5.990 | erba lachema (5.288) |  | erba (702) |
| 9 | 3 | 5.968 | shenzhen mindray bio medical electronics (3.834) |  | mindray (2129) || shenzhen mindray bio medical electronics co ltd mindray (5) |
| 10 | 5 | 5.922 | ningbo greetmed medical instrument (4.040) |  | greetmed (1036) || ningbo greetmed (774) || ningbo greetmed medical (67) |
| 11 | 5 | 5.762 | đầu tư và thương mại an lành (3.983) |  | an lành (1759) || công tnhh đầu tư và thương mại an lành (12) || đầu tư và thường mại an lành (6) |
| 12 | 2 | 5.437 | abbott ireland diagnostic division (5.353) | co | abbott ireland (84) |
| 13 | 17 | 5.187 | abbott (1.880) |  | abbott diagnostic korea (1128) || abbott medical (806) || abbott vascular (666) |
| 14 | 2 | 4.966 | chỉ phẫu thuật cpt (3.300) |  | cpt (1666) |
| 15 | 2 | 4.541 | biosystems (4.540) |  | biosystems tây ban nha (1) |
| 16 | 6 | 4.353 | nam khoa (2.825) |  | dịch vụ và thương mại nam khoa biotek (619) || dịch vụ và thương mại nam khoa (587) || nam khoa biotek (168) |
| 17 | 9 | 4.227 | sysmex (2.076) |  | sysmex corporation ono factory (1048) || sysmex asia pacific pte (818) || sysmex corporation seishin factory ( |
| 18 | 4 | 3.958 | tosoh (2.938) |  | tosoh aia (505) || tosoh hi tec (472) || tosoh corporation janpan (43) |
| 19 | 5 | 3.807 | tanaphar (3.800) |  | tanaphar viêt nam (3) || cổ phẩn tanaphar (2) || số lưu hành 2100085 đklh byt tb ct hãng sản xuất công ty cổ p |
| 20 | 2 | 3.638 | instrumentation laboratory (3.634) |  | instrumentation (4) |
| 21 | 6 | 3.631 | medicon hellas (1.848) |  | medicon (1551) || medicon eg (224) || medicon việt nam (6) |
| 22 | 9 | 3.573 | nhà máy trang thiết bị y tế usm healthcare (3.290) | co | usm healthcare (128) || nhà máy ttbyt usm healthcare (53) || usm (47) |
| 23 | 7 | 3.345 | covidien (2.888) |  | covidien medtronic (347) || covidien thuộc tập đoàn medtronic (45) || covidien medtronic xomed (31) |
| 24 | 11 | 3.125 | merck (2.442) |  | sigma (311) || merck kgaa (252) || sigma aldrich (46) |
| 25 | 5 | 3.122 | đầu tư y tế an phú (1.879) |  | dược phẩm và thiết bị y tế an phú (510) || an phú (493) || dược phẩm và tbyt an phú (231) |
| 26 | 4 | 3.106 | fujirebio diagnostic (1.341) |  | fujirebio (1249) || fujirebio inc sagamihara facility (515) || fujirebio inc sagamihara facility nhật bản fuji |
| 27 | 3 | 3.080 | công nghệ lavitec (2.420) |  | lavitec (655) || công nghệ lavitec công ty cổ phần công nghệ lavitec (5) |
| 28 | 17 | 2.996 | ashitaka factory of terumo (1.625) | co | terumo việt nam (552) || terumo (239) || kofu factory of terumo (170) |
| 29 | 2 | 2.829 | orthon innovations (2.821) |  | orthon (8) |
| 30 | 4 | 2.819 | vật tư y tế hồng thiện mỹ (1.629) |  | hồng thiện mỹ (1011) || vtyt hồng thiện mỹ (175) || vật tư y tế hồng thiện mỹ việt nam (4) |
