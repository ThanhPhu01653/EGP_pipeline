# Quy tắc dữ liệu — Đã triển khai vs Dự định

## Độ phủ nhà đầu tư thiết bị/hợp đồng (2026-10-20) — phân tích đã xác minh

- `src/contracts_equipment_coverage.py`: mẫu số = `maCdt` chuỗi hợp lệ không rỗng distinct trong tất cả bản ghi Bronze thiết bị; hiện tại **1.890**, loại trừ một dòng không rõ danh tính người mua. Không dùng thư mục nhà đầu tư cho mẫu số này.
- Kiểm tra tồn tại chính dùng `maCdt == investorCode` cắt khoảng trắng, phân biệt chữ hoa/thường; **735 / 1.890 = 38,8889%** có ít nhất một hợp đồng trong dataset hiện tại. Kiểm tra chặt hơn cũng yêu cầu `maTbmt == notifyNo`; **345 / 1.890 = 18,2540%**. Khớp chặt chỉ chứng minh cùng nhà đầu tư/TBMT, **không** chứng minh liên kết hợp đồng duy nhất. Không vật thể hóa join many-to-many để tính các số này.
- Phân vùng raw-version và latest-per-contract báo riêng; giá trị tiêu đề giống nhau. Nhạy cảm chữ hoa/thường tách biệt, không phải biến đổi ID ngầm. Định danh rỗng/không phải chuỗi/null không bao giờ join, tiền tố/số 0 đầu được giữ.
- Khảo sát toàn schema thiết bị không thấy trường `contractCode`/`maHopDong` trực tiếp. Chỉ số mã hợp đồng trực tiếp là không có sẵn (`null`), **không phải 0%**; `maTbmt`/số quyết định **không được thay thế**. Phân tích chỉ đọc không thay đổi quy tắc Bronze/Silver. Phương pháp và xác thực: `reports/contracts_equipment_coverage/README.md`.

## Analytics khám phá hợp đồng (2026-10-20) — triển khai đã xác minh

- `src/contracts_progress.py` đọc Bronze không sửa đổi; không đưa ra Contracts Silver / mapping quy tắc nghiệp vụ. Chi tiết và bằng chứng: `reports/contracts_progress/README.md`, `validation.json`, `tests.log`.
- So sánh ngày ISO đã xác thực theo ngày lịch Việt Nam: actual trừ plan <0 sớm, =0 đúng hạn, >0 trễ. Ngày thiếu/không hợp lệ là unclassified. Anomaly ngày vẫn giữ trong tổng với cờ riêng.
- Xuất cả all-record và một bản ghi chọn trên contractCode (fallback idNo, id, vị trí nguồn). Chọn tối đa version số contractVersion, version số, updatedDate, publicDate, source_file, source_line. Đây là quy ước grain/chọn phân tích tường minh, **không phải quy tắc vòng đời hợp đồng EGP đã xác minh**. Nguồn hiện tại: 76.579 mã hợp đồng; 197 nhóm mã có nhiều idNo.
- Phần trăm tiến độ dùng cặp ngày hợp lệ riêng; all-record percentages/coverage có mẫu số tường minh riêng. Không có ngày hoàn thành sau ngày kế hoạch là cờ báo cáo thiếu, **không phải chứng minh** chậm vận hành hiện tại.
- Giữ nguyên mã raw contractStatus/contractQualityPer/contractEnd/contractViolate cho phân phối/cross-tab; không suy ra ý nghĩa chính thức. Chỉ số tài chính không có trường giá trị hợp đồng đã xác minh.

---

Mức bằng chứng: **[verified]** = quan sát trong repo code/config/báo cáo hoặc test độc lập phiên này;
**[reported]** = nêu trong bàn giao 19/10 (file `docs/handover_2026-10-19.md` không còn trong repo) hoặc bởi chủ dự án, chưa tự xác minh ở đây.

## Quy tắc đã triển khai trong code (có tham chiếu)

- `src/equipments_silver.py` `FIELD_MAP` — trường raw giữ nguyên; mảng lưu chuỗi JSON
  (`SCHEMA` metadata `raw_arrays: JSON strings; not flattened`). **[verified]**
- `clean_text()` (dòng 144): NFC + gộp khoảng trắng + chữ thường cho cột text chung. **[verified]**
- `clean_text_preserve()` (dòng 153) + nhánh `target == 'model'` trong `normalize_equipment_text()`
  (dòng 251): NFC + cắt khoảng trắng ngoài cùng; giữ chữ hoa/thường, dấu câu, số 0 đầu,
  khoảng trắng nội bộ; None/rỗng/chỉ khoảng trắng → None. Xác minh bằng test tổng hợp
  (`AB-CD-01`, `00123-A`, `ABC  DEF / GHI`, `MODELL/01.2`) và mẫu thực tế giới hạn
  (`reports/model_validation/`, 62 bản ghi Bronze; lưu ý: chunk đó không có giá trị `kyMaHieu` —
  hành vi model trên dữ liệu thực chỉ xác minh tổng hợp). **Quyết định 19/10 có duyệt chủ dự án;
  REQUIRED_TEXT không đổi.** **[verified]**
- `parse_decimal()` (dòng 153+): chỉ Decimal hữu hạn, precision 38 / scale 15, không làm tròn lặng lẽ —
  ném lỗi khi tràn precision. **[verified]**
- `parse_datetime()`: định dạng ISO, giá trị có offset chuyển về VN +07, lưu thời gian local naive;
  `published_date`/`decision_date` dạng date32. **[verified]**
- Xác thực checkpoint `load_entries()`: format khóa chunk, dòng không âm, khử trùng đường dẫn.
  **[verified]**. Đường dẫn Windows trong checkpoint được ánh xạ bởi `resolve_checkpoint_path()` (thêm 26/10; xem `docs/project_context.md`, mục Bronze).
- Schema ghi và đọc lại (`parquet.schema_arrow.equals(SCHEMA, check_metadata=False)`). **[verified]**

## Chuẩn hóa đơn vị đo lường — triển khai **[verified code + config + chạy toàn bộ 31/10]**

- `config/units_rules.json` (cập nhật 31/10): 26 alias, 45 accepted, 3 review (`chai/lọ`, `cái/bộ`, `hộp (bộ)`), `unit_typo_threshold = 0.85`, packaging `simple_packaging_v3` (+ `packaging_content_unit_map`).
- `units.py`: thứ tự ưu tiên missing → invalid → needs_review → alias (`mapped`) → accepted → typo auto-correct (`SequenceMatcher`, chỉ token đơn lẻ toàn chữ cái, không chọn khi hòa) → unmapped. Sau đó `parse_packaging()` áp `packaging_pattern` lên `unit_standard` (hoặc giá trị đơn vị gốc đã làm sạch nếu chưa có `unit_standard`); `not_parsed` gồm đơn vị đơn giản (không phải lỗi).
- **Quy cách trong `donViTinh` (đợt 31/10, U1–U2)**: khi packaging `parsed` → `unit_standard` = package (ví dụ "hộp"), `unit_status` = **`package_parsed`** (coi là đã chuẩn hóa), `unit_rule` = rule packaging, và cột Silver mới **`unit_compare`** = `<package> <amount> <content_unit chuẩn>` (ví dụ `hộp 100 test`, `chai 4 lít`). Không có quy cách: `unit_compare` = `unit_standard` (kể cả `mapped`, `auto_corrected`); chưa có `unit_standard` (unmapped, needs_review, missing, invalid): null. Chuẩn hóa content_unit theo `packaging_content_unit_map`: `tests`→`test`, `l`/`lit`→`lít`, `gam`→`g`, `chiếc`→`cái`. Mẫu `packaging_pattern` hỗ trợ cả dạng ngoặc `hộp (24 test)`; package: chai, lọ, can, hộp, túi, gói, bộ, bình, thùng; content: ml, lít, test(s), cái, đôi, g, l, viên, đĩa, gam, chiếc, kg, lọ, miếng (chỉ thêm loại >= 50 dòng ở khảo sát; không xử lý dạng nhiều số; `lit` có trong map nhưng chưa có trong mẫu). Hai alias `hộp/100 tests`, `hộp (100 test)` đã bỏ (giờ đi qua packaging).
- **Alias/accepted đợt 31/10 (U3–U6)**: `cai`→`cái`, `vĩ`→`vỉ` (gỡ khỏi review); `con`, `lá`, `hàm`, `răng` vào accepted (gỡ khỏi review); `chiếc`→`cái` (bỏ khỏi accepted); `cặp`→`đôi`, `xấp`→`tập`, `tệp`→`tập`, `tấm`→`tờ` (bỏ các giá trị nguồn khỏi accepted). **Không gộp**: cuộn/khoanh, bộ, cây, miếng, ống, chai, lọ, sợi, tép, tuýp, que, thanh, dây, băng, can, bình, máy, hệ thống. Giữ `liếp`. `chai/lọ`, `cái/bộ`, `hộp (bộ)` vẫn ở review.
- **Không quy đổi theo hệ số**: `ml` và `lít`, `g` và `kg` là đơn vị khác nhau, không gộp (mô phỏng cho tỷ lệ giá ≈ 1/1000 đúng quan hệ quy đổi nên đây là khác nghĩa theo hệ số, không phải đồng nghĩa). Hệ quả: cùng một sản phẩm ghi `ml` ở nơi này và `lít` ở nơi khác sẽ thành hai `comparison_key`. Quy đổi để sau **[proposed]**.
- Số liệu (run `20261031_112520_812384`, 1.001.706 dòng): accepted 951.852; mapped 27.286; package_parsed 3.641; auto_corrected 53; unmapped 17.551; needs_review 751; missing 453; invalid 119 → chuẩn hóa (accepted + mapped + package_parsed + auto_corrected) 982.832/1.001.706 = **98,1158%**. Run 26/10 là 97,6784% (978.450 dòng; các tài liệu cũ ghi 97,67% là làm tròn xuống). Khớp mô phỏng: U1+U2 đổi 3.641 dòng, U3 264, U4 626, `accepted → mapped` 18.113 (chiếc 13.964 + cặp, xấp, tệp, tấm); 1 dòng `Tiệp` từ auto_corrected → unmapped vì `tệp` không còn trong accepted. Chi tiết `reports/silver_rules_tuning_v2/reconcile.json`, mô phỏng `reports/rules_tuning_v1/sim/REPORT_AB.md`.

## Chuẩn hóa xuất xứ — triển khai, mở rộng đã xác minh **[verified code + chạy toàn bộ 31/10]**

- `config/origin_rules.json` (cập nhật 31/10): 77 tên chuẩn, 75 alias (có `tq → trung quốc`, `korea → hàn quốc`, `ch sec → séc`, `greece → hy lạp`); `tq` nằm trong `restricted_names` và `short_code_names` (chặn khớp trong mã như `tq123`); `organization_markers` (công ty, co., ltd., gmbh, ...); `review_terms_exempt_in_organization` và `territory_rules` (mới); decision rule ids gồm `country_first`, `manufacturer_country_suffix` (v2), `organization_country_tail`, `origin_labeled`, `origin_territory_paren`. Typo: ngưỡng 0.85, min_margin 0.10, ≥6 chữ cái, ≤4 từ.
- `origins.py`: chuẩn hóa NFC/chữ thường giữ offset, chọn ứng viên cụm dài nhất, kiểm tra cách ly tên giới hạn/nhãn, xếp hạng typo theo quốc gia có margin, quy tắc cấu trúc (`extracted_single`, `country_first`, `manufacturer_country_suffix`, `organization_country_tail`), và trạng thái (scoped_origin, multiple_candidates, needs_review, unmapped, invalid_type, missing).
- **Thứ tự quyết định** (sau exact/alias): review_values → không ứng viên (unmapped) → conditional_terms (needs_review) → scope_terms (scoped_origin) → **nhiều ứng viên: nhãn xuất xứ (O1b) → lãnh thổ (O3) → multiple_candidates** → **một ứng viên: có review_terms thì thử nhãn (O1) rồi mới needs_review; không có review_terms thì cấu trúc đơn giản, nếu không đủ thì thử nhãn (O1) rồi needs_review**. Dòng đã được cấu trúc cũ gán thì giữ nguyên rule cũ (O1 chỉ đổi các dòng sẽ là needs_review, và O1b đổi multiple_candidates).
- **O1/O1b — quy tắc nhãn `origin_labeled_v1`** (đã dùng `origins._segment_spans`, cùng cơ chế `_separators`): tách chuỗi thành đoạn; nếu một đoạn bắt đầu (bỏ ký tự đầu không phải chữ/số như `+`, `-`) bằng nhãn trong `origin_labels` (xuất xứ, nước sản xuất, country of origin, origin), phần sau nhãn trong đoạn đó có đúng một nước và không chứa `conditional_terms` hay `context_prefixes` thì gán nước đó, bỏ qua `review_terms` hoặc nước khác ở đoạn khác. Hai đoạn nhãn cho hai nước khác nhau → không gán. Nhãn "chủ sở hữu" không thuộc `origin_labels`. Ví dụ thật: `Xuất xứ: Ấn Độ, Ký mã hiệu: SPL2347, Hãng sản xuất: Peters Surgical India` → ấn độ; `...Hãng sản xuất: MTI Diagnostics GmbH/ Đức\r\nXuất xứ: Trung Quốc` (hai ứng viên đức, trung quốc) → trung quốc.
- **O2** — `review_terms` "thiết bị", "vật tư", "công nghệ", "sản phẩm" không gây review khi nằm trong đoạn có `organization_markers` (danh sách `review_terms_exempt_in_organization`); đoạn theo `_separators`. Ví dụ thật: `Công ty cổ phần công nghệ Lavitec/Việt Nam` → việt nam (51 dòng); `công nghệ germany` vẫn needs_review.
- **O3** — `origin_territory_paren_v1`: ứng viên đúng {đài loan, trung quốc} (hoặc {hồng kông, trung quốc}) và "trung quốc" nằm trong ngoặc hoặc sau dấu phân cách ngay sau tên lãnh thổ → lãnh thổ. Thứ tự đảo (`Trung Quốc (Đài Loan)`) hoặc có thêm nước khác → vẫn multiple_candidates.
- **O4** — alias `ch sec`→`séc`, `greece`→`hy lạp`. **Không** thêm `monaco`: 83 dòng ở khảo sát gồm cả "Monaco" nằm trong tên công ty; chỉ ~9 dòng là tên nước đứng riêng. Lưu ý: `identity.py` dùng lại từ điển quốc gia của `origins.py`, nên hai alias này cũng ảnh hưởng key hãng (9 dòng "…CH Sec" nay được cắt hậu tố nước; 1 dòng hãng "Greece" thành `country_only`).
- Kiểm tra hành vi đơn lập (tests/test_origin_rules.py, tests/test_rules_tuning_v2.py): `tq123` → unmapped; `acon biotech (hangzhou) co., ltd. trung quốc` → extracted_single / organization_tail_v1; `germany, roche diagnostics gmbh` → country_first_v1; `đức hoặc trung quốc` → needs_review; `máy chính: nhật bản / phụ kiện: trung quốc` → scoped_origin; `TaiDoc Technology Corporation;Đài Loan (Trung Quốc)` → đài loan / origin_territory_paren_v1.
- Số liệu (run `20261031_112520_812384`): accepted 588.571; mapped 73.759; auto_corrected 1.062; extracted_single 151.440; multiple_candidates 13.650; scoped_origin 5.365; needs_review 150.877; unmapped 16.641; missing 341 → chuẩn hóa 814.832/1.001.706 = **81,3444%** (run 26/10: 77,3604%; +39.908 dòng đổi trạng thái, không dòng nào đổi nước khi trước đó đã chuẩn hóa). Đối chiếu mô phỏng: O1 31.686 (khớp), O1b 5.853 (khớp), O3 465 (mô phỏng 475, thiếu 10 vì O1b lấy trước), O2 1.858 (mô phỏng 1.874; chênh 16 vì mô phỏng xấp xỉ đoạn bằng ký tự phân cách, bản thật dùng `_separators`), O4 46 (khớp). `reports/silver_rules_tuning_v2/reconcile.json`.
- `extracted_single` là suy ra cấu trúc từ `xuatXu` — **chưa xác minh nguồn gốc**; O1/O3 mới có mẫu xem bằng mắt (20 dòng), chưa đo độ chính xác. Coverage ≠ accuracy. **[reported]**
- **Giới hạn đã biết**: còn **100.144** dòng `needs_review` với lý do "có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán" (khảo sát sau mô phỏng: 86% có mã sản phẩm/model kèm theo, ~29.000 dạng cấu trúc khác nhau, top 10 dạng chỉ gộp 4,4%). Cần quy tắc theo cấu trúc, mỗi mẫu cần soát độ chính xác; **không xử lý trong đợt này** (hướng phát triển). Còn khoảng 50.700 dòng needs_review khác (review_terms còn lại, conditional, review_values).

