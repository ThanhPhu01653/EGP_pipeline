# Mô phỏng quy tắc đơn vị (Phần A) và xuất xứ (Phần B) — chỉ đọc

Nguồn: Silver run `20261026_001547_109203` (1.001.706 dòng). Scripts: `units_sim.py`, `origins_sim.py` (cùng thư mục, seed 20261026). Mọi thay đổi chỉ áp lên **bản sao trong bộ nhớ** (vá biến toàn cục của module trong tiến trình khảo sát; O4 dùng file config tạm `origin_rules_O4_tmp.json` trong thư mục này). Không sửa `config/`, `src/`, `data/`.
Lưu ý kiểm chứng: mtime của `config/units_rules.json` là 25/10 18:01 UTC (sau output khảo sát trước, không do script này; script không ghi config). Nội dung vẫn là 21 alias / 9 review_units / 46 accepted_units / cùng packaging_pattern, và mô phỏng nền tái tạo đúng Silver (0 dòng lệch).

## Phần A — Đơn vị

**Kiểm tra nền**: chạy lại `units.normalize_unit_fields` cho 4.745 giá trị `unit` khác nhau với config hiện tại → khớp 100% `unit_status`/`unit_standard`/`packaging_status` của Silver (0 dòng lệch); identified = 641.278; comparison_key = 239.418 (đúng số Silver).
Định nghĩa: identified (mô phỏng) = hãng accepted + model present + đơn vị đã chuẩn hóa; comparison_key sau = (hãng, model, **đơn vị so sánh**). Chi tiết số: `A_scenarios_summary.csv`; 10 dòng mẫu mỗi kịch bản: `A_scenarios_samples_10each.csv`.

### U1. Quy cách trong donViTinh — cách hiện tại xử lý (đọc `units.py`)
- `standardize_unit`: missing → invalid → needs_review → alias → accepted → auto_correct (chỉ token toàn chữ cái) → unmapped. Sau đó `normalize_unit_fields` gọi `parse_packaging(unit_standard hoặc unit)` với `PACKAGING_PATTERN.fullmatch`. **Packaging chỉ ghi thêm cột `package_*`, không đổi `unit_status`/`unit_standard`.**
- "hộp/100 tests" và "hộp (100 test)" hiện là alias → `hộp 100 test` (status `mapped`), nên packaging parsed trên giá trị đích. Dạng tương tự không có alias (ví dụ "hộp/300 tests", "chai 500ml") có `unit_status = unmapped` **nhưng packaging parsed**: **2.211 dòng** như vậy, trong đó **1.355 dòng** có hãng accepted + model present (top: chai 500ml 233, can 5 lít 143, lọ 10ml 86, hộp/300 tests 83, chai 1 lít 54, hộp/300 test 53, hộp/100 test 52, can 10 lít 48).
- Đo thêm: dòng identified mà packaging parsed hiện chỉ **32** (đều `hộp 100 test`). Vì identified hiện đòi `unit_status` accepted/mapped và mọi giá trị accepted không chứa số, `comparison_key` hiện **không gộp quy cách khác nhau của `donViTinh`** (chỉ 32 dòng có quy cách trong khóa). Quy cách nằm ở `cauHinh`/`brand` thì chưa đo ở đây.
- Mô phỏng: bỏ 2 alias; khi packaging parsed → `unit_standard = package`, `unit_status = package_parsed` (coi là đã chuẩn hóa), đơn vị so sánh = `<package> <amount> <content_unit chuẩn>` ("tests" → "test"); không quy cách → `unit_standard`.
- **Hệ quả cần biết**: U1 đứng riêng làm "hộp (100 test)" (58 dòng) mất parse, vì mẫu hiện tại không hỗ trợ ngoặc → U1 cần đi cùng U2 (ngoặc).

