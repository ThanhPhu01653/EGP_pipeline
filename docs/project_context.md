# Bối cảnh dự án — Mua sắm công Việt Nam (EGP)

Cập nhật 2026-10-31. Nguồn: bàn giao của chủ dự án 19/10/2026 (file `docs/handover_2026-10-19.md` không còn trong `docs/`), các yêu cầu của chủ dự án sau đó, và đối chiếu với code/config/báo cáo trong repo.
Mức bằng chứng: **[verified]** = quan sát được trong repo/lượt chạy; **[reported]** = chủ dự án nêu, chưa tự xác minh; **[proposed]** = kế hoạch/chưa làm.

## Mục đích

Đồ án 2 (MIS, Bách Khoa Hà Nội), hướng dữ liệu (data engineering), lĩnh vực mua sắm công Việt Nam (cổng EGP / Mua Sắm Công), tập trung vào kết quả trúng thầu thiết bị và vật tư y tế.

Mục tiêu: **hỗ trợ bệnh viện tra cứu, đối chiếu giá, thông tin sản phẩm và nguồn cung từ kết quả trúng thầu để chuẩn bị mua sắm.** Pipeline đi từ dữ liệu thực đến kho phân tích: Bronze → Silver → Gold → phân tích/dashboard. **Hạn nộp: cuối tháng 12/2026.** **[reported]**

## Câu hỏi phân tích **[reported]**

1. **Chênh lệch giá của sản phẩm so sánh được.** "So sánh được" = cùng `comparison_key` (hãng chuẩn hóa | model | đơn vị so sánh `unit_compare`); chỉ dùng dòng `identity_tier = identified` (643.152 dòng ở run 31/10 — xem `docs/data_rules.md`, mục "Giới hạn nguồn dữ liệu"; các số báo cáo ở `docs/report_facts.md`).
2. **Cơ cấu nhóm hàng.** Mẫu số (số dòng, số gói thầu, số lượng tương thích, giá trị) phải định nghĩa rõ; không cộng số lượng giữa các đơn vị khác nhau. Dùng toàn bộ giai đoạn. Chưa có trường nhóm hàng tin cậy (`chungLoai` không phải phân loại chuẩn) — quy tắc gom nhóm chưa xây dựng.
3. **Phụ thuộc nhà cung cấp** theo nhóm sản phẩm. Dùng toàn bộ giai đoạn.
4. **(PHẦN MỞ RỘNG) Rủi ro tiến độ hợp đồng.** Là phần mở rộng vì liên kết thiết bị–hợp đồng yếu: chỉ **345/1.890 = 18,2540%** nhà đầu tư thiết bị khớp chặt (cùng `maCdt`/`investorCode` và `maTbmt`/`notifyNo`) với hợp đồng; 735/1.890 (38,8889%) khớp lỏng. Khớp không chứng minh join hợp đồng duy nhất (`reports/contracts_equipment_coverage/`). **[verified]**

Quy ước: `quantity × unit_price` là giá trị suy ra, chỉ hợp lệ khi đơn vị và giá đã xác nhận; không phải giá trị hợp đồng mặc định.

## Công nghệ đã chốt **[reported]**

- **Gold**: PostgreSQL (star schema + bridge table; **[proposed]** — chưa có schema/code).
- **Khảo sát**: DuckDB (`duckdb==2.0.0` trong `requirements.txt`; đang dùng đọc Parquet Silver).
- **Dashboard**: Power BI.
- **Airflow**: chỉ thêm nếu còn thời gian.

## Nguồn dữ liệu **[reported — kiểm tra payload trong code trước khi sửa]**

