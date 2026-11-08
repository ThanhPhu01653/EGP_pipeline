# Khảo sát tối ưu units_rules.json / origin_rules.json (chỉ đọc) — rules_tuning_v1

Nguồn: Silver run `20261026_001547_109203` (1.001.706 dòng, 183 file). Script: `survey.py` (cùng thư mục; `PYTHONPATH=src .venv-docker/bin/python reports/rules_tuning_v1/survey.py`). Không sửa config, code, dữ liệu (kiểm tra: không có file nào trong `config/`, `src/`, `data/silver` mới hơn output khảo sát).
Số liệu chi tiết: các file `A*.csv`, `B*.csv`, `summary.json`.

Quy ước:
- **Cứu được (cận trên)** = số dòng có `manufacturer_status = accepted` và `model_status = present` — sẽ lên `identity_tier = identified` NẾU đơn vị chuẩn hóa được. Đây là trần lý thuyết, không phải dự báo.
- Đơn vị nhóm theo cột `unit` (đã clean, đầu vào của `units.py`); xuất xứ nhóm theo `origin_raw` (đầu vào của `origins.py`).
- Đây là quan sát và gợi ý; chưa có đề xuất nào được áp dụng.

## A. Đơn vị

Bức tranh chung: 14.627 dòng accepted×present chưa lên identified vì đơn vị = unmapped 13.184 + needs_review 952 + missing 409 + invalid 52 + auto_corrected 30. Trần tuyệt đối nếu cứu hết: identified 641.278 → 655.905 (+14.627 dòng, +2,28% so với số identified hiện tại, 1,46% tổng dòng).

### A1. unmapped (21.043 dòng, 4.656 giá trị; cứu được tối đa 13.184 dòng)
- Top 100 giá trị = 7.779 dòng (37,0%), cứu được 5.216 dòng (39,6% của 13.184). Đuôi dài: 4.556 giá trị còn lại = 13.264 dòng.
- Theo dạng (toàn bộ unmapped): có chữ số 9.178 dòng / 3.309 giá trị (cứu 4.952); ghép bằng `/` không có số 6.474 / 811 (cứu 4.605); còn lại 5.391 / 536 (cứu 3.627).
- Top 10 (`A1_unit_unmapped_top100.csv`): `tép/sợi` 385 (cứu 241), `khay` 286 (202), `ht` 279 (215), `sợi/tép` 246 (212), `µl` 236 (175), `chai 500ml` 233 (138), `bộ/cái` 153 (88), `l` 151 (125), `disc` 148 (87), `mg` 146 (135).
- Nhóm quan sát trong top 100: (a) ghép hai đơn vị bằng `/` hoặc khoảng trắng (tép/sợi, bộ/cái, cái/cây, chiếc/cái, hộp/lọ...); (b) viết tắt/ký hiệu đơn vị đo (`l`, `µl`, `mg`, `m2`, `m3`, `tấn`); (c) đơn vị đếm chưa có trong accepted (khay, panel, mẫu, cột, tip, set, cốc, trụ, cóng, bao, quyển, lô, cassette, phim, xylanh...); (d) lỗi gõ (`hôp`, `qủa`, `tub`); (e) có quy cách (`chai 500ml`, `can 5 lít`, `lọ 10ml`).

### A2. needs_review (1.641 dòng, đúng 9 giá trị = toàn bộ `review_units`; cứu được 952)

| Giá trị | Dòng | Cứu được | 3 tên thiết bị mẫu (rút gọn) |
|---|---|---|---|
| chai/lọ | 290 | 200 | dung dịch rửa kim máy huyết học; dung dịch ly giải bạch cầu; dung dịch rửa máy điện giải |
| hộp (bộ) | 255 | 0 | bộ hiệu chuẩn xét nghiệm anti-tg / ca 125 / ca 72-4 |
| vĩ | 246 | 206 | trâm điều trị tủy răng; kim châm cứu các loại; trâm gai |
| cái/bộ | 206 | 164 | kim cánh bướm các số; bóng nong mạch vành áp lực cao/thường |
| con | 171 | 106 | sò đánh bóng (29), sò đánh bóng răng, con sò đánh bóng |
| lá | 163 | 144 | chỉ catgut chromic số 2; chỉ nylon số 5/0; chỉ catgut chromic số 1 |
| hàm | 158 | 88 | hàm khung titan; hàm duy trì hawley; hàm thanh |
| răng | 134 | 34 | răng toàn sứ trên implant; sứ kim loại / sứ titan trên implant |
| cai | 18 | 10 | đầu côn vàng; ống lấy mẫu 2.5 ml; catheter hút huyết khối |