### U2. Mở rộng `packaging_pattern` (chỉ loại có >= 50 dòng; `A_U2_candidate_packages_and_contents.csv`)
- Hỗ trợ ngoặc: `package ( amount content )`.
- Package thêm: **bộ** 148, **bình** 65, **thùng** 64 (dòng unmapped dạng package+số+content chưa parsed).
- content_unit thêm: **g** 293, **l** 212 (→ `lít`), **viên** 121, **đĩa** 86, **gam** 78 (→ `g`), **chiếc** 72, **kg** 71, **lọ** 53, **miếng** 53.
- Loại vì < 50: vỉ 48, kit 37, tube 39, túi (đã có) 49 (không cần), tờ 46, cây 44, lit 31; không xử lý dạng nhiều số.
- Mẫu mới: `^(chai|lọ|can|hộp|túi|gói|bộ|bình|thùng)(\s*/\s*|\s*\(\s*|\s+)<số>\s*(ml|lít|tests?|cái|đôi|g|l|viên|đĩa|gam|chiếc|kg|lọ|miếng)(\))?$`.
- U2 đứng riêng chỉ đổi packaging (**1.282 dòng** thành parsed), không đổi `unit_status` → không đổi identified.

### Bảng kịch bản (so với nền: identified 641.278 = 64,0186%; 239.418 comparison_key)

| Kịch bản | Dòng đổi status/standard | Dòng lên identified | Identified mới (%) | comparison_key trước → sau |
|---|---|---|---|---|
| U1 (bỏ 2 alias + quy cách) | 2.359 (+58 dòng packaging mất parse) | 1.355 | 642.633 (64,1539%) | 239.418 → 240.552 (+1.134) |
| U2 riêng (chỉ pattern) | 0 (packaging +1.282) | 0 | 641.278 (64,0186%) | không đổi |
| U1+U2 | 3.641 | 2.045 | 643.323 (64,2227%) | → 241.150 (+1.732) |
| U3 (cai→cái, vĩ→vỉ; gỡ khỏi review) | 264 | 216 | 641.494 (64,0401%) | → 239.556 (+138) |
| U4 (đưa con/lá/hàm/răng vào accepted; gỡ khỏi review) | 626 | 372 | 641.650 (64,0557%) | → 239.721 (+303) |
| U5 (chiếc → cái, bỏ khỏi accepted) | 13.964 | 0 | 641.278 | → 236.977 (−2.441) |
| **Tổng hợp U1+U2+U3+U5** | 17.869 | **2.261** | **643.539 (64,2443%)** | → **238.846 (−572)** |

Ghi chú: U3 cần gỡ "cai", "vĩ" khỏi `review_units` vì bước review chạy trước alias; U4 cũng gỡ 4 giá trị khỏi review (vì review chạy trước accepted). Số "comparison_key tăng" ở U1–U4 là các key mới của dòng mới lên identified. U5 gộp 13.964 dòng `chiếc` (status accepted → mapped; không thêm dòng identified). Trong tổng hợp, 13.964 dòng đổi status chủ yếu là nhãn accepted → mapped của `chiếc`; số dòng thật sự lên identified là 2.261.

### 10 dòng mẫu đổi trạng thái (unit_raw → kết quả mới; đủ 10/kịch bản ở CSV)
- U1: `Can 10 Lít` unmapped → package_parsed/can, so sánh `can 10 lít`; `Hộp/25 Test` → `hộp 25 test`; `Hộp / 100 tests` → `hộp 100 test`; `chai /1000ml` → `chai 1000 ml`; `Hộp 1000 cái` → `hộp 1000 cái`.
- U1+U2: `Hộp (24 test)` → `hộp 24 test`; `Chai (750ml)` → `chai 750 ml`; `chai/4L` → `chai 4 lít`; `Bình 175 Lít` → `bình 175 lít`; `Túi/2 kg` → `túi 2 kg`.
- U3: `Cai` (18) needs_review → mapped/cái; `Vĩ` (246) → mapped/vỉ. U4: `Con`, `Lá`, `Hàm`, `Răng` needs_review → accepted. U5: ` Chiếc ` (13.964) accepted → mapped/cái.
- Tổng hợp: `Hộp 100 chiếc` → `hộp 100 cái`; `Lọ 250ml` → `lọ 250 ml`; `Gói/ 1000 cái` → `gói 1000 cái`; `Bộ/10 test` → `bộ 10 test`.