## Ràng buộc dự định từ chủ dự án (không tất cả xác minh được trong code) **[reported]**

- Giữ truy xuất ngược giá trị gốc — triển khai (cột raw + source_file/line/chunk).
- Không chuẩn hóa tráng model identifier — giải quyết 19/10 và **đã vào Silver** (run 26/10): `model` giữ chữ hoa/thường/dấu câu/số 0/khoảng trắng nội bộ (473.884 dòng có `model` ≠ `lower(model)`); `model_raw` không đổi. **[verified]**
- Không suy ra hệ số chuyển quy cách không có bằng chứng — hành vi parse-only xác nhận;
  không có chia giá/số lượng tự động đâu trong code đã đọc. **[verified]**
- Không auto-correct giá chỉ vì lớn — logic như vậy không tồn tại. **[verified]**
- Kiểm tra cardinality join trước tổng hợp — chưa có code join/aggregation (Gold vắng). **[open]**

## Alias korea -> hàn quốc (2026-10-23) **[verified]**

- Nội dung: thêm alias `korea` -> `hàn quốc` vào `config/origin_rules.json`.
- Lý do: tên nước tiếng Anh đơn lẻ ("korea") trước đây không ánh xạ được — chỉ cụm đầy
  đủ "korea, republic of" mới khớp; giá trị "korea" rơi vào needs_review, không có ứng viên.
- Hành vi mới: "korea" -> mapped/hàn quốc (origin_exact_v2); tổ hợp "korea, germany" -> multiple_candidates;
  "abc - korea" -> extracted_single (origin_manufacturer_suffix_v2).
- Tác động Silver (đo chỉ đọc 23/10 trên 1.001.706 dòng, 183 file): **461 dòng** có kết quả
  xuất xứ sẽ thay đổi khi rerun Silver — từ needs_review sang: extracted_single 212,
  mapped 192, multiple_candidates 36, scoped_origin 20, accepted 1.
- Tests: `tests/test_origin_rules.py` đã cập nhật 4 kỳ vọng (korea; korea, germany; abc - korea;
  weighted report) — 20 test OK.

## Gộp hãng bằng alias duyệt + Union-Find (v1.5, 2026-10-25) **[verified code + output chạy]**

Quy tắc gộp hãng (nguyên văn, chủ dự án chốt): "Gộp khi hai tên chỉ khác ở chính tả, dấu, khoảng trắng, hình thức pháp nhân, viết tắt, số ít/số nhiều của từ chung, hoặc tên địa điểm nhà máy trong cùng một nước. Không gộp khi phần tên riêng khác nhau hoặc tên chỉ ra nhà máy ở nước khác. Chưa chắc thì không gộp."

**[Cập nhật 15/11: đã áp — run `20261115_184419_043679`]** Quy tắc gộp hãng ở trên (đặc biệt "không gộp nhà máy ở nước khác") đã được thay cho mục đích so giá bởi: gộp theo chủ sở hữu thương hiệu khi tên chứa nhau và có model chung thật, có soát tay (`reports/identity_fix_sim/v3/merge_review_v3.csv`), kèm luật chung và luật gia công ở mục "Sửa định danh 12–15/11" bên dưới (mục `Gộp hãng` này vẫn mô tả 143 alias tay/Union-Find ban đầu; config hiện có 1.819 alias). Lý do và quyết định: `docs/project_context.md` (bảng Quyết định đã chốt, 12/11 và 15/11).

Quy tắc kỹ thuật ĐÃ áp (theo `reports/identity_profile/union_find_aliases.py`):

- Input `alias_candidates_reviewed_v1.csv` (228 cặp). Cạnh = nhãn bắt đầu bằng "t" hoặc "check". **Từ 24/11 mọi ghi đè không còn khóa theo rank mà là dòng của `config/review_decisions.csv` khóa theo NỘI DUNG (key hãng cuối)**: 5 cặp không gộp (`alias_cap`, `khong_gop`), cầu nối vào cụm của cặp 106 và vào `roche diagnostic` (`alias_cau_noi`); ghi đè gộp rank 79 đã chết (0 dòng đổi) nên chỉ còn một dòng `da_xoa` có lý do. `union_find_aliases.py` đọc bảng, không còn hằng số NO_MERGE/FORCE_MERGE/BRIDGE_106/BRIDGE_ROCHE.
- Key hai phía lấy SAU quy tắc Phần 1; cặp đã trùng key → "đã gộp bởi quy tắc" (46 cặp, sau sửa lỗi join-strip).
- Cụm = thành phần liên thông (Union-Find). Đích = key nhiều dòng nhất; mọi key khác trỏ thẳng về đích (alias áp một lần, không dây chuyền); giữ 2 alias cũ về "nhựa y tế việt nam". Cụm >5 member hoặc có member khác từ đầu so với đích được gắn cờ (không loại).
- Kết quả duyệt 228 cặp: 161 cạnh, 46 đã gộp bởi quy tắc, 21 không gộp, 0 thiếu key → 115 cụm, 136 alias cụm + 5 alias tay (biến thể chính tả Nhựa y tế Việt Nam) + 2 alias cũ = 143 (`alias_clusters.csv`). **Từ 24/11**: 136 alias cụm (`alias_cum`) và 8 alias tay (`alias_don`: 5 biến thể Nhựa y tế Việt Nam, `mpv`, `nhựa y tế việt nam mpv`, `poly medicure limidted`) nằm trong `config/review_decisions.csv` (cột lý do, người duyệt, ngày); `manufacturer_aliases.json` giữ 1.674 alias từ điển. `identity.load_rules()` gộp hai nguồn, dừng nếu nguồn trùng khác đích hoặc có dây chuyền. Dựng lại cụm chỉ từ bảng trùng 115/115 cụm và 1.818/1.818 alias (`reports/rules_phase2/recreate_check.json`).
- Gợi ý fuzzy SAI (giữ không gộp): rank 73 'vital healthcare sdn bhd' vs 'ideal healthcare sdn bhd' (91,67%), rank 78 'asanus medizintechnik' vs 'signus medizintechnik' (90,48%), rank 128 'venusa de mexico…' vs 'npa de mexico…' (91,8%) — giống nhau về hậu tố/chuỗi chung nhưng là công ty khác. Rank 211 'biolabo' vs 'biolab' và 89 'af medical' vs 'rf medical' cũng không gộp.
- Hạn chế: alias chỉ đúng khi key cuối trùng key lúc duyệt; 45/115 cụm gắn cờ đã được chủ dự án soát lại (25/10) và xác nhận đúng; cặp canterbury "niu di lân" nay trùng key nhờ alias xuất xứ.

## Định danh sản phẩm (hãng, model, identity_tier, comparison_key) — NGUỒN CHUẨN **[verified code + chạy toàn bộ 31/10]**

Nguồn chuẩn cho quy tắc; `docs/learning.md` chỉ giải thích và liên kết về đây. Code: `src/equipment_normalization/identity.py`, cấu hình `config/identity_rules.json` (gồm `reference_phrases`), `config/manufacturer_aliases.json` (143 alias); tích hợp Silver: `src/equipments_silver.py` (`cached_identity_fields`, `derive_identity_tier`). Đầu vào là cột `manufacturer` và `model` đã làm sạch; giá trị gốc (`manufacturer_raw`, `model_raw`, `model`) không bị sửa. Số liệu: run `20261031_112520_812384` (1.001.706 dòng; `reports/silver_rules_tuning_v2/reconcile.json`); các số v1.5 (giá trị hãng thô, key trước/sau cắt, độ phủ top key, model quá chung) đo ở `reports/identity_profile/summary.json` trên run 26/10.

### Luồng `manufacturer_key` (theo code hiện tại, thứ tự thực thi)

1. Giá trị thiếu/rỗng → status `empty`, key null.
1b. **Câu tham chiếu hồ sơ (mới 31/10)**: nếu giá trị (đã chuẩn hóa chữ/số) chứa một cụm trong `reference_phrases` → status `needs_review`, rule `manufacturer_reference_v1`, key null (xem mục "Cụm tham chiếu" dưới). Cụm có cờ riêng (`reference_phrase_options`, từ 24/11 chỉ `mua tại` có `chi_khi_chiem_phan_chinh`) chỉ bị bắt khi giá trị không còn token riêng nào ngoài cụm tham chiếu, từ nối, tên nước và số.
2. NFC + casefold + gộp khoảng trắng. Ghi nhận nếu chứa marker OEM (`sản xuất cho`, `manufactured for`, `made for`).
3. Cụm có dấu câu riêng (`s.a.`) được thay bằng khoảng trắng cùng độ dài (giữ ánh xạ vị trí về chuỗi gốc); mọi ký tự không phải chữ/số thành khoảng trắng (giữ dấu tiếng Việt); tách token.
4. Bỏ chuỗi token của marker OEM khỏi key (giá trị gốc không đụng).
5. Gom token Latin viết rời ở **cuối** chuỗi thành dạng liền (danh sách đã biết: `s a`→`sa`, `s r l`→`srl`, `s r o`→`sro`, `b v`→`bv`...).
6. Cắt token pháp nhân: Latin (27 token: inc, ltd, llc, gmbh, ag, co, corp, corporation, company, limited, jsc, pvt, private, sas, sa, srl, spa, bv, nv, sl, sro, sau, sarl, spzoo, kft, oy, sdn bhd) chỉ ở **cuối**, lặp được; Việt (9 cụm: tnhh, công ty, cổ phần, cp, ctcp, cty, mtv, một thành viên, tổng công ty) ở **đầu hoặc cuối**.
7. Cắt tên quốc gia ở cuối (từ điển quốc gia dùng lại từ `origins.py`, không có danh sách riêng) **chỉ khi** chuỗi gốc có dấu phân cách (ký tự không phải chữ/số, bỏ qua khoảng trắng) ngay trước tên nước, phần còn lại >= 2 ký tự, và key chưa phải nguyên là tên nước. Dấu gạch bên trong tên nước (`ai-len`) không phải dấu phân cách. Sau khi cắt: cắt pháp nhân → gom token rời → cắt pháp nhân lần nữa.
8. Đưa về số ít cho 11 từ chung trong config (instruments, diagnostics, systems, devices...).
9. Phân loại (mục dưới). Alias duyệt sẵn áp **cuối cùng** cho key accepted; đích alias không bị chuẩn hóa/cắt tiếp.

### Trạng thái hãng (`manufacturer_status`, `manufacturer_rule`) — 1.001.706 dòng

| Status | Điều kiện | Rule id | Dòng |
|---|---|---|---|
| accepted | key đạt, >= 2 ký tự, không phải tên nước/OEM/câu tham chiếu | `manufacturer_key_v1` (541.397); `manufacturer_country_strip_v1` khi đã cắt quốc gia (104.738); `manufacturer_alias_v1` khi áp alias (19.463) | 665.598 |
| empty | thiếu/rỗng | `manufacturer_empty_v1` | 301.542 |
| needs_review | (a) chứa marker OEM — rule `oem_relationship_v1` (key vẫn tính để thống kê nhưng **không dùng so sánh**); (b) chỉ còn hậu tố pháp nhân hoặc key < 2 ký tự — `manufacturer_needs_review_v1`; (c) câu tham chiếu hồ sơ — `manufacturer_reference_v1` (key null) | 3 rule | 24.475 (OEM 23.355 + khác 421 + tham chiếu 699) |
| country_only | toàn bộ giá trị hãng là tên một quốc gia; key = null | `manufacturer_country_only_v1` | 10.091 |

`oem_relationship` là rule id của nhánh needs_review, không phải status riêng. Truy vết: `manufacturer_key_pre_country`, `manufacturer_country_cut` có trong module (không lưu ở Silver; chỉ có `manufacturer_key`, `manufacturer_status`, `manufacturer_rule`).

### Model (`model_status`, `model_match_key`)