Không có giá trị needs_review nào ngoài `review_units`. Chi tiết 3 tên thiết bị theo số dòng: `A2_unit_needs_review_top30.csv`, `A2_review_units_all.csv`.

### A3. Packaging: unit có chữ số nhưng `packaging_status` ≠ parsed
- 7.072 dòng / 2.925 giá trị. Toàn bộ thuộc `unit_status` unmapped (6.967) hoặc invalid (105, giá trị `0`); `packaging_status` = not_parsed 6.967, skipped_unit_status 105. Không có accepted/mapped nào ở nhóm này (các giá trị parsed chỉ 2.359 dòng).
- Phân loại chính (ưu tiên: không có package > package lạ > nhiều số > content_unit lạ > chỉ khác dạng ngoặc), `A3_packaging_category_totals.csv`:

| Dạng | Giá trị | Dòng |
|---|---|---|
| package lạ (ngoài chai/lọ/can/hộp/túi/gói) | 935 | 2.047 |
| nhiều số / dạng nhân (hộp 4 x 1 ml, 2 x 50 test) | 868 | 1.832 |
| content_unit lạ | 559 | 1.661 |
| không có package (100m, 5ml, 200mg/lọ, `0`) | 425 | 1.201 |
| chỉ khác ở dạng ngoặc (package + content_unit hợp lệ nhưng nằm trong ngoặc) | 108 | 260 |
| khác | 30 | 71 |

- Nhãn đa trị (một giá trị có thể thuộc nhiều dạng): có ngoặc 2.495 dòng; content_unit lạ 3.493; nhiều số 2.665.
- Từ package lạ nhiều nhất (`A3_package_words_unknown_top30.csv`; có nhiễu do tiền tố lặp như "hộp (hộp 10 cái)"): bộ 285, m 194 (thực chất `m2`, `m3` là đơn vị diện tích/thể tích, không phải quy cách), hộp/lọ 128, thùng 107, bình 83, vỉ 48, kit 48, test 47, tube 39, ống 30.
- content_unit lạ nhiều nhất (`A3_content_units_unknown_top30.csv`): g 236, l 206, viên 94, "x 1,0 ml" 92, "x 1 ml" 91, gam 78, đĩa 77, chiếc 69, test/hộp 64, miếng 50, kg 44, tờ 41.
- Top 50 giá trị có phân loại từng dòng ở `A3_packaging_top50.csv`.

### A4. Alias có đích không nằm trong accepted_units
- 2/21 alias: `hộp/100 tests` → `hộp 100 test` (90 dòng mapped, 32 identified) và `hộp (100 test)` → `hộp 100 test` (58 dòng, 0 identified). Tổng 148 dòng; `hộp 100 test` là `unit_standard` duy nhất ngoài accepted_units. Vì `unit_status = mapped` nên các dòng này được tính "đã chuẩn hóa" cho identity, nhưng các dạng tương tự (`hộp/300 tests` 83, `hộp/300 test` 53, `hộp/100 test` 52) đang unmapped.

### A5. Đơn vị đồng nghĩa trong cùng (manufacturer_key, model_match_key)
- Dữ liệu: dòng identified có unit_price > 0: 200.033 nhóm (hãng, model); 29.120 nhóm có >= 2 `unit_standard`. Tỷ lệ = trung vị (giá trung vị đơn vị A / giá trung vị đơn vị B trong nhóm) rồi lấy trung vị qua các nhóm. Nhóm model chung (nhiều công ty cùng mã) không bị loại, nên tỷ lệ có nhiễu. Chỉ báo số (toàn bộ top 30 ở `A5_unit_pairs_top30.csv`):

| A | B | Nhóm | Trung vị tỷ lệ A/B | q25–q75 |
|---|---|---|---|---|
| hộp | ml | 6.035 | 50,51 | 9,75–309,43 |
| hộp | test | 4.111 | 100,00 | 56,80–300,00 |
| bộ | cái | 3.347 | 1,00 | 0,97–1,09 |
| chiếc | cái | 2.436 | 1,00 | 0,94–1,10 |
| lọ | ml | 2.203 | 4,89 | 2,00–15,90 |
| hộp | lọ | 1.975 | 2,97 | 1,00–6,00 |
| cái | hộp | 1.607 | 0,014 | 0,007–0,526 |
| sợi | tép | 1.190 | 1,00 | 0,94–1,08 |
| bộ | hộp | 1.067 | 0,93 | 0,49–1,00 |
| chai | ml | 1.049 | 500,00 | 166,67–931,51 |
| cái | máy | 908 | 1,00 | 0,90–1,08 |
| cái | miếng | 887 | 1,00 | 0,95–1,08 |
| cái | cây | 860 | 1,00 | 0,95–1,09 |
| lít | ml | 842 | 999,88 | 901,66–1.050,75 |
| chai | lít | 791 | 0,94 | 0,67–1,16 |
| cái | ống | 778 | 1,00 | 0,92–1,10 |
| cái | sợi | 727 | 1,00 | 0,96–1,07 |
| chai | lọ | 519 | 1,00 | 0,89–1,08 |
| bộ | chiếc | 359 | 1,00 | 0,91–1,14 |