### U4 — 5 tên thiết bị mẫu mỗi giá trị (`A_U4_equipment_names_5each.csv`, mô phỏng riêng để bạn quyết)
- **con** (171 dòng): sò đánh bóng (29), sò đánh bóng răng (5), con sò đánh bóng (4), vít vỏ xương ø3.5mm (4), composite lỏng a2, a3, a3.5 (3).
- **lá** (163): chỉ catgut chromic số 2 (5), chỉ nylon số 5/0 (5), chỉ catgut chromic số 1 (4), chỉ khâu liền kim các loại (4), chỉ nylon số 4/0 (4).
- **hàm** (158): hàm khung titan (5), hàm duy trì hawley hoặc tương đương + lò xo chữ z (3), hàm thanh (3), khung kim loại (3), khung titan (3).
- **răng** (134): răng toàn sứ trên implant (3), sứ kim loại trên implant (3), sứ titan trên implant (3), chụp sứ ceramill trên ipl (2), chụp sứ cr-co trên ipl (2).

### U5 — comparison_key bị gộp và model "kr"
- 13.964 dòng `chiếc`; **2.441 comparison_key bị gộp** (239.418 → 236.977).
- Model `kr` — baseline 7 key: `nhựa y tế việt nam|kr|cái` 327, `nhựa y tế sài gòn|kr|cái` 26, `nhựa y tế việt nam|kr|chiếc` 23, `tanaphar|kr|cái` 2, `nhựa y tế việt nam|kr|bộ` 2, `nhựa y tế việt nam|kr|cây` 1, `nhựa y tế sài gòn|kr|chiếc` 1.
  Sau U5 (và sau tổng hợp) còn **5 key**: `nhựa y tế việt nam|kr|cái` **350**, `nhựa y tế sài gòn|kr|cái` **27**, `tanaphar|kr|cái` 2, `nhựa y tế việt nam|kr|bộ` 2, `nhựa y tế việt nam|kr|cây` 1 (`A_kr_comparison_keys.csv`).

### U6 — cặp đơn vị có thể đồng nghĩa trong accepted_units (đo + mô phỏng alias riêng từng cặp)
Alias mô phỏng: đơn vị thứ hai → đơn vị thứ nhất (hướng chọn tùy ý, không ảnh hưởng số key bị gộp). Dòng lên identified = 0 ở mọi cặp (cả hai đơn vị đã accepted). Số nhóm = nhóm (hãng, model) identified có cả hai đơn vị. 5 tên thiết bị mỗi đơn vị: `A_U6_equipment_names_5each.csv`.

| Cặp A~B | Dòng A / B | Nhóm có cả hai | Trung vị giá A/B (q25–q75) | comparison_key gộp |
|---|---|---|---|---|
| đôi~cặp | 7.016 / 551 | 31 | 1,0213 (0,87–1,07) | 31 |
| tập~xấp | 1.297 / 1.243 | 69 | 1,0122 (0,92–1,20) | 69 |
| tập~tệp | 1.297 / 230 | 34 | 1,0804 (0,92–1,17) | 34 |
| xấp~tệp | 1.243 / 230 | 22 | 1,0840 (0,94–1,14) | 22 |
| cuộn~khoanh | 24.874 / 3.148 | 0 | — | 0 |
| tờ~tấm | 3.222 / 2.126 | 101 | 0,9974 (0,88–1,11) | 101 |