- `empty`: thiếu hoặc rỗng/chỉ khoảng trắng (303.312). `placeholder`: `model_match_key` thuộc đúng 5 giá trị trong config — `-`, `.`, `0`, `không có`, `không áp dụng` (10.146) **hoặc chứa một cụm trong `reference_phrases`** (câu tham chiếu hồ sơ, rule `model_reference_v1`, 724 dòng) → 10.870. `present`: còn lại (687.524; 172.846 `model_match_key` khác nhau). Rule id `model_empty_v1` / `model_placeholder_v1` / `model_reference_v1` / `model_present_v1`.
- `model_match_key` = casefold + gộp khoảng trắng, **giữ dấu câu** (`an.nguyen` ≠ `an-nguyen`); null khi empty. Không bao giờ sửa model gốc.
- Không thêm placeholder model nào ngoài 5 giá trị trên và các câu tham chiếu (KR/TNT/66300 là model thật, xem `docs/project_context.md`).

### identity_tier và comparison_key (Silver)

- `identified`: `manufacturer_status = accepted` + `model_status = present` + `unit_status` ∈ {accepted, mapped, **package_parsed**} (có `unit_compare`). `pending`: `manufacturer_status` ∈ {needs_review, country_only} + model present (gồm cả hãng là câu tham chiếu hồ sơ nhưng model thật). `unidentified`: còn lại, gồm cả hãng accepted + model present nhưng đơn vị chưa chuẩn hóa.
- Đơn vị "đã chuẩn hóa" loại `auto_corrected` (sửa lỗi gõ bằng SequenceMatcher, chưa rà mẫu) — **[chủ dự án đã xác nhận]**; thêm `package_parsed` từ 31/10.
- `comparison_key` = `manufacturer_key|model_match_key|unit_compare`, chỉ khi `identified`, còn lại null. `unit_compare` là `unit_standard` khi không có quy cách, và `<package> <amount> <content_unit>` khi có (ví dụ `hộp 100 test`), nên **các quy cách khác nhau không bị gộp** (v1 trước 31/10 chỉ dùng `unit_standard`; quy cách trong `cauHinh`/`brand` vẫn chưa xét). Không gồm xuất xứ. Hạn chế: model chứa `|` (16 dòng identified) có thể gây mơ hồ.
- Kết quả **run cuối `20261115_184419_043679`** (15/11, sau sửa định danh): identified **642.858 (64,18%)** (không đổi), **206.205** `comparison_key` khác nhau (73.797 key có >= 2 dòng). **Run `20261031_222552_210629`** (31/10) trước sửa định danh: identified 642.858, **222.665** key (77.988 key >= 2 dòng; `reports/key_fragmentation/REPORT.md`). Bên dưới là số của **run `20261031_112520_812384`** (31/10 sáng), giữ làm lịch sử: identified **643.152 (64,2057%)**, pending **32.338 (3,2283%)** (needs_review 23.605 + country_only 8.733), unidentified **326.216 (32,5660%)**. accepted×present là 655.141; thấp hơn identified 11.989 dòng vì đơn vị (unmapped 11.135, missing 409, needs_review 364, invalid 52, auto_corrected 29). 238.761 `comparison_key` khác nhau (78.098 key có >= 2 dòng) — các số này thuộc run `20261031_112520_812384`, không còn đúng với Silver hiện tại. Run 26/10: identified 641.278, 239.418 key.
- **Đối chiếu với mô phỏng**: mô phỏng U1+U2+U3+U5 643.539, cộng U4 +372 = 643.911; trừ 759 dòng đã bị gắn cờ tham chiếu (719 identified → unidentified, 40 → pending) = **643.152 — khớp đúng**. 2.633 dòng lên identified (package_parsed 2.045, U4 372, U3 216).
- Ví dụ thật: model `KR` của Nhựa y tế Việt Nam → 5 `comparison_key` (3 key hãng × đơn vị): `nhựa y tế việt nam|kr|cái` 350, `nhựa y tế sài gòn|kr|cái` 27, `tanaphar|kr|cái` 2, `nhựa y tế việt nam|kr|bộ` 2, `nhựa y tế việt nam|kr|cây` 1 (trước 31/10: 7 key vì `chiếc` ≠ `cái`).

### Sửa định danh 12–15/11 (A, B, C, luật gia công) — Silver run `20261115_184419_043679` **[verified code + chạy toàn bộ Silver + `gold_load.py --sample 24` 18/18 + 237 test OK; sửa lỗi `base_unit` sau bước A ngày 15/11, chạy lại Silver]**

Quyết định và lý do: `docs/project_context.md` (12/11, 15/11). Code: `src/equipment_normalization/identity_fixes.py` (hàm thuần) + `src/equipments_silver.py` (cột `model_mo_ta`, bước hậu xử lý `apply_unit_equivalence`); config: `config/manufacturer_aliases.json` (1.819 alias), `config/unit_equivalence_rules.json` và `config/alias_representative_rules.json` (từ chỉ địa điểm sản xuất để chọn tên đại diện). Mô phỏng và báo cáo: `reports/identity_fix_sim/` (v2, v3, v4, v4b). Test: `tests/test_identity_fixes.py` (40 test).

- **`comparison_key` giữ cấu trúc** `manufacturer_key|model_loose|unit_compare`.
- **A — đơn vị đếm tương đương theo giá** (bước hậu xử lý sau khi ghi mọi chunk, trước `apply_key_majority`): trong cùng (`manufacturer_key`, `model_loose`) của dòng identified, các `unit_compare` thuộc {cái, chiếc, cây, sợi, bộ, ống} coi là một khi mỗi bên có >= 2 dòng `unit_price` > 0 và tỷ lệ giá trung vị (đơn vị ít dòng / đơn vị nhiều dòng) trong [0,77; 1,3]; gộp bắc cầu, đại diện = đơn vị nhiều dòng nhất. Đổi `unit_compare`, `comparison_key` và **`base_unit`** (= `unit_compare` mới; chốt 15/11, phương án 1 trong `reports/gold_key_uniqueness/REPORT.md`); không đổi `unit_standard` (vẫn là đơn vị chuẩn hóa từ nguồn nên có thể khác `unit_compare` ở 10.500 dòng), `base_factor`, `price_per_base_unit`. `base_unit` do `transform_equipment` tính TRƯỚC bước A, nên trước khi sửa 10.500 dòng bị A đổi vẫn mang `base_unit` cũ và 1.754 `comparison_key` (51.427 dòng) có hơn một `base_unit`: `gold_load.py` đầy đủ trên Windows dừng (`reports/gold_load/reconcile_20261115_181209.json`). Sau sửa: A chỉ đổi dòng có `base_factor` = 1 và `base_unit` = `unit_compare` cũ (`identity_fixes.rebase_unit_after_equivalence`, dừng bằng ValueError nếu khác), 0 key vi phạm, `base_key` phân biệt 206.149 → 204.284. D7 không đổi (`lít` → `ml`, `kg` → `g` nhân 1000, hộp → đơn vị chứa). A tính trên `manufacturer_key` SAU gộp hãng (B), nên số khác mô phỏng (tính trước B) một chút.
- **B — gộp hãng theo chủ sở hữu thương hiệu**: bí danh ghi trong `config/manufacturer_aliases.json` (áp cuối cùng, một lần tra cứu, không dây chuyền; 144 alias cũ giữ nguyên khóa nguồn, 23 đích cũ viết lại sang đại diện mới: `reports/identity_fix_sim/v4b/config_alias_rewritten_old_targets.csv`). Cụm lấy từ cạnh "hai key chứa nhau trực tiếp (sau chuẩn hóa thử) và có model chung hợp lệ" (model có chữ số, >= 5 ký tự, không is_generic, không dạng mô tả). **Tên đại diện của cụm (chốt 15/11, Phú Thanh)** = key có nhiều dòng identified nhất, BỎ QUA tên chứa từ chỉ địa điểm sản xuất (`factory`, `plant`, `office`, `facility`, `division`, `operations`, `manufacturing`, `nhà máy`, `chi nhánh`; danh sách ở `config/alias_representative_rules.json`, khớp nguyên token); mọi tên trong cụm đều chứa các từ này thì giữ luật cũ (nhiều dòng nhất); hòa: theo thứ tự chữ. Đã áp: 27/1.079 cụm đổi đại diện, chỉ đổi nhãn (số key, % dòng ở key >= 10, số key >= 100 không đổi); Silver run `20261115_184419_043679` (`reports/identity_fix_sim/v5_rep/REPORT.md`). Run `20261115_142158_233364` (cùng ngày, đại diện theo luật cũ) là run trung gian đã bị thay.
  - **Verdict tay** (`reports/identity_fix_sim/v3/merge_review_v3.csv`, 363 cụm: 326 `dong_y`, 27 `loai_ten`, 10 `tach`) là quyết định cuối và **ưu tiên hơn luật a, b**. `tach` và `loai_ten` xử lý giống nhau: tên được ghi rời cụm, đứng riêng, không làm bí danh, không làm cầu nối. Quy ước: "verdict: Phú Thanh duyệt; 325 cụm dong_y duyệt theo nhóm dựa trên gợi ý".
  - **Luật a (chặn tên trần)** cho cụm chưa soát tay: chỉ chặn key là đúng một địa danh (tỉnh/thành Trung Quốc, Việt Nam, ví dụ `tianjin`, `shenzhen`, `jiangsu`, `bình phước`) hoặc là một từ chung cố định. **Từ 24/11 các từ chung cố định (`prime`, `biotech`, `demo`, `suture`, `sản xuất thương mại`) là 5 dòng `ten_tran` của `config/review_decisions.csv`** (`identity_fixes.FIXED_GENERIC_NAMES` đọc từ bảng, không còn viết cứng). **Không chặn** dạng ngành + địa danh (`dược vật tư y tế hải dương`, `dược phẩm vĩnh phúc`, `thiết bị y tế sài gòn`): đó là tên công ty thật.
  - **Luật b (dấu hiệu tên ghép)**: key có token `csh`, `nsx`, `oem`, `cho`, `hoặc` hoặc cụm `hãng sản xuất`, `chủ sở hữu`. Đã bỏ tiêu chí "chứa tên hai cụm".
  - **Luật gia công (chốt 15/11)**: công ty con cùng chủ sở hữu thì gộp (B. Braun–Aesculap, Abbott–St. Jude); tên ghép gia công "A sản xuất cho B" đứng riêng, không gộp vào A cũng không gộp vào B (cũng không nối A với B); tên trần của mỗi hãng vẫn ở cụm của hãng đó. Cài đặt: `identity_fixes.build_alias_clusters`.
- **C — cờ `model_mo_ta`** (cột bool mới trong Silver): `model_raw` có >= 3 từ tiếng Việt có dấu, hoặc >= 2 token và >= 60% token trùng `equipment_name`, hoặc chứa `không có` / từ `theo` / `các cỡ`. **Chỉ gắn cờ, không loại khỏi identified** (36.850 dòng có cờ, trong đó 30.624 dòng identified; `identity_tier` không đổi).
- **Kết quả đo** (run `20261115_184419_043679` so với `20261031_222552_210629`): `comparison_key` 222.665 → 206.205; % dòng identified nằm trong key >= 10 dòng 42,07% → 46,08%; số key >= 100 dòng 216 → 289; key chỉ 1 dòng 64,98% → 64,21%; `manufacturer_key` accepted 21.431 → 19.756; A: 1.754 nhóm (hãng, model) gộp, 10.500 dòng đổi `unit_compare`; 90.167 dòng đổi `manufacturer_key` (mọi tier). Mô phỏng v4b dự đoán 206.542 key / 45,98% / 288: lệch nhỏ do A tính sau B.
- **Hạn chế đã biết**: (1) bằng chứng gộp là gợi ý, cụm `dong_y` duyệt theo nhóm chưa soát từng cụm; (2) luật chọn tên đại diện chỉ loại tên chứa từ trong danh sách: 79/106 cụm ở `reports/identity_fix_sim/v4b/rep_names_suspect.csv` vẫn giữ đại diện dài (không chứa từ đó, hoặc mọi tên đều chứa); một số đại diện mới là tên nhà máy không có từ khóa (vd `medtronic sofamor danek deggendorf`), xem `reports/identity_fix_sim/v5_rep/REPORT.md`; (3) 35 key tên trần/tên ghép nằm trong cụm đã soát `dong_y` vẫn gộp (verdict tay ưu tiên; `info_dong_y_clusters_with_blocked_or_compound.csv`); (4) A chỉ có 2 dòng giá mỗi bên là bằng chứng mỏng; (5) `gold_load.py` (đã sửa 15/11): không truyền `--silver-run` thì tự lấy run duy nhất trong Silver, có nhiều hơn một run thì dừng; truyền thì Silver phải chỉ có đúng run đó.

### Cụm tham chiếu hồ sơ (hãng và model) — mới 31/10 **[verified]**

- Vấn đề: một số dòng ghi câu tham chiếu thay cho tên hãng/model (`Tham chiếu bảng chào giá`, `Chi tiết tại bảng phạm vi cung cấp`); trước đây chúng thành `manufacturer_key` giả và được tính là `identified`.
- Quy tắc: `config/identity_rules.json` → `reference_phrases` (dạng chữ/số cách nhau một khoảng trắng, khớp nguyên từ, không phân biệt hoa/thường/dấu câu): `tham chiếu`, `bảng chào giá`, `hàng thông dụng`, `theo e hsdt`, `theo hsdt`, `theo hồ sơ`, `chi tiết tại`, `phạm vi cung cấp` và từ 24/11 `mua tại` (có cờ), `chi tiết theo`, `theo biểu`. Hãng chứa cụm → `needs_review`, `manufacturer_reference_v1`, key null. Model chứa cụm → `placeholder`, `model_reference_v1`. Chỉ dùng cụm trong danh sách, không suy rộng.
- **`mua tại` (bỏ 31/10, đưa lại 24/11 có cờ)**: trước đây bắt nhầm tên hãng thật (`Hilbro-Pakistan / Mua tại Việt Nam`, `Harris/ Mua tại Việt Nam`, `Micare (Mua tại Việt Nam)`, `Hãng sản xuất: Omron Xuất xứ: Việt Nam Mua tại Việt Nam`, `Advantech/Teltonika/...`). Từ 24/11 cờ `chi_khi_chiem_phan_chinh` (chỉ cho `mua tại`; 8 cụm cũ giữ hành vi cũ vì áp cờ cho chúng sẽ bỏ gắn câu tham chiếu thật, M6): `Mua tại Việt Nam` đứng riêng là câu tham chiếu (hãng 28 dòng, model 21 dòng), còn tên hãng kèm ghi chú vẫn là tên hãng. `chi tiết theo` và `theo biểu` bắt thêm 20 giá trị hãng (147 dòng) và 85 giá trị model (306 dòng), danh sách đủ ở `reports/rules_phase2/reference_new_values.csv` (có vài khả năng bắt nhầm cần chủ dự án soát).
- Kết quả (`reports/identity_reference_phrases/`): hãng **699 dòng** (22 giá trị; 694 dòng trước đó là identified; sau đó 39 pending, 660 unidentified); model **724 dòng** (64 giá trị; 719 dòng trước đó là identified). Cụm lớn nhất: `Chi tiết tại bảng phạm vi cung cấp` 343, `Tham chiếu bảng chào giá` 83, `Hàng thông dụng mua tại Việt Nam` 82, `Đính kèm files theo HSDT` 71.
- Bắt nhầm đã biết ở phía **model** (giữ cụm vì hướng bảo thủ chỉ làm mất dòng khỏi identified, không gộp nhầm): 29/724 dòng chứa mã hoặc tên (ví dụ `M001465xxx; Ký mã hiệu chi tiết tại file đính kèm`, `Prime Reference Cartridge (Điện cực tham chiếu ...)`, `Ranger™ ... H74939219400380`), trong đó khoảng 14 dòng có tên/mã sản phẩm thật. Danh sách đầy đủ ở `after_model_reference_values.csv`.