Tỷ lệ ≈ 1 (q25–q75 hẹp): bộ~cái, chiếc~cái, sợi~tép, cái~máy, cái~miếng, cái~cây, cái~ống, cái~sợi, chai~lọ, bộ~chiếc. Tỷ lệ lệch rõ: hộp/ml, hộp/test, chai/ml, lít/ml (≈1.000, quan hệ quy đổi), can/lít (5,0), cái/hộp (0,014), cái/túi (0,028), cái/gói (0,24). Không kết luận thay chủ dự án.

## B. Xuất xứ

Phân bố trạng thái (run 26/10): accepted 588.571; mapped 73.724; auto_corrected 1.062; extracted_single 111.567; needs_review **184.461**; unmapped **16.647**; multiple_candidates **19.968**; scoped_origin 5.365; missing 341.

### B1. needs_review theo lý do (`B1_needs_review_by_reason.csv`)

| Lý do (suy từ `origin_reason`/logic `origins.py`) | Dòng | % needs_review |
|---|---|---|
| Có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán (`_simple_structure` từ chối) | 96.935 | 52,55% |
| Ngữ cảnh/mô tả cần kiểm tra — từ trong `review_terms` | 80.132 | 43,44% |
| `review_values` trong config (mã ngắn, khu vực, EU, Dominica...) | 5.934 | 3,22% |
| Điều kiện/phủ định/lựa chọn (`conditional_terms`) | 1.460 | 0,79% |

- **Từ `review_terms` (top 20; mỗi dòng đếm một lần cho mỗi từ; một dòng có thể chứa nhiều từ nên tổng theo từ 145.360 > 80.132)**: ký mã hiệu 39.222; hãng sản xuất 29.132; quy cách 14.223; tên thương mại 11.537; mã hàng 8.979; model 5.162; mã ref 4.732; thiết bị 4.535; mã sản phẩm 4.047; nước chủ sở hữu 3.940; nhà sản xuất 3.307; nước sx 2.693; công nghệ 2.676; hãng sx 2.645; tên hàng 2.341; hãng chủ sở hữu 1.609; vật tư 1.123; sản phẩm 837; chủ sở hữu 542; sử dụng 376. 5 giá trị mẫu mỗi từ kèm số dòng: `B1_review_terms_samples.csv`.
- Quan sát: (1) phần lớn các từ trên là **nhãn của chuỗi có cấu trúc** ("Ký mã hiệu: DI-HL; hãng sản xuất: Fujifilm; xuất xứ: Nhật Bản", "Hãng sản xuất: SpinReact S.A.U\n- Nước sản xuất: Tây Ban Nha"), trong đó có nhãn xuất xứ rõ ràng; (2) `thiết bị`, `vật tư`, `công nghệ`, `sản phẩm`, `sử dụng` thường nằm trong **tên công ty Việt Nam** ("Công ty TNHH Thiết bị Y tế Thái Minh/ Việt Nam" 105; "Công ty CP Vật Tư Y Tế Hồng Thiện Mỹ/ Việt Nam" 83) nên chuỗi dạng "tên công ty / Việt Nam" bị đưa vào review; (3) `mua tại` ("Mua tại Việt Nam", "Hàng thông dụng mua tại Việt Nam") ≥ 141 dòng (chỉ tính 2 giá trị đứng đầu).
- `review_values` theo lý do (`B1_review_values_config_reasons.csv`): mã ngắn chưa xác minh 2.567 (vn/us/de/cn); tên khu vực 1.898 (châu âu, châu á, đông nam á); EU 456; Dominica 244 + 136; không dấu/mã 225; đa quốc gia 217...
- `conditional_terms` (`B1_conditional_terms_top20.csv`): không 781, hoặc 594, tương đương 55, tùy 37, có thể 36.