Tên thiết bị gợi ý ngữ nghĩa: đôi = găng tay phẫu thuật/khám; cặp = miếng dán điện xung, vòng đeo tay mẹ và bé, điện cực dán; tập/xấp/tệp = giấy điện tim, giấy monitor sản khoa (cùng loại hàng); cuộn = giấy in nhiệt, giấy điện tim, băng thun; khoanh = khoanh giấy kháng sinh (khác loại hàng với cuộn, không có nhóm chung); tờ/tấm = phim x-quang. Ghi chú: ở tập~tệp/xấp~tệp, 1 dòng `Tiệp` (auto_corrected → tệp) rơi về unmapped vì `tệp` bị gỡ khỏi accepted trong mô phỏng.

### U7 — chỉ đo
| Cặp | Dòng A / B | Nhóm có cả hai | Trung vị giá A/B (q25–q75) |
|---|---|---|---|
| ml~lít | 92.568 / 14.011 | 845 (842 có giá) | 0,0010 (0,0010–0,0011) |
| g~kg | 2.329 / 7.902 | 95 | 0,0010 (0,0009–0,0012) |

Tỷ lệ ≈ 1/1000 khớp quan hệ quy đổi (1 lít = 1.000 ml; 1 kg = 1.000 g), nên đây là khác nghĩa theo hệ số chứ không phải đồng nghĩa; nếu muốn so sánh được phải quy đổi theo hệ số. "liếp": 707 dòng; 10 tên mẫu toàn là chỉ phẫu thuật (chỉ nylon không tiêu số 2/0 (10), chỉ tan tổng hợp đa sợi polyglactin 910 số 1 (10), chỉ nylon không tiêu số 10/0 (8), chỉ phẫu thuật không tiêu (8), chỉ tan tổng hợp đa sợi polyglactin 910 số 2/0 (8), ...) (`A_U7_lieps_names10.csv`).

## Phần B — Xuất xứ

Nền: chạy lại `origins.normalize_origin` trên mẫu ngẫu nhiên 15.000 giá trị gốc (trong 181.278 giá trị tập khảo sát) → 0 lệch với Silver. Độ phủ nền (accepted + mapped + auto_corrected + extracted_single) = 774.924/1.001.706 = **77,3604%**.
Chi tiết: `B_scenarios_summary.csv`, `B_samples.csv` (O1 20 dòng + tổng hợp 20 dòng, các kịch bản khác 10 dòng; seed cố định).

Quy ước thực hiện:
- **O1** đặt đúng "trước review_terms": chỉ xét dòng đã tới bước review (không dính review_values / không ứng viên / conditional / scoped / multiple_candidates). Tách đoạn bằng đúng cơ chế `origins._separators` (segment_separator_pattern + ranh giới xuống dòng, không tách bên trong tên nước). Bỏ ký tự đầu không phải chữ/số của đoạn ("+", "-", số thứ tự) trước khi so nhãn. Gán khi đoạn nhãn có đúng 1 nước và phần sau nhãn không chứa conditional_terms/context_prefixes. Kết quả gán `extracted_single`, rule `origin_labeled_v1`.
- **O3** gán `extracted_single`, rule `origin_territory_paren_v1`.
- **O2** vá `review_pattern` trong bộ nhớ: bỏ 4 từ khi nằm trong đoạn có `organization_markers` (xấp xỉ đoạn bằng ký tự phân cách `,.;/|-–—()`).

| Kịch bản | Dòng đổi trạng thái (cũ → mới) | Độ phủ mới | Δ so với nền |
|---|---|---|---|
| O1 nhãn xuất xứ | needs_review → extracted_single **31.686** | 80,5236% | +3,1632 điểm % |
| O2 từ review trong tên tổ chức | needs_review → extracted_single **1.874** | 77,5475% | +0,1871 |
| O3 Đài Loan/Hồng Kông (Trung Quốc) | multiple_candidates → extracted_single **475** | 77,4078% | +0,0474 |
| O4 alias ch sec, greece | needs_review → mapped 30; needs_review → extracted_single 10; unmapped → mapped 5; unmapped → extracted_single 1 (**46**) | 77,3650% | +0,0046 |
| **Tổng hợp O1–O4** | needs_review → extracted_single 33.570; multiple_candidates → extracted_single 475; needs_review → mapped 30; unmapped → mapped 5; unmapped → extracted_single 1 (**34.081**) | **80,7627%** | **+3,4023** |