### Model quá chung

- Tiêu chí: cùng một `model_match_key` xuất hiện với **>= 3 `manufacturer_key` khác nhau** (đếm theo số key phân biệt, `match_mfr_keys` trong `run_identity_profile.py`). Số theo >= 5 tên thiết bị chỉ là số tham khảo.
- **Không tính trong Silver**; sẽ tính ở Gold bằng SQL **[proposed]**. Đo chỉ đọc (v1.5, `summary.json`): 5.898 model_match_key thỏa tiêu chí (top 100 ở `reports/identity_profile/generic_models.csv`). Ví dụ: `gpt` (10 key hãng), `bt.vkc.01` (10). Model `kr` có 3 key hãng (`nhựa y tế việt nam` 354, `nhựa y tế sài gòn` 27, `tanaphar` 2 — đo v1.5 trên `manufacturer_key`) — đúng bằng ngưỡng 3 (chưa kiểm tra `kr` có nằm trong tập 5.898 hay không). Cờ chỉ báo "cần xem", không chứng minh khác sản phẩm.

### Lần chạy Silver cuối (31/10, run `20261031_222552_210629`) — quy tắc mới **[verified code + chạy toàn bộ + 148 test]**

Số liệu chuẩn: `docs/report_facts.md` (tự sinh). Silver đóng sau lần chạy này.

- **Làm sạch chung**: bỏ BOM U+FEFF và U+200B/C/D trong `clean_text`, `clean_text_preserve`, `identity._clean_text` (ví dụ model `gptgloves` của hãng công nghệ y tế i med).
- **Chữ İ**: thay `İ`→`I` trước casefold, bỏ `i`+U+0307. Dòng #130 "IVF PRIME SAĞLIK ÜRÜNLERİ SANAYİ VE TİCARET ANONİM ŞİRKETİ" **không** ra cùng key với "IVF Prime Sağlık Ürünleri San ve Tic AŞ" (tên đầy đủ "sanayi ve ticaret anonim şirketi" không được rút gọn thành "san ve tic as"); chưa thêm alias vì đã chốt không tinh chỉnh thêm — ghi nhận là hạn chế.
- **Nhãn đầu giá trị hãng** (`identity.strip_manufacturer_labels`): bỏ "hãng sản xuất", "cơ sở sản xuất", "cơ sở - hãng sản xuất", "nhà sản xuất", "hãng sx", "tên hãng" (kèm "(máy chính)", ":" "/"), tối đa 3 lần; nếu còn "chủ sở hữu" chỉ lấy phần trước. Đo trước khi sửa: `reports/silver_final/1c_tat_ca_gia_tri_bi_anh_huong.csv`. Kết quả: 7.492 dòng đổi `manufacturer_key`, số khóa hãng accepted 23.478 → 21.431 (cùng với alias poly medicure, chữ İ).
- **Alias** `poly medicure limidted` → `poly medicure` (tổng 144 alias). Từ 24/11 lỗi gõ token pháp nhân là luật chung (xem "Luật chung 24/11" dưới), alias lẻ này nay thừa (báo cáo lỗi thời).
- **Xuất xứ**: quy tắc nhãn O1/O1b bỏ qua đoạn có dạng "<nước>/<nước khác>" (170 dòng chuyển sang `multiple_candidates`).
- **`model_loose`** = `model_match_key` chỉ giữ chữ/số; `comparison_key = manufacturer_key|model_loose|unit_compare`. Model chỉ gồm dấu câu (316 dòng present nhưng rỗng sau nới) → không identified (294 dòng identified cũ mất tier). Số key 238.761 → 222.665. Tiêu chí "model quá chung" ở Gold tính theo `model_loose`.
- **Giá quy đổi** (`units.base_unit_fields`): `package_parsed`: base_unit = đơn vị nội dung, base_factor = số lượng (lít→ml, kg→g nhân 1000); đơn vị đơn lít→ml 1000, kg→g 1000, còn lại hệ số 1; trạng thái dùng được: accepted, mapped, package_parsed. `price_per_base_unit = donGia / base_factor` (Decimal, làm tròn ROUND_HALF_EVEN về 15 chữ số, 246 dòng bị làm tròn, đếm trong báo cáo lượt chạy); null nếu thiếu donGia/đơn vị chưa chuẩn hóa. Không đổi `donGia`, `khoiLuong`, `comparison_key`. Bằng chứng: `reports/package_base_check` (trung vị tỷ lệ/amount = 1,0).
- **Nhóm hàng 2 cấp** (`product_groups.py`, `config/product_group_rules.json`, `config/reference/bhyt_phu_luc_01.csv`): thứ tự hs → keyword → key_majority (nhóm chiếm ≥ 60%, key có ≥ 2 dòng đã gán) → unclassified. HS quyết cấp 1; trong "Vật tư y tế" cấp 2 theo từ khóa Phụ lục 01 (TT 04/2017/TT-BYT, hợp nhất 14/VBHN-BYT 2025) thắng HS. So khớp thống nhất dấu thanh (hoá/hóa). Chưa phân loại 19,21% (không đạt mục tiêu < 15%). Độ trùng HS–từ khóa là độ nhất quán, không phải độ chính xác; mẫu soát: `reports/accuracy_sample_v1/product_group_sample.csv`.

### Hạn chế còn lại của Silver (chốt khi đóng)

1. **Model là dòng sản phẩm/thương hiệu** trong cùng một hãng (ECO, Hwato…) gộp nhiều sản phẩm: kiểm ở Tầng 3 tại Gold.
2. **54,8% dòng identified (352.505 dòng, 28.039 nhóm) có cùng hãng-model nhưng nhiều đơn vị**: "hộp" không ghi quy cách thì không quy đổi được; quy cách trong `cauHinh` là phiên bản 2.
3. **Model dạng danh sách/khoảng mã** (20,86% dòng identified; 35,1% trong số đó ở key 1 dòng): xử lý tiếp ở Gold.
4. Tên hãng đầy đủ vs viết tắt pháp nhân ("sanayi ve ticaret anonim şirketi" vs "san ve tic as") chưa gộp.

### Hạn chế của định danh

- **Ký tự `|` trong model**: 16 dòng `identified` có `|` trong `model_match_key`, nên chuỗi `comparison_key` (nối bằng `|`) có thể mơ hồ khi tách ngược. Gold sẽ **nhóm theo 3 cột riêng** (`manufacturer_key`, `model_match_key`, `unit_standard`) thay vì tách chuỗi `comparison_key`.
- `comparison_key` gồm quy cách tách được từ `donViTinh` (`unit_compare`, từ 31/10) nhưng chưa gồm quy cách nằm trong `cauHinh`/`brand` (văn bản tự do); không gồm xuất xứ (xuất xứ là chiều phân tích). Nhóm lẫn quy cách sẽ được phát hiện qua độ phân tán giá ở Tầng 3.
- Độ chính xác của key: đã lấy mẫu tầng 4 (150 dòng, run 20261031_112520_812384) — kết quả ở `docs/report_facts.md`, mục "Độ chính xác (soát tay)"; cả 115 cụm alias đã được chủ dự án soát và xác nhận đúng (25/10).

### Chạy lại Silver 23/11 trên Bronze mới — run `20261123_125221_299319` **[verified: code + test + chạy toàn bộ; so sánh `reports/silver_rerun_prep/compare_run.md`]**

Mốc số liệu báo cáo = lần kéo Bronze 23/11/2026 (dữ liệu đến 22/11/2026). 1.030.452 dòng = số id duy nhất của Bronze (khớp, 0 id thiếu); identified 669.471 (64,97%, run trước 64,18%); 212.088 `comparison_key`.

- **An Phú** (`config/manufacturer_aliases.json`): `dược phẩm và thiết bị y tế an phú` và `dược phẩm và tbyt an phú` -> `cpdp và tbyt an phú`; bỏ bí danh `an phú` (key trần `an phú` đứng riêng); `đầu tư y tế an phú` giữ nguyên. Đổi `manufacturer_key` của 1.350 dòng trên các id chung hai run.
- **Cờ `manufacturer_nhieu_hang`** (`identity_fixes.is_manufacturer_numbered_list`): ô hãng gốc là danh sách đánh số ("1. A 2. B"). Chỉ cờ; key không đổi. 789 dòng (737 identified).
- **Cờ `model_nhieu_ma`** (`identity_fixes.split_model_codes`, `is_model_nhieu_ma`): ô model có ≥ 2 mã phân biệt, tách theo xuống dòng, `;`, dấu phẩy không nằm giữa hai chữ số, " hoặc/và/or/and", `->`. Dấu `/` KHÔNG tách ("9003/003", "HIV 1/2" là một mã); dòng xuống ngay trước `-XYZ` là phần tiếp của mã; mô tả có nhãn chỉ đếm phần có nhãn mã/model/code/ref. Chỉ cờ: không tách, không đổi `comparison_key`, không đổi giá. 71.694 dòng (70.722 identified). Trên Silver cũ cho đúng 66.478 dòng như mô phỏng.
- **Nhóm hàng dự phòng** (`config/product_group_rules.json`: `keywords_fallback` 186 cụm, `keyword_start_only_fallback` 12 cụm; `product_groups.fallback_match`): chỉ xét khi hs và `keywords` đều không khớp (nguồn `keyword_fallback`), trước bước nhóm đa số. Dòng đã có nhóm từ hs/keyword không đổi (kiểm tra: 0 dòng đổi trên các id chung). `Chưa phân loại` 18,73% -> 14,36%; 59.020 dòng nguồn `keyword_fallback`. Hai mục này được thêm tay từ `reports/silver_rerun_prep/t4_group_rules_proposal.json`; `reports/silver_final/build_product_group_rules.py` không sinh chúng nhưng giữ nguyên từ file hiện có khi chạy lại.
- **Địa danh trần**: giữ 48 key đã có; 174 ứng viên (181 trên Silver mới) chưa áp, chờ duyệt: `reports/silver_rerun_prep/dia_danh_ung_vien.csv`.
- **Không làm ở Silver (làm ở Gold, task sau)**: tên hiển thị sản phẩm/hãng, nhóm nước sản xuất, loại hàng (làm ở Gold, task sau).
- Hạn chế khi đọc bảng so sánh: bước đơn vị tương đương chạy trên toàn bộ dữ liệu, nên 488 dòng id chung đổi `unit_compare` (và `comparison_key`) chịu ảnh hưởng của dữ liệu mới chứ không chỉ luật mới.

### Luật loại hàng v2: họ hàng + trục thuộc tính **[đã viết, chạy mẫu `--sample 24` 42/42; đã nạp Gold 18:37 (33/33); luật chưa duyệt; v3 sửa tiếp ở mục ngay dưới]**