### B2. needs_review có đúng MỘT ứng viên quốc gia
- **181.798 / 184.461 dòng (98,56%)**, 143.324 giá trị khác nhau. Theo lý do: cấu trúc chưa đơn giản 96.935; review_terms 80.132; review_values 3.479; conditional 1.252. (Trần của "cứu được"; không phải dự báo độ chính xác.)
- Top 50 giá trị chỉ chiếm 3.488 dòng (1,9%) — đuôi rất dài, danh sách giá trị không đủ để xử lý; cần quy tắc theo cấu trúc. Top 5: "Đức, G7" 410; "Nhà sản xuất: Roche Diagnostics GmbH, Đức; Hãng chủ sở hữu: ... Đức" 175; "- Nhà sản xuất: Roche Diagnostics GmbH, Đức\r\n- Hãng chủ sở hữu:..." 127; "Công ty TNHH Thiết bị Y tế Thái Minh/ Việt Nam" 105; "Hãng sản xuất/Xuất xứ: Biolabo S.A.S./Pháp" 104. Danh sách đủ ở `B2_needs_review_single_candidate_top50.csv`.
- Nhóm "cấu trúc chưa đơn giản" tiêu biểu: nước + nhóm "G7" ("Đức, G7" 410, "Đức - G7" 99, "CHLB Đức, G7" 88); nước + mã sản phẩm ("Randox/Anh, RQ9140" 54); "hãng/nước sản xuất: ... /Pháp"; "(PRC - People's Republic of China)".
- Nhóm `review_values` một ứng viên: "Thổ Nhĩ Kỳ; Châu Âu" 83, "Đức, Châu Âu" 81, "Thái Lan/ Châu Á" 71, "Mỹ/EU" 56, "Cộng hòa Dominica" 63 — một nước kèm tên khu vực.

### B3. unmapped (16.647 dòng, 6.499 giá trị) — top 50 = 3.859 dòng
Phần lớn không chứa tên nước (`B3_unmapped_top50.csv`): trỏ hồ sơ/tài liệu ("Chi tiết tại bảng phạm vi cung cấp" 343; "Theo file thông số kỹ thuật đính kèm" 148; "Chi tiết tại các tài liệu kèm theo E-HSDT" 94; "Tham chiếu bảng chào giá" 83); ký tự rỗng ("-" 231; "0" 65); chỉ có tên hãng/thương hiệu (Cell Marque Corporation 162, Merck 152, Roche Diagnostics GmbH 144, Oxoid Limited 126, Sysmex 110, Mindray 94, Siemens...); "G20" 134; "MPV" 62, "Tanaphar" 49; "Nhiều xuất xứ, tùy từng lô" 77. Cần nguồn ngoài (ánh xạ hãng → nước) mới cứu được; không giải quyết bằng alias tên nước.

### B4. multiple_candidates (19.968 dòng, 12.562 giá trị) — top 30 = 2.002 dòng
- Top 5: "Đài Loan (Trung Quốc)" 208; "Hoa Kỳ/ Costa Rica" 141; "Mỹ/ Malaysia" 132; "Nhật Bản; Việt Nam" 124; "Nhật Bản/ Việt Nam" 105 (`B4_multiple_candidates_top30.csv`).
- Đếm riêng (`B4_taiwan_hongkong_china_counts.csv`): **đài loan + trung quốc**: 621 dòng chứa cả hai, trong đó đúng hai nước 508; **hồng kông + trung quốc**: 2 dòng chứa cả hai, đúng hai nước 1.
- Quan sát: nhiều giá trị dạng "X (Y)" với Y trong ngoặc là cách ghi bổ sung ("Đài Loan (Trung Quốc)", "Cộng hòa Séc (Đức)" 75); dạng "nước sản xuất / nước chủ sở hữu" ("Beckman Coulter Ireland Inc., Ai-len sản xuất cho Beckman Coulter, Inc., Mỹ" 65).

### B5. Chuỗi tiếng Anh/không dấu giống tên nước chưa có trong tên chuẩn/alias (unmapped + needs_review)
- Danh sách tên nước tiếng Anh tham chiếu là **bảng viết tay trong `survey.py`** (không phải config); chỉ khớp theo cụm nguyên từ. Dạng không dấu <= 3 ký tự (y, bi, sip, uc, ao, my, lao) tách riêng vì trùng từ thường ("Y" trong "Y tế" cho 8.837 dòng nhiễu) — `B5_short_unaccented_forms_ambiguous.csv`.
- Kết quả (`B5_country_like_not_in_aliases_top30.csv`): chỉ 16 chuỗi, tổng ≈ 166 dòng (có thể đếm trùng): monaco 83 (74 needs_review; một phần là "Acme-Monaco Corp."), "ch sec" 39, barbados 10, greece 7, holland 6 (chủ yếu "MRC Holland - Hà Lan" — tên công ty), bosnia 5, russia 3, czechia 2, south africa 2, montenegro 2, panama 2 (một phần là tên công ty), nhat ban 1... Kết luận: thiếu alias tiếng Anh/không dấu không phải nguồn mất dòng đáng kể ở hai nhóm này.