- **O1**: 31.686 dòng = 30.697 từ nhóm review_terms + 989 từ nhóm "cấu trúc chưa đủ". **Số dòng O1 gán nước KHÁC ứng viên duy nhất cũ: 0** (kiểm tra cả dòng needs_review và dòng extracted_single/auto_corrected; `B_O1_assigned_country_different_from_old.csv` rỗng) — đúng theo cấu trúc, vì dòng tới bước review chỉ có 1 ứng viên. Tiềm năng chưa áp: **5.853 dòng multiple_candidates** có đoạn nhãn xuất xứ với đúng 1 nước (không áp vì O1 đặt sau bước multiple; xem `B_O1_multiple_potential_examples.csv`).
  Dòng mẫu O1 (xem 20 dòng ở `B_samples.csv`): "Xuất xứ: Ấn Độ, Ký mã hiệu: SPL2347, Hãng sản xuất: Peters Surgical India" → ấn độ; "Hãng sản xuất: NOPA\r\nXuất xứ: Đức" → đức; "Ký mã hiệu: ...; Hãng, nước sản xuất: Abbott Ireland Diagnostics Division, Ireland" → ai-len; "Xuất xứ: Anh ..." → vương quốc anh. Cần soát mẫu độ chính xác (chưa làm), nhất là ca "nước sản xuất" ≠ "nước chủ sở hữu".
- **O2** mẫu: "Công ty cổ phần công nghệ Lavitec - Việt Nam" (19 dòng) → việt nam; "Công ty CP dược phẩm và thiết bị y tế An Phú/Việt Nam" → việt nam; rule `origin_manufacturer_suffix_v2`. Chỉ 1.874/80.132 dòng review_terms được cứu vì phần còn lại không có tên tổ chức hoặc còn vướng cấu trúc.
- **O3**: đài loan 474 dòng, hồng kông 1 dòng (trong 621 + 2 dòng chứa cả hai; 508 + 1 là đúng hai nước). Chưa gán: 113 dòng chứa cả hai nước kèm thêm nước khác (không đúng hai nước), 34 dòng đúng hai nước nhưng không thỏa điều kiện ngoặc/dấu phân cách đứng ngay sau "đài loan" (ví dụ thứ tự đảo), hồng kông: 1/1 dòng đúng hai nước được gán.
- **O4**: "ch sec" (CH Sec 29, CH SEC 1, "Erba Lachema- CH Sec" 9) → séc; "greece" (GREECE 4, Greece 1, "... Greece" 1 + "Hy Lạp (Greece)") → hy lạp. **"monaco"** (không thêm; 5 giá trị gốc mẫu, `B_O4_monaco_samples5.csv`): "Monaco" 7 dòng unmapped, "MONACO" 2 dòng unmapped, và 3 dòng "Hoa Kỳ; LEN14UMNAT..." (needs_review; "monaco" nằm trong tên công ty "Acme Monaco Corp.", không phải nước xuất xứ). Cả 83 dòng khớp ở khảo sát trước gồm cả loại này; chỉ ~9 dòng (Monaco/MONACO, unmapped) là tên nước đứng riêng.

### Nhóm "có ứng viên nhưng cấu trúc chưa đủ" còn lại sau O1–O4
- Còn **100.168 dòng** (trước 96.935; tăng 3.233 vì O2 chuyển các dòng review_terms không cứu được sang nhóm cấu trúc, trong khi O1 chỉ gỡ 989). Nhóm review_terms còn **43.338 dòng** (trước 80.132).
- Phân loại chính theo dấu hiệu (thứ tự ưu tiên; `B_remaining_structure_forms.csv`, cờ không loại trừ ở `B_remaining_structure_form_flags_nonexclusive.csv`):