- Cấu hình: `config/loai_hang_rules.csv` (67 họ: `ma_ho, ten_ho, tu_bat_buoc, tu_loai_tru, nhom_hang, uu_tien, cho_phep_tu_dau_ten, mau_ten, nguon, ghi_chu, duyet`), `config/loai_hang_truc.csv` (25 trục, 99 giá trị, mẫu nhận diện), `config/loai_hang_phu_kien.csv` (danh từ phụ kiện). Bộ máy: `src/loai_hang.py` (một nguồn duy nhất cho `gold_load.py`, `check_quotes.py`, test). Thêm biến thể = thêm dòng config, không viết ngoại lệ trong code. Bản nháp 126 luật giữ ở `reports/loai_hang_v1/loai_hang_rules_draft.csv`, ánh xạ sang bản mới ở `crosswalk_draft_to_new.csv`.
- Khớp trên TÊN HIỂN THỊ của sản phẩm (đã làm sạch), chuẩn hóa chữ thường, bỏ dấu, `µ`→`u`, "10 ml"→"10ml"; ranh giới chữ-số (5ml không khớp 15ml). Mục cách nhau `;` (tất cả phải có), lựa chọn `|`; `re:` là biểu thức thô.
- **Danh từ chính**: tên BẮT ĐẦU bằng từ trong `loai_hang_phu_kien.csv` (nắp, giá đựng/đỡ/để, hộp đựng, dây nối, đầu nối, pin, bóng đèn, linh kiện, phụ kiện, vật tư thay thế, máy, hệ thống, thiết bị...) không khớp họ của sản phẩm chính, trừ họ có `cho_phep_tu_dau_ten = 1` (chính phụ kiện là mặt hàng, ví dụ giá đựng ống falcon).
- **Trục**: mỗi trục của họ phải nhận ra ĐÚNG MỘT giá trị (hoặc có giá trị mặc định); thiếu hoặc mâu thuẫn thì không gán (lý do `thieu_truc`, `mau_thuan_truc`). Họ không có `tu_bat_buoc` chỉ "có tín hiệu" khi một trục nhận ra giá trị (tránh báo thiếu trục cho mọi tên). Nhiều họ cùng gán: ưu tiên nhỏ thắng; cùng ưu tiên mà khác loại thì không gán (`nhieu_ho`).
- **Loại hàng = (họ, giá trị từng trục)**; đơn vị gốc KHÔNG nằm trong loại hàng (quyết định 4). Mọi thống kê giá tính riêng theo (loại hàng, đơn vị gốc); không trộn đơn vị trong một trung vị.
- Hóa chất sinh hóa (quyết định 2): họ `SH` = chất phân tích × vai trò (thuốc thử, hiệu chuẩn, kiểm chuẩn, rửa, pha loãng), chỉ cho các chất đã có luật thuốc thử; họ `SH-DTS` = hiệu chuẩn/kiểm chuẩn đa thông số hoặc không nêu chất phân tích; chất khác không gán.
- Kết quả mô phỏng (Silver run `20261123_125221_299319`): 154 loại hàng có sản phẩm; gán 24.497 sản phẩm (11,55%), 120.070 dòng identified (17,94%; bản nháp 14,25%); không gán do thiếu trục 20.821 sản phẩm. Ba cặp sai của mẫu v1 (nước cất 1 lần, Dengue kháng nguyên, nắp ống PCR) hết sai bằng cơ chế chung. `reports/loai_hang_v1/REPORT_v2.md`.
- Kiểm tra tự động độ đồng nhất (`review_queue.csv`): cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch và P75/P25 ≥ ngưỡng 5,62 (rào Tukey trên thang log của phân bố tỷ số, sàn 5) vào hàng đợi kèm 5 tên ở hai đầu giá; 22 cặp.
- **Giới hạn đã biết**: thuốc thử cho hệ máy ĐÓNG (chỉ chạy trên máy của một hãng, ví dụ Roche cobas) và hệ máy MỞ có giá khác nhau nhiều; loại hàng chưa tách theo hệ máy, nên khoảng P25–P75 của hóa chất xét nghiệm rộng hơn vật tư. Sản phẩm không nêu đủ thuộc tính không được gán. Nhãn đúng/sai trên mẫu do trợ lý giải 10 ô "?" (chủ dự án đã duyệt); mẫu v2 chờ chủ dự án chấm.
- **Quy đổi giá báo (quyết định 3)**: đơn giá = thành tiền / khối lượng khi có thành tiền, vì file xuất từ muasamcong để ô "3.000" (dấu chấm ngăn nghìn) và Excel đọc thành 3. Thành tiền dạng chữ có dấu chấm nghìn là đồng; số thuần nhỏ hơn 1.000.000 coi là nghìn đồng. `check_quotes.py` ghi cách quy đổi từng dòng.
- **Nhãn 4 mức** (`check_quotes.py`): trong mức phổ biến (P25–P75); cao hơn / thấp hơn mức phổ biến (ngoài P25–P75, trong 0,1–10 lần trung vị); nghi sai số hoặc sai đơn vị (≥ 10 lần hoặc ≤ 0,1 lần trung vị); chưa đủ dữ liệu (< 3 dòng sạch). Dòng không có loại hàng: gợi ý 3 họ gần nhất, "cần xác nhận".
- **Gold (v2)**: `dim_loai_hang` (+`it_du_lieu` = dưới 10 dòng sạch trong 24 tháng), `dim_san_pham.ten_hien_thi/loai_hang_key/ma_loai_hang/ti_le_model_nhieu_ma`, `dim_hang.ten_hien_thi` (ghi đè tay `config/manufacturer_display_overrides.csv` > luật tự động `src/display_names.py`, từ 07/12 làm sạch nhãn và ô nhiều hãng bằng `src/display_clean.py`; `ten_goc_pho_bien` giữ tên cũ; cột mới `la_nhieu_hang`, `hang_tim_kiem`, `model_hien_thi`, `model_tim_kiem`, `ten_tim_kiem_gold`: xem mục Tên hiển thị v2), `dim_xuat_xu.nhom_nuoc_sx` (`config/origin_regions.csv`; "Chưa xác định" chỉ cho dòng không có nước), view `v_tra_cuu_loai_hang`, `v_gia_theo_nhom_nuoc` (`sql/gold/03_loai_hang.sql`), `v_tra_cuu_gia` (+`du_dieu_kien_so_gia` = ≥ 3 dòng sạch và tỷ lệ dòng `model_nhieu_ma` < 50%). Cửa sổ giá 12 tháng; dưới 3 dòng sạch thì 24, rồi 36 tháng, tính theo NGÀY MỐC DỮ LIỆU (ngày đăng lớn nhất trong fact), không theo ngày hôm nay; `cua_so_thang` ghi cửa sổ đã dùng.
- **Tên hiển thị sản phẩm** (`display_names.clean_product_name`, `pick_display_name`): nối dòng ngắn, bỏ gạch đầu dòng/số thứ tự, bỏ mã catalogue trùng model; đếm KHÔNG phân biệt hoa thường, hiển thị biến thể gốc phổ biến nhất, hòa theo thứ tự chữ. 265 sản phẩm đổi nghĩa (không chung từ chính nào với tên cũ) vào `display_name_review.csv` để chủ dự án soát; chưa sửa tay. Nhóm nước sản xuất chỉ để tham khảo, KHÔNG phải phân nhóm theo Thông tư 57/2025.

## Giới hạn nguồn dữ liệu

### a. Thiếu hãng và model

- Số liệu từ `reports/identity_missing/REPORT.md` (đọc Bronze thô, 23/10): 301.421/1.001.706 dòng (**30,09%**) thiếu cả `hangSanXuat` và model (Silver sau chuẩn hóa: 301.497 = 30,10% `empty`×`empty`; chênh do định nghĩa). Trong 301.421 dòng này `hangSanXuat` và `kyMaHieu` **vắng hẳn khỏi JSON** ở 301.346 dòng, chỉ 75 dòng có khóa nhưng rỗng.
- Tập trung theo thời gian: top tháng 2023-12 (35.829), 2024-01 (29.044), 2023-08 (27.101). Trên Silver (`published_date`, đo inline 26/10): giai đoạn 2023-08 → 2024-01 có 161.181/161.567 dòng (99,76%) thiếu cả hai; ngoài giai đoạn đó 140.316/840.139 (16,70%). Không tập trung theo chủ đầu tư (10 `maCdt` đứng đầu chiếm 11,92% nhóm thiếu); 100% cùng `type/tab`; `bidForm` CHCTRG chỉ xuất hiện ở nhóm thiếu.
- **Theo tháng đăng kết quả (đo lại 12/11 trên Silver run `20261031_222552_210629`, `reports/key_fragmentation/hang_model_by_month.csv`)**: dòng có `manufacturer_raw` là 0% suốt 2023-01 → 2023-12 (175.880 dòng), 1,3% ở 2024-01, 1,8% ở 2024-02, rồi tăng dần: 7,9% (2024-03), 22,3% (04), 40,9% (05), 62,6% (06), 72,4% (07), 58,8% (08), 92,3% (09), 99,2% (10); từ 2025-01 gần 100%. Nghĩa là giai đoạn thiếu **dài hơn** "2023-08 → 2024-01" ở trên: toàn bộ 2023 (kể cả 2023-01 → 2023-07, 43.743 dòng) và 2024-02 đều thiếu gần hết, và nguồn chỉ ghi đủ từ khoảng 2024-09/10 (tỷ lệ 16,70% "ngoài giai đoạn" ở bullet trên gồm các tháng này). Dòng identified đầu tiên: 2024-01-17. Chưa kiểm vì sao nguồn đổi theo thời gian (cùng mức bằng chứng **[reported]** như bullet nguyên nhân bên dưới).
- `donGiaDuThau` gần như không có ở nhóm thiếu (1/301.421) so với 396.920/698.945 (56,79%) ở nhóm có đủ.
- Nguyên nhân: chủ dự án đã kiểm tra và xác định **không do crawler mà do nguồn** **[reported]**. Phương pháp kiểm tra: check trên chính web. Lưu ý mức bằng chứng: `REPORT.md` chỉ nêu đây là giả thuyết H1 và các bước kiểm chứng K1–K4 (gồm đối chiếu `payload_template.json`/log crawler) — chưa có kết quả K1–K4 trong repo.
- Hệ quả: các dòng này không thể định danh (tier unidentified), nhưng vẫn được dùng cho câu hỏi 2 và 3.

### b. donGia và donGiaDuThau

Đo toàn bộ Bronze thiết bị bằng `reports/bronze_price_fields/check_price_fields.py` (26/10; output `check_price_fields_output.json`; "có" = tồn tại, không null, không rỗng), 183 file, 1.001.706 dòng, 0 dòng lỗi JSON:

| donGia | donGiaDuThau | Dòng |
|---|---|---|
| có | có | 396.934 (bằng nhau 396.934; khác nhau 0) |
| có | không | 603.207 |
| không | không | 1.565 |
| không | có | 0 |

Khớp đúng số chủ dự án đo 23/10. Dự án dùng `donGia`; `donGiaDuThau` không thêm thông tin.

### c. Phạm vi dữ liệu theo câu hỏi phân tích (số dòng Silver, run 31/10)

| Câu hỏi | Phạm vi | Số dòng |
|---|---|---|
| 1. Chênh lệch giá sản phẩm so sánh được | chỉ `identity_tier = identified` | 642.858 (64,18% tổng; run `20261115_184419_043679`); 206.205 `comparison_key`, trong đó 73.797 key có >= 2 dòng. (Run `20261031_222552_210629` trước sửa định danh: 222.665 key, 77.988 key >= 2 dòng. Run trước `20261031_112520_812384`: 643.152; 238.761 key; 78.098 key >= 2 dòng; số dòng có `unit_price` > 0 chưa đo lại ở run cuối: 642.358 thuộc run trước) |
| 2. Cơ cấu nhóm hàng | toàn bộ giai đoạn (published_date 2023-01-31 → 2026-10-17) | 1.001.706 (`unit_price` > 0: 1.000.141) |
| 3. Phụ thuộc nhà cung cấp | toàn bộ giai đoạn | 1.001.706 (có `supplier_codes_raw` không rỗng: 1.001.705) |
| 4. Tiến độ hợp đồng (mở rộng) | Bronze hợp đồng, không phải Silver | 77.226 bản ghi / 76.579 contractCode; 345/1.890 nhà đầu tư (18,2540%) khớp chặt với thiết bị |

Các số trên do `reports/silver_rules_tuning_v2/build_report_facts.py` đo (DuckDB, chỉ đọc) và ghi trong `docs/report_facts.md`; số `unit_price` > 0 và `supplier_codes_raw` của câu 2, 3 đo inline ngày 26/10 (không đổi vì quy tắc 31/10 không đụng các cột này).

### d. Đơn vị: không quy đổi theo hệ số (ml/lít, g/kg) **[verified mô phỏng 30/10; quyết định 31/10]**

`ml` và `lít`, `g` và `kg` được giữ là đơn vị khác nhau. Đo (`reports/rules_tuning_v1/sim/A_U7_pairs_measure_only.csv`): ml 92.568 dòng / lít 14.011, 845 nhóm (hãng, model) có cả hai, trung vị tỷ lệ giá ml/lít = 0,0010; g 2.329 / kg 7.902, 95 nhóm, tỷ lệ 0,0010 — đúng quan hệ quy đổi nên không phải đồng nghĩa. Hệ quả: cùng sản phẩm ghi hai đơn vị thành hai `comparison_key`, không so sánh giá được với nhau. Quy đổi theo hệ số là hướng phát triển.

### e. Xuất xứ cấu trúc dài chưa xử lý

Khoảng **100.000 dòng** (100.144, run 31/10) có `origin_status = needs_review` với lý do "có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán": chuỗi `xuatXu` chứa nước kèm mã sản phẩm, tên hãng, địa chỉ (~29.000 dạng cấu trúc khác nhau). Chưa có quy tắc an toàn; cần soát độ chính xác theo mẫu cấu trúc. Các dòng này vẫn dùng cho các câu hỏi không cần xuất xứ; xuất xứ chỉ là chiều phân tích (không vào `comparison_key`).

### f. Số lưu hành (`soLuuHanh`) không dùng để ghép sản phẩm **[verified khảo sát 30/10]**

Chỉ 58.585/1.001.706 = **5,85%** dòng có `soLuuHanh` không rỗng (0% trước 2023-09), nhiều giá trị là giữ chỗ ("-", ".", "theo E-HSDT"), và nhiều số công bố (PCBA/PCBB) là số của đơn vị nhập khẩu/phân phối dùng chung cho nhiều hãng sản xuất (1.019 giá trị gắn từ 2 `manufacturer_key` trở lên trong tập identified). Vì vậy không dùng `soLuuHanh` để gộp hãng hay ghép sản phẩm. Ghép với dữ liệu đăng ký lưu hành của Bộ Y tế là hướng phát triển. Chi tiết: `reports/survey_price_reg/REPORT.md`.

### g. Giá trị số cực lớn trong fact **[verified chỉ đọc `gold` 17/11]**

- `reports/tang3/check_fact_numeric_anomalies_output.txt`: không cột numeric nào của `gold.fact_trung_thau` vượt Decimal .NET (tối đa 22 chữ số có nghĩa; giá trị lớn nhất 1,7e15). Giá trị lớn nhưng hợp lệ về kiểu: `don_gia` tối đa 1,998e11 (2 dòng, `so_luong` 1, cờ `none`); `so_luong` tối đa 1,46e9 (dòng `44dc491d-...`, `don_gia` 5, cờ `none`); `gia_tri_uoc_tinh` tối đa 1,7e15 (10 dòng >= 1e12, đều có `so_luong` hoặc `don_gia` rất lớn); 2.160 dòng `so_luong` >= 1e6. Nghi nhập sai đơn vị/số 0 ở nguồn; chưa gắn cờ riêng, chưa sửa.

### h. Lỗi nhập liệu ở ô tên, hãng, model của nguồn **[verified chỉ đọc 23/11; chưa sửa trong pipeline]**

Số đo trên Silver run `20261115_184419_043679`; chi tiết và mẫu: `reports/silver_rerun_prep/`.
- **Tên hàng hóa** (`tenThietBi`): 6.914 dòng nhiều dòng (3.456 tên phân biệt; phần lớn là tiêu đề bị ngắt dòng, một phần là danh sách mô tả có gạch đầu dòng); 39 dòng mở đầu bằng nháy `'`, 237 dòng bằng gạch đầu dòng, 519 dòng bằng số thứ tự (`(30)`, `12.`); 263 dòng identified có mã catalogue đứng trước tên trùng model. Tên hóa chất bắt đầu bằng số (`1-butanol`, `4 - aminobenzen`, `0,45% ...`) là hợp lệ và phải được giữ.
- **Hãng**: ô hãng dạng danh sách đánh số (`1. A 2. B`): 268 chuỗi / 713 dòng; địa danh trần làm key hãng: 48 key / 1.248 dòng (luật `is_bare_name`) cộng 174 ứng viên chưa trong luật; cụm An Phú gộp hai pháp nhân khác nhau qua alias (1.356 dòng đổi key khi bỏ 3 alias); cụm Sterimed gộp chuỗi `s.r.o/SAS` (10 dòng) vào Sterimed Surgicals India.
- **Model nhiều mã**: 66.478 dòng (6,64% Silver; 10,19% dòng identified) có nhiều mã trong một ô (xuống dòng, `;`, dấu phẩy, `->`); dấu `/` trong một mã (`9003/003`, `5/0`) KHÔNG phải nhiều mã; dạng `A / B` nhập nhằng (3.573 dòng).
- **Nhóm hàng**: 18,73% dòng `Chưa phân loại`; đuôi dài 97.587 tên phân biệt; 300 tên phổ biến nhất chỉ phủ 10,3%.