- **Thiết bị (chính)**: POST `/o/egp-portal-winning-bid-data/services/smart/search_prc`, index `es-smart-pricing`, bộ lọc `type=HANG_HOA`, `tab=THIET_BI_VAT_TU_Y_TE`. Host cũ 302-redirect sang `muasamcong.mof.gov.vn` và POST thành GET → 405 (đã gặp 18/10).
- **Trường giá**: nguồn có `donGia` và `donGiaDuThau`. Đo toàn bộ Bronze (1.001.706 dòng, `reports/bronze_price_fields/check_price_fields_output.json`, 26/10): **603.207** dòng chỉ có `donGia`; **396.934** dòng có cả hai và **bằng nhau 100%**; **1.565** dòng thiếu cả hai; không dòng nào chỉ có `donGiaDuThau`. Dự án dùng `donGia`; `donGiaDuThau` không thêm thông tin và không tạo logic `thanhTien`. **[verified]**
- `kyMaHieu` = model; `xuatXu` có thể là quốc gia, thương hiệu + quốc gia, hoặc mô tả dài; `districtName` có thể chứa tên cấp phường.
- **Hợp đồng**: bản ghi có `version`/`idNo`; chưa thấy trường giá trị hợp đồng; không coi một dòng = một hợp đồng.
- **Nhà đầu tư**: thư mục qua `roleType.in=[NDT, NDTPER]`; `effRoleDate` có thể là mảng `[2022,4,12,7,0]`.

## Bronze / Crawl **[verified: code có mặt; hành vi crawl reported]**

- Phân vùng: tháng chia 4 khoảng 1–8, 9–16, 17–24, 25–cuối; JSONL dưới `data/bronze/<nguồn>/year_YYYY/month_M/`. Checkpoint khóa `ldate_rdate` (đường dẫn, số dòng, coverage, closed); ghi `.tmp` → kiểm số dòng → replace; lookback 2 chunk cuối.
- SSL: adapter `DEFAULT:@SECLEVEL=1` (DH_KEY_TOO_SMALL); **không thay bằng `verify=False`**.
- Quy mô: thiết bị 1.001.706 dòng / 183 file (đọc lại toàn bộ 26/10); hợp đồng 77.226 dòng / 113 file (20/10); nhà đầu tư theo snapshot.
- **Đường dẫn checkpoint [verified]**: `config/equipments_checkpoint.json` vẫn lưu đường dẫn Windows (`D:\1 TaiLieuHocTap\...\data\bronze\...`). Từ 26/10 `equipments_silver.resolve_checkpoint_path()` lấy phần từ thư mục `data` trở đi và gắn vào `PROJECT_DIR`, nên Silver chạy được trong Docker (đã chạy toàn bộ 183 chunk). Checkpoint không bị sửa. Lưu ý: ngày 23/10 một resolver khác (`platform_path_resolver`, do công cụ AI khác thêm khi chưa được duyệt) đã bị hoàn tác; hàm hiện tại do tác vụ tích hợp 26/10 thêm và **đã được chủ dự án duyệt giữ lại** (xem bảng Quyết định đã chốt). Crawler dùng checkpoint trực tiếp; chưa kiểm tra crawler trong Docker.

## Silver thiết bị — đã triển khai **[verified]**

- `src/equipments_silver.py`: `FIELD_MAP`, giữ trường raw, Decimal(38,15) không làm tròn lặng lẽ, quy ước múi giờ VN +07, schema Arrow có metadata (`silver_stage=unit_packaging_origin_identity_v2`), Parquet theo chunk `data/silver/equipments/year_*/month_*/`, CSV preview `data/silver/equipments.csv` (10.000 dòng gần nhất), cột truy xuất nguồn, báo cáo JSON mỗi chunk + mỗi lượt chạy.
- Chuẩn hóa tích hợp: `equipment_normalization/units.py`, `origins.py`, `identity.py` (cấu hình `config/units_rules.json`, `origin_rules.json`, `identity_rules.json`, `manufacturer_aliases.json`).
- Lượt chạy hiện tại: run `20261031_112520_812384` (đợt áp quy tắc 31/10), 183 file (176 có dữ liệu), 1.001.706 dòng (`reports/silver/equipment_run_20261031_112520_812384.json`, log `logs/equipments_silver_20261031_112520_812384.log`). Bản sao lưu lượt trước (run `20261026_001547_109203`): `data/silver/equipments_backup_20261031/` (+ `.csv`); lượt 25/10 nằm ở `data/silver/equipments_backup_20261025/`. Đối chiếu: `reports/silver_rules_tuning_v2/reconcile.json`.
- Quy tắc định danh và số liệu: `docs/data_rules.md` (nguồn chuẩn). Đối chiếu sau chạy: `reports/silver_identity_integration/reconcile.json`.