| Dạng chính | Dòng | % | Mẫu |
|---|---|---|---|
| Có mã sản phẩm/model (token có chữ số) | 86.362 | 86,22% | "Randox/Anh, RQ9140"; "UF02000120; Uric acid PAP fluid 5+1; Centronic GmbH/ Đức" |
| Có dấu hiệu pháp nhân nước ngoài (gmbh, inc, ltd...) | 4.907 | 4,90% | "Hãng/ nước sản xuất: Biolabo S.A.S./Pháp"; "Wiener Laboratorios S.A.I.C Argentina" |
| Chuỗi ngắn (<= 40 ký tự) khác | 2.531 | 2,53% | "Dako Denmark A/S"; "VKNTTW - Việt Nam - CC,CĐC" |
| Tên công ty Việt Nam | 2.077 | 2,07% | "Công ty Cổ Phần Dược Phẩm và Thiết Bị Y Tế An Phú- Việt Nam" |
| Nhiều dòng | 1.385 | 1,38% | "- Xuất xứ: Fujian/ China\n- Chất liệu bằng: đồng" |
| Chuỗi dài khác | 1.024 | 1,02% | "Ý; ANAS.CE; ANA Screening IgG; DIA.PRO Diagnostic BioProbes S.r.l." |
| Nhãn nhóm G7/G20 | 1.007 | 1,01% | "Đức, G7"; "CHLB Đức, G7" |
| Có ngoặc | 875 | 0,87% | "Trung Quốc (PRC - People's Republic of China)" |

- Top 10 "chữ ký" cấu trúc (`B_remaining_structure_top10_signatures.csv`; `<C>` = nước, `w` = từ lạ, `9` = số) gộp được chỉ 4.403 dòng (4,4%) trong 29.322 chữ ký: "w and w/<C>, w9" (Randox/Anh, RQ9140…) 781; "<C>, w9" (Đức, G7…) 582; "Abbott … (Longford), Ireland; 7K65-02" 526 và "(Sligo)" 476; "<C>; w9; w; công ty … công nghệ …" (Lavitec; mã; tên) 381; "w gmbh, <C>; 9w9-9" (Abbott GmbH, Đức; 6C37-15) 367; "công ty … thiết bị …/ <C>, w9-9" 357; "công ty … công nghệ …/<C>; w9; w" 313; "<C>, 9, w" (Thụy Điển, 10085, Vitrolife) 311; "w<C>" (Wiener lab Argentina) 309.
- Kết luận cho quyết định "có cần vòng sau": phần còn lại là đuôi rất dài (29.322 chữ ký), 86% có mã sản phẩm kèm theo; một vòng sau theo mẫu "nước + mã/hãng sau dấu phân cách" có thể gộp nhiều dòng nhưng mỗi mẫu cần soát độ chính xác; không thể xử lý bằng danh sách giá trị.

## Hạn chế
- Mô phỏng không kiểm chứng đúng/sai nghiệp vụ; O1/O3 mới chỉ có mẫu xem bằng mắt, chưa lấy mẫu độ chính xác.
- U1: nhóm `package_parsed` dùng trạng thái mới, có thể cần quy ước cột/tên khi triển khai thật. Đơn vị so sánh dùng `package_content_unit` đã chuẩn hóa tests→test, l→lít, gam→g (chiếc→cái khi có U5).
- O2 xấp xỉ "đoạn có organization_markers" bằng ký tự phân cách, không dùng đúng cơ chế `_separators`.
- Danh sách tên nước tiếng Anh/không dấu ở khảo sát trước và các số B1–B5 trước đó vẫn là cận trên.