## Ước tính tối đa số dòng có thể cứu

| Nhóm | Dòng hiện tại | Trần cứu được | Ghi chú |
|---|---|---|---|
| Đơn vị unmapped → identified | 21.043 | 13.184 | top 100 giá trị: 5.216 |
| Đơn vị needs_review → identified | 1.641 | 952 | `hộp (bộ)` 255 dòng cứu 0 |
| Đơn vị missing/invalid/auto_corrected | 626 | 491 (409+52+30) | ngoài phạm vi khảo sát này |
| Alias đích ngoài accepted (`hộp 100 test`) | 148 | 32 identified | đã được tính "đã chuẩn hóa" |
| Xuất xứ needs_review có đúng 1 ứng viên | 184.461 | 181.798 | trần lý thuyết; đuôi dài (143.324 giá trị) |
| — trong đó `review_terms` | 80.132 | 80.132 | đều 1 ứng viên |
| — trong đó cấu trúc chưa đơn giản | 96.935 | 96.935 | đều 1 ứng viên |
| Xuất xứ unmapped | 16.647 | ≈166 theo alias tên nước (B5) | phần còn lại cần nguồn ngoài hoặc không có nước |
| Xuất xứ multiple_candidates | 19.968 | — | không tự chọn một nước; đài loan+trung quốc 621 |

Cứu xuất xứ không đổi `identity_tier` (xuất xứ không vào `comparison_key`); chỉ đổi độ phủ xuất xứ (hiện 77,3604%).

## Gợi ý để duyệt (chưa áp dụng)

1. `review_units`: `cai` (18) và `vĩ` (246) trông như lỗi gõ của `cái`/`vỉ` (đã có alias `viỉ → vỉ`); `con`, `lá`, `hàm`, `răng` trông như đơn vị đếm thật của nha khoa/chỉ phẫu thuật — quyết định theo tên thiết bị mẫu; `chai/lọ`, `cái/bộ`, `hộp (bộ)` là đơn vị ghép.
2. Đơn vị ghép bằng `/` (6.474 dòng): A5 cho thấy tỷ lệ giá ≈ 1 ở nhiều cặp (bộ~cái, sợi~tép, cái~cây, chai~lọ...) — cần quyết định chọn đơn vị chuẩn cho từng cặp hay giữ không chuẩn hóa.
3. Alias ký hiệu đo (`l`, `µl`, `mg`, `m2`, `m3`, `tấn`) và đơn vị đếm hay gặp chưa có (khay, panel, mẫu, cột, tip, set, cốc...) — chủ dự án chọn đưa vào accepted hay giữ unmapped.
4. `hộp 100 test`: thống nhất xử lý họ giá trị `hộp/N test(s)` (đang chỉ 2 alias cho N=100).
5. packaging: mở rộng `packaging_pattern` cần quyết định cho package (thùng, vỉ, kit, bình, ống), content_unit (g, l, viên, đĩa, chiếc, miếng, kg, tờ), dạng nhân "N x M ml" và dạng ngoặc.
6. Xuất xứ: cân nhắc (a) nhận diện nhãn "Xuất xứ:/Nước sản xuất:" trước khi áp `review_terms` (80.132 dòng); (b) chuỗi "tên công ty / Việt Nam" chứa từ thiết bị/vật tư/công nghệ; (c) hậu tố "G7"/mã sản phẩm sau nước; (d) nước + khu vực (Châu Âu/Châu Á) 3.479 dòng một ứng viên; (e) "X (Y)" như "Đài Loan (Trung Quốc)" — đang multiple_candidates; (f) mã ngắn vn/us/de/cn 2.567 dòng. Mỗi mục cần mẫu độ chính xác trước khi áp.
7. Cần mẫu độ chính xác (tầng 4) trước khi mở rộng bất kỳ quy tắc nào: các con số "cứu được" chỉ là cận trên.

## Hạn chế của khảo sát
- "Cứu được" không kiểm chứng đúng/sai nghiệp vụ.
- A5 không loại model chung nhiều hãng; tỷ lệ là chỉ báo, không phải bằng chứng đồng nghĩa.
- Danh sách tiếng Anh ở B5 viết tay, không đầy đủ; dạng ngắn không dấu bị loại khỏi top 30.
- Phân loại packaging ở A3 do script tự suy (regex), không dùng `units.py`; nhiễu ở các giá trị có tiền tố lặp hoặc ngoặc lồng.