## Gold / OLAP / dashboard — **[proposed]**

Chưa có schema DIM–FACT, grain join hay dashboard trong repo. Khóa join ứng cử: thiết bị `maTbmt` ↔ hợp đồng `notifyNo` (cấp thông báo); `soQuyetDinh` **không** phải khóa join đã chứng minh; danh sách nhà cung cấp trúng thầu cần explode với kiểm tra cardinality. Cờ "model quá chung" và cờ giá (`price_outlier`, `suspected_total`; quy tắc ở bảng Quyết định đã chốt 31/10 và `data_rules.md`) sẽ tính ở Gold bằng SQL. Checkpoint Silver (hash input + hash rules) là kế hoạch cho giai đoạn tự động hóa, chưa triển khai.

## Quyết định đã chốt

Ghi các quyết định có bằng chứng trong `docs/progress.md` hoặc `docs/data_rules.md`, và các quyết định do **chủ dự án xác nhận trực tiếp** ở phiên bổ sung (đánh dấu "CDA xác nhận"; lý do ghi theo ý chủ dự án). Mức bằng chứng ghi ở cột cuối.

| Ngày | Quyết định | Lý do | Phương án bỏ | Bằng chứng |
|---|---|---|---|---|
| 2026-10-19 | `model` giữ nguyên hoa/thường, dấu câu, số 0 đầu, khoảng trắng nội bộ (`clean_text_preserve`); `model_raw` không đổi | Model là mã định danh, không chuẩn hóa tráng | Hạ chữ thường như các text khác | `data_rules.md` (đã vào Silver: 473.884 dòng có `model` ≠ `lower(model)`, 26/10) |
| 2026-10-23 | Trường giá dùng `donGia` | `donGiaDuThau` chỉ có ở 396.934/1.001.706 dòng và bằng `donGia` ở 100% dòng đó; không dòng nào có `donGiaDuThau` mà thiếu `donGia` | Dùng/tạo `donGiaDuThau`, `thanhTien` | `reports/bronze_price_fields/`; số đo gốc ghi ở `progress.md` (23/10). Phát biểu quyết định nằm ở `project_context.md`/`learning.md` (trước 26/10), chưa ở progress/data_rules |
| 2026-10-23 | Hãng: cắt tên quốc gia ở cuối **chỉ khi chuỗi gốc có dấu phân cách** ngay trước tên nước (phương án **B**, thay **A**) | A cắt tên nước "việt nam" ở 22.446 dòng (B: 11.775), gồm cả "việt nam" là một phần tên công ty ("công ty cp nhựa y tế việt nam" → "nhựa y tế"); B hội tụ đủ 6/6 giá trị thật của Nhựa y tế Việt Nam, A chỉ 3/6 | A: cắt tên nước ở mọi vị trí cuối chuỗi | `progress.md` v1.3, v1.4 (tham số `mode` đã bỏ) |
| 2026-10-23 | Không thêm placeholder model (gồm KR, TNT, 66300) | Điều tra KR/TNT cho thấy đó là model thật của Nhựa y tế Việt Nam (KR: kẹp rốn; TNT: túi nước tiểu); 66300 là model Bio-Rad do OEM sản xuất | Thêm vào `model_placeholders` | `progress.md` v1.4 ("Đã quyết không làm: không thêm placeholder"), `learning.md` mục 2.3 |
| 2026-10-23 | "Model quá chung" chỉ theo **>= 3 `manufacturer_key`**; số theo >= 5 tên thiết bị chỉ là cột tham khảo | Tiêu chí >= 5 tên thiết bị bắt nhầm vì cùng một sản phẩm được các bệnh viện đặt tên khác nhau (66300 có 5–6 cách gọi); tiêu chí hãng phản ánh đúng việc nhiều công ty dùng chung mã (KR = kẹp rốn của 3 công ty). Số đo: model quá chung giảm 20.354 (OR cũ) → 7.365 (v1.4) → 5.898 (v1.5) — là **số model_match_key**, không phải số dòng (`generic_total = len(generic_all)`) | Tiêu chí OR (>= 3 key hoặc >= 5 tên) | CDA xác nhận; `progress.md` v1.4, v1.5; `data_rules.md` |
| 2026-10-23 | Không dùng `nhanHieu` trong khóa so sánh | Mẫu 30 giá trị (`reports/identity_profile/brand_sample30.csv`) và dòng Bronze thật cho thấy `nhanHieu` thường chứa tên sản phẩm hoặc quy cách, không phải thương hiệu | Đưa `nhanHieu` vào khóa — sẽ tách nhóm theo cách ghi tên | CDA xác nhận; `progress.md` bước 1 (30 mẫu brand), `learning.md` mục 1 |
| 2026-10-23 | Xuất xứ không vào `comparison_key`; dùng làm chiều phân tích để giải thích chênh lệch giá | Xuất xứ chuẩn hóa ~81% (81,3444% run 31/10; 77,3604% trước đợt sửa), đưa vào khóa sẽ mất thêm dòng so sánh được; nhà máy ở nước khác thường đã khác tên hãng (Roche Suzhou) | Đưa `origin_standard` vào khóa | CDA xác nhận; `data_rules.md` (mục Chuẩn hóa xuất xứ, Định danh sản phẩm) |
| 2026-10-25 | Quy tắc gộp hãng (nguyên văn trong `data_rules.md`, mục "Gộp hãng bằng alias duyệt + Union-Find"): gộp khi chỉ khác chính tả/dấu/khoảng trắng/pháp nhân/viết tắt/số ít-nhiều/địa điểm nhà máy cùng nước; không gộp khi tên riêng khác hoặc nhà máy ở nước khác | Alias do người duyệt từng cặp, Union-Find gom thành cụm, mỗi key trỏ thẳng về đích | Fuzzy tự động; áp từng cặp không gom cụm | `data_rules.md`, `progress.md` v1.5 (115 cụm, 143 alias; ghi đè rank 73/78/128/211/89 không gộp) |
| 2026-10-25 | Nguyên tắc chung: **chưa chắc thì không gộp**; bỏ sót tốt hơn gộp nhầm | Giá tham khảo sai dẫn tới lập dự toán sai; gộp nhầm còn lan ra mọi member của cụm (fuzzy gợi ý sai: vital~ideal healthcare, asanus~signus, venusa~npa) | Gộp mọi cặp fuzzy >= 90 | CDA xác nhận; câu cuối quy tắc gộp hãng trong `data_rules.md`; `progress.md` v1.5 |
| 2026-10-25 | Gộp Abbott Ireland Diagnostics Division (Sligo, Longford); tách Roche Diagnostics (Suzhou) khỏi Roche Diagnostics Đức | Theo quy tắc gộp hãng: nhà máy cùng nước của cùng pháp nhân thì gộp; nhà máy khác nước thì tách vì xuất xứ có thể ảnh hưởng giá. Code không xóa nội dung trong ngoặc nên "roche diagnostics (suzhou) ltd" → `roche diagnostics suzhou` ≠ `roche diagnostics` | Gộp mọi nhà máy cùng hãng; xóa nội dung ngoặc | CDA xác nhận; `reports/identity_profile/alias_candidates_reviewed_v1.csv` rank 8, 11; `progress.md` bước 1b |
| 2026-10-25 | `comparison_key` v1 chưa gồm quy cách đóng gói; bổ sung ở v2 | Quy cách nằm trong `cauHinh` dạng văn bản tự do, cần khảo sát trước; nhóm lẫn quy cách sẽ được phát hiện qua độ phân tán giá ở Tầng 3 | Đưa `package_*` vào khóa ngay ở v1 | CDA xác nhận; `data_rules.md` (mục Định danh sản phẩm) |
| 2026-10-26 | `comparison_key` = `manufacturer_key\|model_match_key\|unit_standard` (từ 31/10 dùng `unit_compare`, xem dòng 31/10), chỉ khi `identity_tier = identified`; không tính cờ "model quá chung" ở Silver (làm ở Gold bằng SQL) | Silver chỉ chuẩn hóa/phân tầng; kiểm tra nhóm cần toàn bộ dữ liệu | Tính cờ trong Silver | `data_rules.md` (mục Định danh sản phẩm), `progress.md` 26/10 |
| 2026-10-26 | "Đơn vị đã chuẩn hóa" cho `identity_tier = identified` là `unit_status` ∈ {accepted, mapped} (từ 31/10 thêm `package_parsed`); loại auto_corrected | `auto_corrected` sửa lỗi gõ bằng so khớp mờ (SequenceMatcher), chưa được rà mẫu; ảnh hưởng 30 dòng | Gồm cả auto_corrected | CDA xác nhận; `progress.md` 26/10; `data_rules.md` |
| 2026-10-26 | Giữ `resolve_checkpoint_path()` (`src/equipments_silver.py`) để chạy Silver trong Docker mà không sửa file checkpoint | Đổi checkpoint sang đường dẫn tương đối phải sửa cả crawler và file checkpoint, rủi ro cao hơn. Thay đổi phát sinh ngoài phạm vi tác vụ tích hợp identity, được chủ dự án duyệt sau | Sửa checkpoint/crawler sang đường dẫn tương đối; resolver riêng `platform_path_resolver` (23/10, đã hoàn tác vì chưa duyệt) | CDA xác nhận; `progress.md` 23/10 và 26/10; `tests/test_checkpoint_path.py` |
| 2026-10-31 | Quy cách trong `donViTinh` (U1+U2): khi parse được → `unit_standard` = package, `unit_status` = `package_parsed` (coi là đã chuẩn hóa), thêm cột Silver `unit_compare` = `<package> <amount> <content_unit chuẩn>`; `comparison_key` dùng `unit_compare`. Bỏ alias `hộp/100 tests`, `hộp (100 test)`; mở rộng mẫu (ngoặc; package bộ, bình, thùng; content g, l, viên, đĩa, gam, chiếc, kg, lọ, miếng) | Khảo sát/mô phỏng: 2.211 dòng unmapped nhưng đã parse được quy cách (1.355 có hãng accepted + model present); gộp `hộp 100 test` với `hộp 300 test` là gộp nhầm; U1+U2 đưa thêm 2.045 dòng lên identified. Chỉ thêm loại >= 50 dòng; không xử lý dạng nhiều số | Giữ alias từng quy cách; đưa quy cách vào khóa bằng `package_*` | CDA xác nhận; `reports/rules_tuning_v1/sim/REPORT_AB.md` (U1, U2); chạy thật: `reports/silver_rules_tuning_v2/reconcile.json` (package_parsed 3.641 dòng, 2.077 identified) |
| 2026-10-31 | Alias đơn vị: `cai`→`cái`, `vĩ`→`vỉ` (U3); `con`, `lá`, `hàm`, `răng` vào accepted (U4); `chiếc`→`cái` (U5); `cặp`→`đôi`, `xấp`→`tập`, `tệp`→`tập`, `tấm`→`tờ` (U6). Giữ review: `chai/lọ`, `cái/bộ`, `hộp (bộ)`. Giữ `liếp` | U3: 264 dòng trông như lỗi gõ (`vĩ` 246 dòng gắn với trâm, kim châm cứu). U4: đơn vị đếm thật (sò đánh bóng, chỉ phẫu thuật, hàm khung titan, răng sứ trên implant). U5: 13.964 dòng, gộp 2.441 `comparison_key`, KR từ 7 xuống 5 key. U6: trong các nhóm có cả hai đơn vị, trung vị tỷ lệ giá 1,01–1,08 (đôi~cặp 31 nhóm, tập~xấp 69, tập~tệp 34, xấp~tệp 22) và 1,00 (tờ~tấm 101 nhóm), cùng loại hàng (giấy điện tim, phim X-quang, găng tay) | Gộp cuộn~khoanh (0 nhóm chung, khoanh = khoanh giấy kháng sinh); gộp bộ, cây, miếng, ống, chai, lọ, sợi, tép, tuýp, que, thanh, dây, băng, can, bình, máy, hệ thống | CDA xác nhận; `REPORT_AB.md` (U3–U6, `A_U6_pairs.csv`, `A_U6_equipment_names_5each.csv`) |
| 2026-10-31 | Không quy đổi `ml`/`lít`, `g`/`kg` (để sau) | Tỷ lệ giá trung vị 0,0010 trong 845 nhóm (ml/lít) và 95 nhóm (g/kg), đúng quan hệ quy đổi 1.000 lần → khác đơn vị theo hệ số, không phải đồng nghĩa. Quy đổi cần hệ số và kiểm tra quy cách | Gộp ml với lít, g với kg như đồng nghĩa | CDA xác nhận; `REPORT_AB.md` (U7); ghi hạn chế ở `data_rules.md` (Giới hạn nguồn d) |
| 2026-10-31 | Xuất xứ: quy tắc nhãn `origin_labeled_v1` (O1) áp cho dòng tới bước review và dòng `multiple_candidates` (O1b); O2 (`thiết bị`, `vật tư`, `công nghệ`, `sản phẩm` không gây review trong đoạn tên tổ chức); O3 `origin_territory_paren_v1` (Đài Loan/Hồng Kông (Trung Quốc)); O4 alias `ch sec`→`séc`, `greece`→`hy lạp`, không thêm `monaco` | O1: 31.686 + 5.853 dòng, 0 dòng đổi nước so ứng viên duy nhất cũ; chỉ xem 20 dòng mẫu (chưa đo độ chính xác). O3: 465 dòng; O4: 46 dòng; `monaco` 83 dòng khớp chủ yếu nằm trong tên công ty. Độ phủ xuất xứ 77,3604% → 81,3444% | Bỏ cả chuỗi vì `review_terms` ở đoạn khác; tính nhãn "chủ sở hữu"; thêm alias `monaco` | CDA xác nhận; `REPORT_AB.md` (phần B); chạy thật: `reconcile.json`; `data_rules.md` (Chuẩn hóa xuất xứ) |
| 2026-10-31 | Xuất xứ cấu trúc dài (~100.000 dòng `needs_review` "có ứng viên nhưng cấu trúc chưa đủ") chưa xử lý trong đợt này | Khoảng 29.000 dạng cấu trúc, 86% có mã sản phẩm kèm theo, top 10 dạng chỉ gộp 4,4%; mỗi mẫu cần soát độ chính xác | Xử lý bằng danh sách giá trị | CDA xác nhận; `REPORT_AB.md` (phần cuối B) |
| 2026-10-31 | Hãng/model là câu tham chiếu hồ sơ: danh sách `reference_phrases` trong `identity_rules.json`; hãng → `needs_review` (`manufacturer_reference_v1`), model → `placeholder` (`model_reference_v1`). Bỏ cụm `mua tại` | 699 dòng hãng và 724 dòng model là câu tham chiếu ("Tham chiếu bảng chào giá"…) nhưng trước đó được tính là identified với key giả; `mua tại` bắt nhầm hãng thật (Hilbro-Pakistan, Harris, Micare, Omron…). Chỉ dùng cụm trong danh sách, không suy rộng | Suy rộng bằng mẫu regex; giữ `mua tại` | CDA xác nhận; `reports/identity_reference_phrases/` |
| 2026-10-31 | Giá: không tự sửa giá. Ở Gold, trong mỗi `comparison_key` đủ dòng: `price_outlier` khi giá/trung vị >= 10 hoặc <= 0,1; `suspected_total` khi thêm quantity >= 3 và giá/trung vị xấp xỉ quantity (sai lệch <= 10%); dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị. **Chưa triển khai** | Khảo sát: `suspected_total` 166 dòng (0,0422%), `price_outlier` 260 dòng (0,0661%), tập trung quantity = 2 → nhiều khả năng trùng ngẫu nhiên, không có hồ sơ gốc để sửa; trung vị ít nhạy với ngoại lệ hơn trung bình (ví dụ trung vị 552 / trung bình 56.568 ở một key) | Tự sửa giá về giá/quantity; dùng trung bình | CDA xác nhận; `reports/survey_price_reg/REPORT.md` (Phần C) |
| 2026-10-31 | Không dùng số lưu hành (`soLuuHanh`) để ghép sản phẩm/hãng; ghép với dữ liệu đăng ký lưu hành của Bộ Y tế là hướng phát triển | Chỉ 5,85% dòng có số (0% trước 2023-09); nhiều giá trị giữ chỗ; nhiều số PCBA/PCBB là số của nhà nhập khẩu, dùng chung cho nhiều hãng (1.019 giá trị gắn >= 2 `manufacturer_key`) | Dùng `soLuuHanh` làm khóa ghép/gộp hãng | CDA xác nhận; `reports/survey_price_reg/REPORT.md` (Phần D) |
| 2026-10-31 | Giá quy đổi đơn vị gốc: cột `base_unit`, `base_factor`, `price_per_base_unit` (donGia / hệ số) | `reports/package_base_check`: trung vị (giá dòng quy cách / giá dòng đơn vị nội dung) / số lượng = 1,0 trên 894 nhóm → donGia dòng quy cách là giá cả bao; ml~lít, g~kg tỷ lệ 0,001 |
| 2026-10-31 | `model_loose` (model_match_key bỏ ký tự không phải chữ/số) vào `comparison_key`; "model quá chung" ở Gold tính theo `model_loose` | `reports/key_strictness` mục 3: trung vị tỷ lệ giá max/min 1,053, 62,4% cặp < 1,1 |
| 2026-10-31 | Nhóm hàng 2 cấp theo Phụ lục 01 TT 04/2017/TT-BYT (hợp nhất 14/VBHN-BYT 2025); HS quyết cấp 1, Phụ lục quyết cấp 2 trong Vật tư y tế | `reports/product_group_sim`; 19/20 mục có mức thanh toán BHYT khớp dữ liệu (14.544 dòng) — ứng viên cho phần mở rộng |
| 2026-10-31 | Sửa lỗi từ soát tay 1a–1e: bỏ BOM/ký tự độ rộng 0, chữ İ, nhãn đầu giá trị hãng, alias poly medicure, xuất xứ "nước/nước khác" | `reports/accuracy_sample_v1`, `reports/silver_final/` |
| 2026-10-31 | Silver đóng sau lần chạy `20261031_222552_210629`; không tinh chỉnh quy tắc Silver nữa | Quyết định chủ dự án |