### i. Tên, hãng, model lưu Unicode không phải dạng NFC **[verified chỉ đọc `gold` 07/12; chưa sửa]**

- Trên Gold mốc 05/12: `dim_san_pham.ten_hien_thi` 4.196 giá trị, `dim_san_pham.model_goc` 342, `dim_hang.ten_hien_thi` 79 không ở dạng NFC (`IS NOT NFC NORMALIZED`): chữ có dấu lưu thành chữ cái cộng dấu rời.
- Hệ quả: so chuỗi thô (SQL `ILIKE`, `=`) bỏ sót khi người dùng gõ dạng dựng sẵn. Ví dụ ô Tên: `dung dịch rửa` ra 2.178 sản phẩm với `ILIKE`, 2.213 sau `normalize(..., NFC)`. Power BI (culture `vi-VN`) tự coi hai dạng là một. Số đo từng từ khóa: `reports/powerbi_check/o_tim_hut.csv`.
- Chưa kiểm: nơi trong pipeline cần chuẩn hóa và ảnh hưởng tới khóa định danh.

## Ánh xạ tỉnh cũ -> tỉnh mới cho Gold (`dim_tinh`) **[verified code + chạy mẫu; chủ dự án duyệt 9/11]**

- Bảng `config/reference/tinh_cu_moi.csv` do `reports/gold_prep/build_tinh_cu_moi.py` sinh từ Silver (run `20261031_222552_210629`, 105 cặp (mã, tên) trong `locations_raw`) và NQ 202/2025/QH15 (Điều 1 khoản 1–24: 34 đơn vị cấp tỉnh). Khớp theo **tên** sau khi bỏ tiền tố và dấu; mã nguồn đặc biệt (Toàn quốc, Ngoài lãnh thổ Việt Nam) có `loai` riêng. Không đoán: tên không có trong nghị quyết thì để trống và liệt kê ở `reports/gold_prep/tinh_chua_xac_dinh.md`.
- **Ghi đè có duyệt** (dòng `tinh_ghi_de` trong `config/review_decisions.csv`, không sửa tay CSV; trước 24/11 là danh sách `DUYET_GHI_DE` trong script): mã `411` "Tỉnh Thừa Thiên Huế" (9.566 dòng) -> "Thành phố Huế" (cùng chuỗi với dòng mã `46`). Căn cứ: Nghị quyết 175/2024/QH15 thành lập thành phố Huế trực thuộc trung ương trên cơ sở toàn bộ tỉnh Thừa Thiên Huế, hiệu lực 01/01/2025. Chủ dự án duyệt 9/11/2026. Văn bản này **chưa nằm trong `docs/references/`** (căn cứ theo lời chủ dự án, chưa đối chiếu với văn bản).
- Trong fact: tỉnh = tỉnh **đầu tiên** trong `locations_raw`; `nhieu_tinh` khi có từ 2 tỉnh mới phân biệt; dòng thiếu địa điểm -> khóa -1. Sau ghi đè không còn mã nào để trống (đã chạy lại script: chỉ dòng mã 411 đổi so với bản trước).

## Quy tắc xử lý giá ở Gold — quyết định 31/10 **[proposed — chưa triển khai, làm ở Gold bằng SQL]**

- **Không tự sửa giá** trong Silver hay Gold. Khảo sát (`reports/survey_price_reg/REPORT.md`) trên quần thể identified, quantity > 1, giá > 0: `suspected_total` 166 dòng (0,0422% dòng được đánh giá) và `price_outlier` 260 dòng (0,0661%) — rất ít; hình dạng phân bố (tập trung ở quantity = 2) gợi ý phần lớn là trùng ngẫu nhiên hơn là lỗi nhập hệ thống, chưa có hồ sơ gốc để kết luận.
- Trong mỗi `comparison_key` đủ dòng (khảo sát dùng >= 3 dòng): gắn **`price_outlier`** khi `giá / trung vị` >= 10 hoặc <= 0,1; gắn **`suspected_total`** khi thêm điều kiện `quantity` >= 3 và `giá / trung vị` xấp xỉ `quantity` (sai lệch tương đối <= 10%).
- Dòng gắn cờ **bị loại khỏi thống kê giá mặc định**; báo cáo dùng **trung vị**. Ngưỡng này khác khảo sát ở hai điểm (thêm ngưỡng <= 0,1 phía dưới; `suspected_total` đòi quantity >= 3 thay vì > 1) nên số dòng bị gắn cờ ở Gold cần đo lại.

## Kiểm tra thủ công của chủ dự án (top key hãng) **[reported]**

Chủ dự án soát danh sách key hãng có nhiều dòng nhất và phát hiện 5 mẫu lỗi; cách xử lý hiện nằm trong code/config:

| # | Mẫu lỗi | Cách xử lý |
|---|---|---|
| 1 | Hãng kèm tên nước ("... Inc., Ai-len", "...-Đức") | Cắt tên nước ở cuối khi có dấu phân cách ngay trước (`manufacturer_country_strip_v1`); không cắt nếu nước nằm trong tên công ty (không có dấu phân cách) |
| 2 | Cột hãng chỉ ghi tên nước | `country_only`, key null → tier `pending`, không tạo `comparison_key` |
| 3 | Viết tắt pháp nhân tiếng Việt (CP, CTCP, CTY) | Thêm vào token Việt cắt ở đầu/cuối trong `identity_rules.json` |
| 4 | Tên viết tắt trong ngoặc như "(MPV)" | Ngoặc chỉ bị thay bằng khoảng trắng nên "mpv" còn lại trong key; đưa về đích bằng alias duyệt (`mpv`, `nhựa y tế việt nam mpv` → `nhựa y tế việt nam`), từ 24/11 là dòng `alias_don` trong `config/review_decisions.csv`; 32 trường hợp tương tự (M5, nhãn D) cũng là `alias_don` |
| 5 | Quan hệ gia công OEM ("sản xuất cho ...") | Marker OEM → `needs_review` (`oem_relationship_v1`), key bị bỏ marker nhưng không dùng so sánh → tier `pending` |
| 6 (31/10) | Câu tham chiếu hồ sơ thay tên hãng/model (khảo sát `reports/identity_reference_phrases/`) | Cụm trong `reference_phrases` → hãng `needs_review` (`manufacturer_reference_v1`), model `placeholder` (`model_reference_v1`); từ 24/11 có thêm cờ riêng từng cụm |

Số lượng key đã soát và danh sách cụ thể: tầm 50 key đầu; tập dữ liệu hỗ trợ: `reports/identity_profile/top200_manufacturer_keys.csv`. Các kiểm tra thủ công khác: duyệt 228 cặp alias (161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; `reports/identity_profile/alias_candidates_reviewed_v1.csv`); xem 20 dòng mẫu quy tắc nhãn O1 trước khi duyệt (`reports/rules_tuning_v1/sim/B_samples.csv`) — xem mẫu, chưa phải đo độ chính xác.

## Câu hỏi mở / chênh lệch (cần quyết định hoặc xác minh thêm)

1. **Divergence profiling vs Silver — ĐÃ GIẢI QUYẾT 20/10 (container, read-only)**: nguyên nhân tìm thấy và đối chiếu xong; xem `reports/origin_divergence/` và docs/progress.md. Hai luồng đưa input khác nhau cho `normalize_origin`: Silver đánh giá `origin_raw` (giữ `\\r\\n`), profile đánh giá cột `origin` đã clean (`clean_text` gộp `\\r\\n` thành một space). Vị trí newline đóng vai trò ranh giới cấu trúc trong nhận diện xuất xứ (`_line_separators`), nên text gộp mất bằng chứng đó: 18.265/1.001.706 dòng (1,82%) đổi trạng thái, hầu hết needs_review/multiple/scoped/extracted → unmapped. Mô phỏng luồng profile từng dòng tái tạo đúng tổng profile (unmapped 30.398, needs_review 176.081, extracted 110.911). Fix tối thiểu: profile cột `origin_raw` thay vì `origin`
   (thay đổi chỉ profile; không đổi rules hay code Silver).
2. `CSV_MAX_RECORDS = 10_000` trong code hiện tại (và `equipments.csv` đúng 10.000 dòng);
   bàn giao nhớ phiên 18/10 có 100.000. Xác nhận giới hạn nào dự định dùng tiếp
   (docstring `export_combined_csv` còn ghi "100.000 dòng" — comment cũ, chỉ ghi chú).
3. ~~`reports/silver/` thiếu JSON báo cáo~~ — **đã giải quyết 26/10**: thư mục chưa tồn tại trước lượt chạy; lượt `20261026_001547_109203` tạo báo cáo từng chunk và báo cáo lượt (`reports/silver/equipment_run_20261026_001547_109203.json`). Báo cáo các lượt trước chỉ còn ở log.
4. Độ chính xác (không phải coverage) của extracted/fuzzy mới — sample review còn chờ.
5. Chính sách dùng `TRIAL_CHUNK_KEY` / `PROCESS_ALL_CHUNKS` cho chạy một phần.

### Luật loại hàng v3 (23/11) **[đã viết + 339 test + `--sample 24` 42/42; Gold đầy đủ chưa nạp bằng v3; luật và nhãn AI chưa duyệt]**

Mọi thay đổi là cơ chế chung trong `src/loai_hang.py` + dòng config, không có ngoại lệ trong code:

- **Danh từ đầu của họ**: bỏ các từ mở đầu chung (`config/loai_hang_tu_mo_dau.csv`) rồi lấy từ đầu; họ có dòng `cho_phep = 1` trong `config/loai_hang_dau_danh_tu.csv` chỉ nhận tên có danh từ đầu thuộc danh sách. Sinh bởi `reports/loai_hang_v1/gen_v3_config.py`: từ đầu chiếm ≥ 10% sản phẩm của họ, hoặc từ đầu của từ khóa chủ dự án khai báo. Họ theo chất phân tích (SH, SH-DTS, HH, PCR*) không áp dụng. Danh sách `phu_kien` giữ nguyên (bỏ đi chỉ đổi 54 sản phẩm / 64 dòng, chưa tự bỏ).
- **Mã Latin ngắn**: mã toàn ASCII chỉ khớp từ gốc không dấu (`norm_latin`); mã trong `config/loai_hang_tu_viet.csv` (từ tiếng Việt có dấu thường gặp) vẫn khớp bình thường. `gót` không còn khớp `GOT`.
- **Combo**: tách `+` ngoài ngoặc, ≥ 2 vế, mỗi vế bắt đầu bằng danh từ đầu của MỘT họ bất kỳ thì không gán loại hàng (`combo`). `D(+)`, `IgM + IgG`, `5+1` không phải combo.
- **Trục**: mọi trục có ≥ 2 giá trị khớp là mâu thuẫn (`mau_thuan_truc`), không gán. Thêm từ vai trò: `controls`, `ctl` (kiểm chuẩn); `hiệu chứng`, `(chuẩn)` (hiệu chuẩn).
- **Đo**: phủ cùng tiêu chí v2 (họ + trục, mọi đơn vị gốc) 17,94% → 17,57%; 501 sản phẩm (1.486 dòng) bị loại bởi danh từ đầu, mẫu 20 chờ chủ dự án chấm. `review_queue` 22 → 18 cặp.
- **Tên hiển thị v3**: bỏ ứng viên câu thông số (`Nhãn:` trong 30 ký tự đầu), ứng viên chung (≤ 2 từ toàn từ chung theo tần suất, có từ rất chung), ưu tiên ứng viên chứa token định danh (HbA1c, G6PD, NaOH) khi tên cũ có. 637 tên đổi; 65 tên mới mất token định danh (chưa xem).
- **`origin_regions.csv` thiếu một nước**: không dừng lượt nạp; nhóm `Chưa phân nhóm` (khác `Chưa xác định` = dòng không có nước), ghi `reports/gold_load/origin_regions_missing.csv`, cảnh báo trong reconcile.
- **`check_quotes.py`**: `--don-vi-tien {dong,nghin_dong}` (mặc định `dong`) cho cả file; ô số thuần < 1.000 có phần thập phân → "Cần xác nhận đơn vị tiền", không tự nhân 1.000. Không còn giả định "< 1.000.000 là nghìn đồng".
- **Chưa làm / chưa quyết**: đơn vị đóng gói không rõ quy cách (chờ chủ dự án chốt); đề xuất trục `de_xuat_truc_v3.csv`; độ đúng của loại hàng v3 (mẫu `sample_to_review_v3.csv` chưa chấm).

### Luật loại hàng v4/v5 (24/11, 29/11) **[verified code + 403 test + `--sample 24` 34/34; Gold đầy đủ chưa nạp; nhãn AI chưa duyệt; mục C chờ chủ dự án]**

Cơ chế chung trong `src/loai_hang.py` + dòng config (`reports/loai_hang_v1/REPORT_v4.md`):