## Bố cục repo (đã xác minh 31/10)

- `src/`: `equipments_crawl.py`, `contracts_crawl.py`, `investors_crawl.py`, `equipments_silver.py`, `equipments_profile.py`, `equipments_identity_profile.py`, `contracts_progress.py`, `contracts_equipment_coverage.py`, `inspect_bronze.py`, `checkinvalid.py`, `equipment_normalization/{__init__,units,origins,identity}.py`.
- `config/`: `units_rules.json`, `origin_rules.json`, `identity_rules.json` (token pháp nhân, OEM marker, placeholder model, rule id), `manufacturer_aliases.json` (143 alias duyệt), `equipments_checkpoint.json`, `contracts_checkpoint.json`, `investors_checkpoint.json`, `payload_template.json`.
- `data/`: `bronze/{equipments,contracts,investors}`, `silver/equipments/` (183 Parquet), `silver/equipments.csv`, `silver/equipments_backup_20261025*`, `silver/equipments_backup_20261031*` (bản sao lưu).
- `reports/`: `silver/` (báo cáo từng lượt/chunk), `silver_identity_integration/`, `silver_rules_tuning_v2/` (smoke, đối chiếu, sinh `docs/report_facts.md`), `rules_tuning_v1/` (khảo sát và `sim/` mô phỏng đơn vị/xuất xứ), `survey_price_reg/` (giá nghi nhập thành tiền, số lưu hành), `identity_reference_phrases/`, `identity_profile/` (đo định danh, alias, Union-Find), `identity_missing/`, `bronze_price_fields/`, `contracts_progress/`, `contracts_equipment_coverage/`, `profiling/`, `origin_divergence/`, `model_validation/`.
- `tests/`: `test_origin_rules.py`, `test_identity_rules.py`, `test_silver_identity.py`, `test_checkpoint_path.py`, `test_rules_tuning_v2.py`, `test_contracts_progress.py`, `test_contracts_equipment_coverage.py` (120 test OK lượt 31/10).
- `docs/`: `project_context.md` (file này), `data_rules.md`, `progress.md`, `learning.md`, `archive/`, `prompts/`.
- Điểm vào: `PYTHONPATH=src .venv-docker/bin/python src/equipments_silver.py` (Silver; chạy toàn bộ cần được yêu cầu rõ); `python src/contracts_progress.py --as-of YYYY-MM-DD` và `python src/contracts_equipment_coverage.py` (phân tích chỉ đọc, thư viện chuẩn, **không phải** Contracts Silver).