- **Danh từ đầu**: 38 từ duyệt thêm; nhóm danh từ đầu dùng chung (`loai_hang_nhom_dau_danh_tu.csv`: test nhanh, ống thông); bỏ nhãn danh sách (`src/list_label.py`); xét mọi ranh giới từ mở đầu. **Dung sai lỗi gõ (29/11)**: chỉ áp cho từ KHÔNG nằm trong `loai_hang_tu_pho_bien.csv` (từ có dấu xuất hiện ≥ 10 sản phẩm; từ phổ biến là từ thật) và so khoảng cách sửa ≤ 1 trên dạng CÓ DẤU với dạng có dấu của danh từ đầu; không nạp file thì không dung sai. Bản 23/11 so trên dạng bỏ dấu nên cho qua oan nhuộm/nhóm, bình/định, khẩu/khay (42/51 ca là oan, 17.187/17.201 dòng ở bước kiểm danh từ đầu; ảnh hưởng lên loại hàng cuối cùng chỉ 1 sản phẩm).
- **Phủ định** (`loai_hang_phu_dinh.csv`: không, non, without, không có, **chưa**): mẫu nằm ngay sau (≤ 2 token) bị phủ định. **Cụm ghép gạch nối** ≥ 3 đoạn là một từ. **Khoảng giá trị** `0.1-0.2 mL` là hai giá trị. **Nhiều chất** (`loai_hang_nhieu_chat.csv`): hiệu chuẩn/kiểm chuẩn nhiều chất → họ đa thông số, thuốc thử nhiều chất → mâu thuẫn trục. **Lĩnh vực** (`loai_hang_linh_vuc.csv`): tên mang dấu hiệu lĩnh vực khác họ thì không gán.
- **Trục loại mẫu của họ SH**: niệu, dịch não tủy là giá trị riêng; cột `khi_nhieu_gia_tri = mac_dinh` (29/11): tên nêu ≥ 2 loại mẫu (huyết thanh VÀ nước tiểu) là thuốc thử dùng chung, dùng giá trị mặc định. **COMBO** của test nhanh đòi cả kháng nguyên lẫn kháng thể (29/11). Chất `MALB` (Microalbumin) thêm 29/11; `ALB` loại trừ microalbumin.
- **Giá trị mặc định của trục** (`mac_dinh_khi_khong_ghi` + `bang_chung_mac_dinh`, luật P75/P25 ≤ T = 2,28): `LAM-KINH.loai_lam.THUONG` và `DIEN-CHAM.kim.THUONG` đạt; **`SH.vai_tro.THUOC_THU` (35%) và `SH.loai_mau.HUYET_THANH` (41%) KHÔNG đạt (cần 75%)** nhưng cờ vẫn bật vì tắt làm độ phủ 17,36% → 12,10% (vượt ngưỡng dừng 3 điểm); chờ chủ dự án.
- **Đo (Silver `20261123_231420_184449`)**: độ phủ v3 17,57% → v4 17,36% → v5 17,41% (cùng tiêu chí); 154 → 174 → 176 loại hàng. Mẫu v4 (30 cặp): 26 D, 4 S = 86,7% (nhãn AI).
- **View Gold**: `v_tra_cuu_loai_hang` có `khoang_gia_chua_dong_nhat` (≥ 10 dòng sạch và P75/P25 ≥ max(hàng rào Tukey trên của log tỷ số mọi cặp ≥ 10 dòng, 5,0), tính trên cửa sổ của view) và `don_vi_dong_goi` (đơn vị gốc ∈ nhóm `package` của `packaging_pattern` trong `config/units_rules.json`). Nhãn báo giá bỏ theo chỉ đạo 29/11.
- **Giới hạn**: từ thật hiếm không dấu chưa gặp trong mẫu nhãn vẫn có thể lọt dung sai (tối đa đã đo: 18 sản phẩm, 26 dòng nếu chỉ dùng tần suất); danh sách từ cưỡng bức theo nhãn S (`nguon = nhan_S_claude_29_11`) là nhãn AI chưa duyệt. `evaluate_v5.py` tái dựng bản v4 bằng cách hoàn nguyên cấu hình trong bộ nhớ.

### Luật loại hàng v7 (06/12) — hai luật chung và hai lỗi mẫu v6 **[verified code + 448 test + `--sample 24` 34/34 + số đo trên toàn Silver hiện hành bằng DuckDB; Gold đầy đủ chưa nạp bằng v7; nhãn AI chưa duyệt]**

Báo cáo: `reports/loai_hang_v1/REPORT_v7.md`. Silver run `20261206_022532_261903` (1.037.255 dòng; dữ liệu đến 05/12/2026). Gold hiện hành (lượt tự động 06/12) là **v6**: chạy lại v6 trên cùng Silver cho đúng 24.135 sản phẩm / 170 loại hàng của Gold. Độ phủ (cùng tiêu chí v2–v6, "họ + trục, mọi đơn vị gốc", dòng identified): **v6 17,9777% → v7 17,8489% (−0,1288 điểm)**; 24.135 → 23.986 sản phẩm; 170 → 172 loại hàng.

- **Luật 1, lệch giá (`src/loai_hang_gia.py`, gọi từ `gold_load.build_products`)**: sản phẩm đã có loại hàng và ≥ 3 dòng sạch mà trung vị giá/đơn vị gốc lệch **≥ 10 lần hoặc ≤ 0,1 lần** so với trung vị của cặp (loại hàng, đơn vị gốc) thì không được gán loại hàng đó (lý do `lech_gia_loai_hang`). Trung vị cặp tính trên dòng sạch, theo dòng, **một lượt** trước khi loại. Ngưỡng = ngưỡng cờ `price_outlier` Tầng 3 (`gold_load.PRICE_OUTLIER_RATIO`; test đối chiếu `sql/gold/02_tang3.sql`). Tác động: 161 sản phẩm / 1.174 dòng identified (−0,1738 điểm), **41 loại hàng** (nhiều nhất đa thông số hiệu chuẩn, ống nội khí quản, hồng cầu lưới); đè lưỡi: B. Braun (8,68 triệu đ), inox (~50 nghìn đ) rời "Đè lưỡi gỗ / cái".
- **Luật 2, tên hứa thì luật đòi (`src/loai_hang_hua.py`, test `HuaThuocTinhTests`)**: mọi từ của tên loại hàng phải nằm trong từ bắt buộc, mẫu giá trị trục, danh từ đầu được phép của họ hoặc `config/loai_hang_tu_chung.csv` (từ ở ≥ 10 sản phẩm và ≥ 5 họ, sinh bằng `reports/loai_hang_v1/gen_tu_chung.py`); còn từ nào là test fail. Sửa (a) đổi tên hoặc (b) thêm vào điều kiện, chọn theo chênh trung vị giá nhóm có/không có từ ≥ 3 lần (b): `reports/loai_hang_v1/v7_hua_thuoc_tinh.csv`. Kết quả: "gỗ" (chênh 82,7 lần) → luật đòi `acc:gỗ|go`; ATCC, "tĩnh mạch", HDL/LDL-Cholesterol, Urea (BUN), Anti-D (Rh), "kết hợp", "ngân hàng" → đổi tên (19 loại hàng đổi tên, mã giữ nguyên); `citrate`, `acetylene` → thêm cách viết vào mẫu (+62 sản phẩm / 388 dòng). Net luật 2: +0,0450 điểm.
- **Khớp cụm dài nhất trong một trục** (`Axis.match`, công tắc `khop_dai_nhat`): khi ≥ 2 giá trị cùng khớp mà cụm của một giá trị nằm trọn trong cụm dài hơn của giá trị khác thì bỏ giá trị cụm ngắn (Albumin trong Glycated Albumin); chất `GA` thêm vào từ điển (`SH.GA.*`). **Mục `acc:`** trong mẫu nhận diện: khớp nguyên từ trên dạng CÓ DẤU (`acc:máu` không khớp mẫu, màu, MAU); `máu` và `whole blood` thêm vào loại mẫu huyết thanh nên tên "trong máu, nước tiểu" là dùng chung nhiều loại mẫu, không còn `.NIEU`.
- **Engine chỉ xét tên hiển thị, không xét model**: "Que đè lưỡi" có model "Que đè lưỡi gỗ" (hàng gỗ thật, 276 đ) mất loại hàng sau luật "gỗ" (5 sản phẩm / 10 dòng). Không đổi vì đọc model cho mọi họ chưa đo.

### Tên hiển thị v2: hãng, model, tên sản phẩm (07/12) **[verified code + 498 test + `--sample 24` 42/42 + số đo trên toàn Silver hiện hành bằng DuckDB; Gold đầy đủ chưa nạp; nhãn AI chưa duyệt]**

Báo cáo: `reports/display_names_v2/REPORT.md` (`do_truoc.md`, `do_sau.md`). Mã `src/display_clean.py`; dữ liệu `config/display_labels.csv` (nhãn theo trường và vai trò) và `config/display_rules.csv` (giới hạn hãng 60, model 40, tên 100; ngưỡng viết hoa 80% và 20 ký tự; tiền tố "Nhiều hãng: "; hậu tố " (+n mã)"; tên khi ô hãng chỉ có nhãn). Thêm biến thể nhãn = thêm một dòng config; danh sách nhãn ban đầu sinh theo tần suất bằng `reports/display_names_v2/gen_nhan.py`.
- **Ba dạng mỗi trường**: gốc (`model_goc`, `ten_thiet_bi`, `ten_goc_pho_bien`; không sửa), hiển thị (`dim_hang.ten_hien_thi`, `dim_san_pham.model_hien_thi`, `ten_hien_thi`), tìm kiếm (`hang_tim_kiem`, `model_tim_kiem`, `ten_tim_kiem_gold`: chữ thường, tên hiển thị + tên hiển thị cũ + các cách ghi gốc + bản bỏ dấu, nối " | ").
- **Hãng**: làm sạch từng cách ghi gốc (nhãn `lay` = hãng sản xuất, `chu_so_huu` chỉ khi không có hãng sản xuất, `bo` = nước/số giấy phép); chọn đại diện **đúng cách của luật cũ** (chuỗi làm sạch phổ biến nhất, hòa thì ngắn hơn); ghi đè tay vẫn thắng. Ô nhiều hãng (danh sách đánh số hoặc cờ `manufacturer_nhieu_hang` ở ≥ 50% số dòng của key) → "Nhiều hãng: A, B", `la_nhieu_hang` = đúng; 242 key / 714 dòng. 4 key có cờ nhưng < 50% (vd Medtronic, 926 dòng) KHÔNG bị đánh dấu.
- **Model**: bỏ nhãn, ký tự đầu dòng, nháy bao ngoài; gộp khoảng trắng; nhiều mã (đếm bằng đúng `identity_fixes.split_model_codes`) → mã đầu + " (+n mã)"; mô tả hoặc quá dài → cắt ranh giới từ; model chỉ có nhãn để trống.
- **Tên sản phẩm**: luật cũ + bỏ nhãn đầu tên + bỏ nháy bao ngoài (dấu inch sau số giữ) + cắt 100 ký tự ranh giới từ + NFC (sau khi chọn đại diện). Chưa có tên nào bắt đầu bằng nhãn trong dữ liệu hiện tại (luật chỉ có test tự tạo). Viết hoa toàn bộ: chỉ đo (483 tên), không áp.
- **Tên dùng để phân loại loại hàng không đổi**: là đầu ra của luật cũ (`display_names.product_display_names`); tên hiển thị đã cắt sẽ đổi loại hàng của 53 sản phẩm nếu dùng để phân loại. Reconcile kiểm số ca lệch bằng 0.
- Giới hạn: cắt 100 ký tự làm 707 tên mất token định danh cuối (còn ở `ten_thiet_bi`, `ten_tim_kiem_gold`); hàm đếm mã của cờ `model_nhieu_ma` tách cả dấu phẩy trong ngoặc; 42 hãng còn tên là mã cụt; hãng và model viết hoa không đổi.

## Bảng quyết định theo nội dung và luật chung pha 2 (24/11) **[verified code + Silver chạy lại + 356 test; Gold đầy đủ chưa nạp lại]**

- **`config/review_decisions.csv`** (411 dòng; cột `loai, gia_tri_a, gia_tri_b, quyet_dinh, ly_do, bang_chung, nguoi_duyet, ngay`): mọi quyết định duyệt khóa theo NỘI DUNG, không theo rank hay số dòng. Loại: `alias_cap`, `alias_cau_noi`, `alias_cum`, `alias_don`, `ten_tran`, `hs_ngoai_le_n09`, `hs_ngoai_le_n01`, `tinh_ghi_de`. Code chỉ đọc bảng (`src/equipment_normalization/review_decisions.py`); thêm hoặc sửa quyết định là sửa một dòng, kèm lý do và người duyệt. Quyết định cũ ghi "Phú Thanh (duyệt 25/10, 15/11)"; quyết định pha 2 ghi "Phú Thanh (duyệt 24/11, theo nhãn AI)".
- **Luật chung 24/11 (Silver run `20261123_231420_184449`)**: (2) token CUỐI của key cách một token pháp nhân Latin dài ≥ 6 ký tự (`corporation`, `company`, `limited`, `private`) không quá 1 sửa thì bị cắt (75/75 key kiểm thử, 0 key ngoài 75; `legal_entity_typo` trong `identity_rules.json`); (3) `SE`, `SAE` là token pháp nhân Latin, và 32 alias viết tắt trong ngoặc (nhãn D của M5; dòng S, ? không gộp); (4) `mua tại` có cờ riêng; (6) `chi tiết theo`, `theo biểu`, alias `erba lachemma` → `erba lachema`. Ba luật chỉ đo (model trùng/chứa tên hãng, model chỉ là quy cách, key hãng chứa `tkhq số`): `reports/rules_phase2/de_xuat_model.csv`, KHÔNG áp.
- **Kết quả**: identified 64,9687% → 64,9383% (−313 dòng), `comparison_key` 212.088 → 211.876; 1.158 dòng khác về `manufacturer_key`/`model_status`/`comparison_key`, mọi dòng quy được về các mục trên (`reports/rules_phase2/REPORT.md`).
- **Báo cáo quyết định lỗi thời**: mỗi lượt Silver ghi `reports/silver/stale_decisions/stale_decisions_<run>.csv` (chỉ đọc, không chặn lượt chạy); lượt 24/11 có 33 dòng (28 alias hết dòng, 5 cặp không còn key).

## Kiểm kê luật 23/11 **[proposed; pha 2 đã làm 24/11, xem mục ngay trên]**

Kiểm kê chỉ đọc (không sửa config, code, Silver, Gold) trên Silver run `20261123_125221_299319`: 46 mục gom theo nhóm cấu hình, xếp vào 4 loại: `tu_dien` 25, `tong_quat` 7, `quyet_dinh_duyet` 3, `va` 11 (phân loại là nhận định của trợ lý AI, chủ dự án chưa duyệt). 11 mục `va` đều thuộc diện đề xuất pha 2: override theo rank trong `union_find_aliases.py` (NO_MERGE, FORCE_MERGE rank 79 là ghi đè chết 0 dòng, BRIDGE_106, BRIDGE_ROCHE), `MANUAL_ALIASES`, 136 alias v1.5 khóa theo rank (7 không còn dòng), 3 alias gõ tay, `DUYET_GHI_DE` mã 411, ngoại lệ HS n01/n09, chữ `İ`, tập cố định tên trần. Mô phỏng M1 (quyết định theo nội dung) trùng 115/115 cụm; M2 (tên riêng) đồng thuận 89,6% và M3 (tên trần theo cấu trúc) không đạt nên không đề xuất. Chi tiết, số đo và đề xuất: [`reports/rules_audit_v1/REPORT.md`](../reports/rules_audit_v1/REPORT.md). Chưa áp dụng gì vào luật.