## Môi trường (đã xác minh)

- Docker, Linux WSL2; Python `/project/.venv-docker/bin/python` (3.13.16); pyarrow 26.0.0, duckdb 2.0.0, rapidfuzz 3.14.6. Graphify tách riêng tại `/opt/graphify/bin/` (không cài vào venv dự án); graph: `/project/graphify-out/graphify-out/graph.json` (301 node, 768 cạnh, refresh 31/10).
- Chạy script từ `src/` cần `PYTHONPATH=src` (dự án không được cài thành package).
- **Đồng hồ container là UTC**, code/log dùng giờ Việt Nam (+07); tên file sao lưu theo đồng hồ container (`..._20261025` ứng với 26/10 +07). Chuyển đổi trước khi so sánh timestamp.
- Không dùng/sửa môi trường ảo Windows.

## Liên kết

- `docs/data_rules.md` — quy tắc đã triển khai, giới hạn nguồn dữ liệu, kiểm tra thủ công (nguồn chuẩn cho quy tắc).
- `docs/progress.md` — trạng thái hiện tại, nhật ký bằng chứng từ 23/10; lịch sử trước đó ở `docs/archive/`.
- `docs/report_facts.md` — bảng con số dùng viết báo cáo (con số, định nghĩa, nguồn, ngày); sinh bằng `reports/silver_rules_tuning_v2/build_report_facts.py`, phải chạy lại sau mỗi lần chạy lại Silver.
- `docs/learning.md` — giải thích để học và bảo vệ (viện dẫn quy tắc từ `data_rules.md`).