## Hạn chế đã biết (chốt 29/11/2026, KHÔNG làm trước code freeze 13/12; đưa vào báo cáo cuối kỳ)

Chủ dự án chốt 29/11: từ nay đến 13/12 không thêm tính năng mới (`docs/project_context.md`, bảng Quyết định). Các mục dưới đây là hạn chế đã biết, ghi để báo cáo trung thực. Số "tác động đã đo" lấy từ báo cáo có sẵn (đường dẫn kèm theo); ghi "chưa đo" khi chưa có số. Kế hoạch tổng: `docs/progress.md` mục "Kế hoạch đến code freeze 13/12".

| # | Hạn chế | Tác động đã đo | Cơ chế đề xuất cho sau này |
|---|---|---|---|
| 1 | **174 địa danh ứng viên làm key hãng chưa duyệt** | 174 key, 52.730 dòng; cột `duyet` trống 174/174; lẫn thương hiệu thật (`abbott`, `mindray`). `reports/silver_rerun_prep/dia_danh_ung_vien.csv`, `reports/silver_rerun_prep/REPORT.md` | Duyệt tay từng key, đưa phần đúng vào luật địa danh trong config |
| 2 | **Ba luật chỉ đo, chưa áp** | (a) model trùng/chứa tên hãng: trùng cả key 369 giá trị / 1.023 dòng, trùng một token 87 / 297, chứa cả key 838 / 1.662; (b) model chỉ là quy cách (số ≤ 4 chữ số + đơn vị): 315 giá trị / 1.065 dòng, mẫu có `24g`, `21l` là cỡ kim, luật phải chỉnh nếu áp; (c) key hãng chứa `tkhq số <số>`: 9 giá trị / 11 dòng. `reports/rules_phase2/de_xuat_model.csv` (mẫu 20/luật), `reports/rules_phase2/REPORT.md` | Chỉnh luật (b) loại cỡ kim, kiểm mẫu rồi mới áp |
| 3 | **28 alias không còn dòng dùng; giá trị mới bị cụm tham chiếu bắt chưa soát** | Báo cáo lỗi thời 24/11: 33 dòng (28 alias hết dòng, 5 cặp không còn key), `reports/silver/stale_decisions/stale_decisions_20261123_231420_184449.csv`. Cụm tham chiếu bắt thêm 107 giá trị (502 dòng, 458 dòng identified), cột `duyet` trống; có thể bắt nhầm, nhất là model dạng danh sách mã và "chi tiết theo". `reports/rules_phase2/reference_new_values.csv`, `reference_new_summary.json` | Soát `reference_new_values.csv`; xóa alias hết dòng sau khi chủ dự án xác nhận (không tự xóa) |
| 4 | **Tên hiển thị: 65 tên mất token định danh; 265 tên đổi nghĩa** | 65 tên / 506 dòng, cột duyệt trống (`reports/loai_hang_v1/display_name_token_mat.csv`). 265 tên / 3.142 dòng: Claude chấm 242 D, 15 S (108 dòng), 8 "?"; phần lớn ca S do key gộp nhiều sản phẩm (`reports/loai_hang_v1/display_name_review_claude.csv`, nhãn AI chưa duyệt) | Duyệt hai file; ca S do key gộp xử lý ở luật định danh, không ở tên hiển thị |
| 5a | **Loại hàng: độ phủ thấp** | Khoảng 18% dòng identified: **v7 17,85%, v6 17,98%** (đo lại 06/12 trên Silver run `20261206_022532_261903`, 675.570 dòng identified; v6 là luật trong Gold 06/12; số 18,07% của v6 và 17,41% của v5 đo trên Silver cũ `20261123_231420_184449`). `reports/loai_hang_v1/REPORT_v7.md`, `REPORT_v6.md`. Phần còn lại không có loại hàng, Power BI chỉ tra được bằng ô tìm theo tên | Thêm họ và trục theo tần suất, sau code freeze |
| 5b | **Thuốc thử hệ máy đóng/mở chưa tách** | Gold 29/11 có 13 cặp (loại hàng, đơn vị gốc) mang cờ `khoang_gia_chua_dong_nhat` (`reports/gold_load/reconcile_20261129_213709.json`); cờ chỉ cảnh báo, không tách giá | Thêm trục hệ máy cho thuốc thử |
| 5c | **Mặc định `SH.vai_tro = THUOC_THU`, `SH.loai_mau = HUYET_THANH` giữ theo quy ước nghiệp vụ** dù không đạt phép kiểm đồng nhất giá (quyết định 29/11) | THUOC_THU 35% và HUYET_THANH 41% so với 75% cần; tắt hai mặc định làm độ phủ 17,36% → 12,10% (vượt ngưỡng dừng 3 điểm). Phép kiểm đo giá có đều không, không đo mặc định có đúng không. `reports/loai_hang_v1/REPORT_v4.md` | Giữ; ghi rõ trong báo cáo |
| 5d | **Đơn vị đóng gói không rõ quy cách chỉ gắn cờ** | 203 cặp mang cờ `don_vi_dong_goi` trong Gold 29/11 (`reconcile_20261129_213709.json`); không quy đổi sang đơn vị đo | Cần quy cách trong tên hoặc `cauHinh`; chưa có cơ chế |
| 5e | **Danh sách nhiều chất theo cấu trúc (v6) còn gán oan** | Tôi xem 45 sản phẩm ngẫu nhiên: khoảng 2–3 đáng ngờ; trong 64 ca đổi loại khoảng 6 đáng ngờ (nhãn AI, chưa duyệt). `reports/loai_hang_v1/REPORT_v6.md` mục 2.1, `v6_da_thong_so_moi.csv` | Thêm từ vào `config/loai_hang_muc_khong_phai_chat.csv` theo kết quả duyệt |
| 5f | **Loại hàng v7: luật lệch giá có thể loại oan, engine chỉ xét tên, từ chung bỏ qua `inox`/`nhựa`** (06/12) | Luật 1 loại 161 sản phẩm / 1.174 dòng ở 41 loại hàng; mẫu 20 sản phẩm bị loại chờ chủ dự án chấm (`v7_lech_gia_sample.csv`), có thể loại oan sản phẩm đắt thật vì đóng gói. Luật "gỗ" làm 50 sản phẩm / 84 dòng mất loại hàng, trong đó 5 sản phẩm / 10 dòng là gỗ thật vì chỉ ghi "gỗ" ở model. Test luật 2 không bắt được thuộc tính nằm trong danh sách từ chung (ngưỡng 5 họ là quy ước). `reports/loai_hang_v1/REPORT_v7.md` | Chủ dự án chấm mẫu; cân nhắc xét thêm model sau code freeze |
| 6 | **Nhóm nước sản xuất chỉ để tham khảo**, không phải phân nhóm theo TT 57/2025 | Thống kê `v_gia_theo_nhom_nuoc` (1.094 dòng thống kê ở Gold 29/11); nhóm "Chưa xác định" là dòng không có nước, không phải vùng | Đối chiếu bảng phân nhóm của TT 57/2025 nếu cần |
| 7 | **Vận hành**: Task Scheduler chỉ chạy khi người dùng đăng nhập Windows; checkpoint crawler lưu đường dẫn tuyệt đối | Chưa có lượt nào do lịch tự kích hoạt (6/12 là lượt đầu); chuyển thư mục repo thì crawl dừng vì đường dẫn không khớp (`docs/gold_setup.md` mục 3c) | Chạy dưới tài khoản dịch vụ; lưu đường dẫn tương đối |
| 8 | **Nhãn đúng/sai các mẫu soát: một phần do chủ dự án duyệt, phần lớn mẫu loại hàng do AI chấm** | Xem bảng "Trạng thái duyệt các mẫu soát" ngay dưới (đã kiểm từng mục bằng file, 29/11). Mẫu v6 và `v6_da_thong_so_moi.csv` đang chờ duyệt (kế hoạch 2–6/12) | Cột duyệt có tên người duyệt trước 13/12 |
| 9 | **Công cụ rà báo giá `reports/tra_danh_muc/` đã bỏ khỏi phạm vi (29/11)**, không nằm trong sản phẩm | Không có (không làm) | Không làm |

### Trạng thái duyệt các mẫu soát (kiểm bằng file 29/11/2026; "chủ dự án" = Phú Thanh)

**ĐÃ có người duyệt**

| Mẫu | Kết quả | Ai duyệt và cách duyệt (bằng chứng) |
|---|---|---|
| Mẫu loại hàng **v1** (60 cặp, bản nháp 126 luật), `reports/loai_hang_v1/sample_to_review.csv` | 57/60 = 95,0% (Wilson 86,3–98,3%) | Chủ dự án chấm trực tiếp: file có 50 ô `D` và 10 ô `?`. 10 ô `?` do trợ lý AI giải (7 đúng, 3 sai), chủ dự án duyệt 23/11; nhãn đó là nhãn của trợ lý được chủ dự án xác nhận, không phải nhãn độc lập. `reports/loai_hang_v1/accuracy_result.md`. (Lưu ý: "57/60 = 95,0%" của tầng 4 `hang_dung` trong `docs/report_facts.md` là một con số khác, trùng ngẫu nhiên) |
| Mẫu độ chính xác định danh **v2** (100 dòng), `reports/accuracy_sample_identity_v2/sample_reviewed.csv` | A 40/40; B_nhom 40/40; B_tay 15 Đ / 3 S / 2 ?; B gộp ước lượng theo quần thể **98,8%** (Wilson 94,2–100%, gần đúng). File: 95 Đ, 3 S, 2 ? | Chủ dự án chấm cả 100 dòng; 7 dòng có ghi chú "Claude:" do trợ lý chấm bổ sung và chủ dự án đã duyệt; 2 dòng `?` còn lại không vào mẫu số. `reports/accuracy_sample_identity_v2/accuracy_result.md` |
| Mẫu tầng 4 (150 dòng, run `20261031_112520_812384`), `reports/accuracy_sample_v1/sample_to_review.csv` | Hãng đúng 57/60 = 95,0% ở tầng A; chi tiết `docs/report_facts.md` | Cột `nguon_danh_gia` = `claude+user` ở 150/150 dòng: AI điền trước, chủ dự án soát lại toàn bộ (31/10) (`docs/progress.md`, `docs/report_facts.md`) |
| 228 cặp alias hãng, `reports/identity_profile/alias_candidates_reviewed_v1.csv` | Cột `accepted`: 183 bắt đầu bằng `t` (179 đúng `t`, 4 kèm ghi chú), 20 `f`, 24 `check...`, 1 `chưa biết` (228/228 có giá trị) | Chủ dự án (xem mục "Kết quả duyệt 228 cặp" ở trên). Ghi chú: 29 dòng không phải `t`/`f` đơn thuần (24 `check...`, 1 `chưa biết`, 4 `t` kèm ghi chú); cách xử lý đã nêu ở mục "Kết quả duyệt 228 cặp", tôi chưa kiểm lại từng dòng |
| 115 cụm alias (suy ra từ 228 cặp) | 115/115 tái tạo đúng | Chủ dự án soát và xác nhận đúng (25/10), kể cả 45 cụm gắn cờ (`docs/progress.md`, `docs/learning.md`) |
| 363 cụm `merge_review_v3.csv` (`reports/identity_fix_sim/v3/`) | `verdict`: 326 `dong_y`, 27 `loai_ten`, 10 `tach` (363/363 có giá trị) | Cột `nguon_verdict`: 325 dòng `duyet_theo_nhom_15_11` (duyệt theo nhóm, không từng cụm); 19 dòng `theo_goi_y_Phu_xac_nhan_15_11` (theo gợi ý của AI, chủ dự án xác nhận); 19 dòng `Phu_ghi_chu_xac_nhan_15_11` (chủ dự án ghi chú). Đã duyệt, nhưng 325 cụm chỉ duyệt theo nhóm |

**Nhãn AI, CHƯA được chủ dự án duyệt từng ca** (cột `nguoi_cham` = "Claude (AI, chưa duyệt)" ở các file `_claude`)

| Mẫu | Ghi chú |
|---|---|
| Mẫu loại hàng **v7** (`sample_to_review_v7.csv`, 30 cặp) và **mẫu 20 sản phẩm bị luật lệch giá loại** (`v7_lech_gia_sample.csv`) | Cột nhãn trống, chưa ai chấm (06/12) |
| Mẫu loại hàng **v2, v3, v4, v5, v6** (`reports/loai_hang_v1/sample_to_review_v2_claude.csv` ... `sample_to_review_v6_claude.csv`) | v3 82,1%; v4 26 D / 4 S = 86,7%; v5 25 D / 5 S = 83,3%; v6 27 D / 2 S / 1 ? = 27/29 = 93,1% (Wilson 78,0–98,1%). Chủ dự án chốt DÙNG nhãn v5 làm đầu vào v6, đó không phải là duyệt từng ca |
| `rot_dau_danh_tu_sample_claude.csv` (20 mẫu bị loại oan), `v4_dung_sai_claude.csv` (51 ca), `dau_danh_tu_review_claude.csv` (88), `vai_tro_ung_vien_review_claude.csv` (65), `de_xuat_truc_v3_claude.csv` (19), `review_queue_claude.csv` (22) | Nhãn AI. Ghi chú trong `config/loai_hang_dau_danh_tu.csv` nói một số dòng "chủ dự án duyệt 24/11 (nhãn AI)": đó là chủ dự án chấp nhận dùng, nhãn gốc vẫn là của AI |
| Nhãn tên hiển thị: `display_name_review_claude.csv` (265 tên; 242 D, 15 S, 8 ?) | AI. `display_name_token_mat.csv` (65 tên): cột duyệt trống, chưa chấm |
| `reports/loai_hang_v1/v6_da_thong_so_moi.csv` (625 sản phẩm mới sang đa thông số) | Cột nhãn trống, chưa ai chấm; tôi chỉ xem 45 dòng ngẫu nhiên (xem hạn chế 5e) |
| **M4** (`reports/rules_audit_v1/M4_candidates_claude.csv`, 75 key, 75 D) và **M5** (`M5_candidates_claude.csv`, 44 cặp: 35 D, 6 S, 3 ?) | Nhãn AI. **Đã áp** vào Silver 24/11 theo quyết định của chủ dự án dùng nhãn này (luật chung token cuối cắt pháp nhân; 32 alias `alias_don` của M5 nhãn D; xem mục "Luật chung 24/11" và `docs/learning.md` mục 5.17). Tức là có luật đang chạy trong sản phẩm dựa trên nhãn AI chưa duyệt từng ca |
