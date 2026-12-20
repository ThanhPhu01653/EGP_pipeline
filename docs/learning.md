# Ghi chú học tập — docs/learning.md

Tài liệu này viết bằng tiếng Việt để sinh viên MIS (MIS, HUST) học Python và dữ liệu hiểu luồng xử lý thực tế trong dự án. Giữ nguyên tên hàm, biến, file, số liệu và bằng chứng từ code/repo.

Cấu trúc: mục 0 là bản đồ tổng quan; mục 1 Bronze; mục 2 Silver (gồm các tầng chuẩn hóa); mục 3 Gold (đã viết code, đã nạp đầy đủ 15/11); mục 4 mở rộng hợp đồng. Mỗi mục có: bài toán, ví dụ đời thường, đầu vào → xử lý → đầu ra, quyết định quan trọng, hạn chế, câu hỏi hội đồng có thể gặp, và câu hỏi tự kiểm tra (gợi ý đáp án để riêng cuối mục).

---

## Mục 0 — Bản đồ tổng quan

### Luồng dữ liệu (sơ đồ chữ)

```
EGP API (muasamcong.mof.gov.vn, POST search_prc)      [crawl TẠM DỪNG: theo chủ dự án, trang nguồn đã yêu cầu đăng nhập]
   |  crawler chia chunk ngày, checkpoint
   v
Bronze  data/bronze/<nguồn>/...  (JSONL thô, giữ nguyên payload; thiết bị đến published_date 2026-10-17)
   |  equipments_silver.py: FIELD_MAP, chuẩn hóa text/ ngày/ số
   v
Silver  data/silver/equipments/  (Parquet theo chunk + CSV preview; ĐÃ ĐÓNG: run 20261115_184419_043679 sau sửa định danh 15/11; trước đó 20261031_222552_210629)
   |  chuẩn hóa: units.py, origins.py, identity.py (identity_tier, comparison_key)
   |  src/gold_load.py: DuckDB đọc Parquet -> ghi PostgreSQL qua extension postgres
   v
Gold  PostgreSQL 18.6 trên Windows (database egp_gold):  gold_staging --đối chiếu đạt--> đổi tên thành gold
   |  [code đã viết, đã chạy mẫu 5 và 24 file Silver; CHƯA nạp đầy đủ, TẠM HOÃN chờ chẩn đoán comparison_key]
   v
Phân tích / dashboard: Power BI Desktop đọc từ PostgreSQL, bấm Refresh bằng tay (D10)   [ĐÃ dựng, mục 4.2]
```

Nơi chạy (đã duyệt 8/11, `docs/gold_design.md` mục "Vận hành định kỳ"): pipeline dự định chạy trên **Windows** (`.venv` trong repo, Task Scheduler gọi `scripts/run_pipeline.ps1` → `src/run_pipeline.py`, đã viết 29/11 và chạy thật trên Windows tối 29/11); **Docker chỉ để cô lập công cụ AI hỗ trợ lập trình (Hermes)**, không phải môi trường chạy dự án. Thực tế: từ 29/11 pipeline (crawl, Silver, Gold) đã chạy bằng `.venv` trên Windows hai lượt; sandbox Docker chỉ chạy thử và kiểm (ví dụ `gold_load.py --sample` tới PostgreSQL trên Windows qua `host.docker.internal`).

Ví dụ đời thường cho cả luồng: kho hàng siêu thị. Xe tải chở hàng về còn nguyên kiện, tem lộn xộn (Bronze = nhập kho thô, giữ nguyên như nhận được). Nhân viên kho mở kiện, phân loại, dán nhãn chuẩn, xếp lên kệ theo mã (Silver = làm sạch, chuẩn hóa, gắn trạng thái). Sau đó sắp theo gian hàng theo nhu cầu bán (Gold = mô hình phân tích). Cuối cùng màn hình bán hàng đọc từ gian hàng (dashboard). Không có khâu nhập kho thô trung thực thì mọi khâu sau đều nghi ngờ; không có khâu dán nhãn chuẩn thì tìm hàng trong kho như mò kim đáy bể.

### Bảng trạng thái từng phần

| Phần | Trạng thái | Mục chi tiết | Bằng chứng |
|---|---|---|---|
| Crawl Bronze thiết bị | Đã làm (18/10), **đang tạm dừng**: theo chủ dự án, trang nguồn đã yêu cầu đăng nhập (**[reported]**, chưa có bằng chứng trong repo, chưa kiểm). Bronze thiết bị có `published_date` lớn nhất 2026-10-17 | Mục 1 | `logs/equipments_crawl_20261018_122623.log` ("Tổng số dòng đã có: 1001706"), `src/equipments_crawl.py` |
| Bronze hợp đồng / nhà đầu tư | Đã làm (script + snapshot) | Mục 1 | `src/contracts_crawl.py`, `src/investors_crawl.py`, `docs/progress.md` (20/10) |
| Silver thiết bị | **Đã xong, đã đóng** (run `20261123_125221_299319`, 1.030.452 dòng, mốc báo cáo 23/11 trên Bronze mới; run trước `20261115_184419_043679` 1.001.706 dòng; chạy lại cho sửa định danh 15/11 và 23/11) | Mục 2, 5.4 | `reports/silver/equipment_run_20261031_222552_210629.json`, `logs/equipments_silver_20261031_112520_812384.log`; số dùng cho báo cáo: `docs/report_facts.md` |
| Chuẩn hóa đơn vị (units) | Đã làm, đã chạy Silver (đợt tối ưu 31/10: quy cách, alias) | Mục 2.1 | `docs/data_rules.md`, `reports/silver_rules_tuning_v2/reconcile.json` |
| Chuẩn hóa xuất xứ (origins) | Đã làm, đã chạy Silver (đợt tối ưu 31/10: quy tắc nhãn, lãnh thổ) | Mục 2.2 | `docs/data_rules.md`, `reports/silver_rules_tuning_v2/reconcile.json`, `reports/origin_divergence/` |
| Định danh bước 1 (identity) | Đã làm, **đã tích hợp và chạy Silver** (26/10; thêm cụm tham chiếu 31/10) | Mục 2.3 | `reports/identity_profile/`, `tests/test_identity_rules.py`, `tests/test_silver_identity.py` |
| Tầng 2 comparison_key (identity_tier) | **Đã làm** (chạy toàn bộ 26/10; dùng `unit_compare` từ 31/10) | Mục 2.3 | `reports/silver_identity_integration/reconcile.json`, `reports/silver_rules_tuning_v2/reconcile.json` |
| Tầng 3 kiểm tra nhóm: cờ `is_generic_model` | Đã viết trong `src/gold_load.py` (`is_generic_model()`, ngưỡng ≥ 3 hãng trên `model_loose`) và chạy trên một mẫu 6 file giữa kỳ (1.081/26.168 sản phẩm); chưa có số cho toàn tập. Silver vẫn không tính cờ này. (Số 5.898 model đo ở v1.5 là theo `model_match_key`, tiêu chí cũ.) | Mục 2.3, 3.1 | `reports/gold_load/reconcile_20261108_225834_sample.json`, `reports/identity_profile/generic_models.csv` |
| Nhóm hàng 2 cấp | Đã làm, đã chạy Silver (31/10) | Mục 2.4 | `config/product_group_rules.json`, `docs/report_facts.md` |
| Tầng 4 độ chính xác | Đã đo trên mẫu 150 dòng + 60 dòng nhóm hàng (AI điền trước, chủ dự án soát) | Mục 2.3 | `reports/accuracy_sample_v1/` |
| Mẫu soát độ chính xác đợt sửa định danh A/B (v2, 100 dòng) | **Đã rút mẫu và đã soát** (`sample_reviewed.csv`): A 40/40, B_nhom 40/40, B_tay 15 đúng / 3 sai / 2 chưa chắc; kết quả và phương pháp chấm ở `accuracy_result.md` / `.csv` (17/11) | Mục 5.8 | `reports/accuracy_sample_identity_v2/` |
| Tóm tắt cho buổi gặp 18/11 (`for_supervisor.md`) | **Đã cập nhật** số trước/sau, 3 ví dụ, Gold đã nạp, cờ giá, kết quả soát mẫu | Mục 5.8 | `reports/key_fragmentation/for_supervisor.md` |
| Phân tích hợp đồng (khám phá chỉ đọc) | Đã làm | Mục 4 | `reports/contracts_progress/`, `reports/contracts_equipment_coverage/` |
| Chẩn đoán vì sao `comparison_key` ít trùng (chỉ đọc, 11/11) | **Đã làm**: 2,89 dòng/key nhưng 64,98% key chỉ 1 dòng; không đề xuất sửa quy tắc | Mục 3.6 | `reports/key_fragmentation/REPORT.md` |
| Mô phỏng gộp hãng có bằng chứng model chung (chỉ đọc, 12/11) | **Đã chạy mô phỏng**; chưa là quy tắc, cụm chờ chủ dự án soát | Mục 3.6b | `reports/manufacturer_merge_sim/REPORT.md`, `merge_review.csv` |
| Xuất mẫu hãng/sản phẩm để soát tay (chỉ xuất, 12/11) | **Đã chạy**; chưa soát tay | Mục 3.6c | `reports/key_fragmentation/EXPORT_NOTES.md` |
| Mô phỏng 3 sửa định danh: đơn vị đếm, hãng chứa nhau, model mô tả (chỉ đọc, 12/11) | **Đã chạy mô phỏng**; chưa soát tay, chưa là quy tắc | Mục 5 | `reports/identity_fix_sim/REPORT.md` |
| Mô phỏng v3 (B siết, C chỉ cờ) + quyết định chốt 12/11 | **Đã chạy mô phỏng**; chưa soát tay, **chưa áp config** (hạn 18/11) | Mục 5.2 | `reports/identity_fix_sim/v3/REPORT.md`, `docs/project_context.md` |
| Áp sửa định danh A/B/C vào Silver (15/11): alias, `identity_fixes.py`, `apply_unit_equivalence`, cột `model_mo_ta` | **Đã áp và chạy Silver** (run `20261115_184419_043679`); `--sample 24` 18/18; 237 test OK; luật tên đại diện cụm đã đổi 15/11; `base_unit` sửa theo bước A 15/11 | Mục 5.4, 5.5, 5.6 | `reports/identity_fix_sim/v4b/APPLY_RESULT.md`, `docs/data_rules.md` |
| Schema Gold `sql/gold/01_schema.sql` (8 bảng chiều + fact) | **Đã viết; đã chạy đầy đủ** (DDL thực thi trong PostgreSQL 18.6; schema `gold` có 9 bảng sau lượt nạp 15/11) | Mục 3.1 | `docs/gold_design.md`, `reports/gold_load/` |
| Bảng ánh xạ tỉnh cũ → mới (mã 411 duyệt 9/11) | **Đã làm** (105 cặp (mã, tên), 0 cặp trống); dùng trong mọi lượt mẫu | Mục 3.4 | `config/reference/tinh_cu_moi.csv`, `reports/gold_prep/build_tinh_cu_moi.py` |
| Nạp Gold `src/gold_load.py` (gold_staging → đối chiếu → đổi tên) | **Đã viết, 31 test OK, chạy mẫu** (`--sample 5`: 80 dòng; `--sample 24`: 25.041 dòng; đều đạt 18/18 điều kiện). **Đã nạp đầy đủ 1.001.706 dòng trên Windows 15/11 (lượt thứ hai có Tầng 3: `reconcile_20261115_221959.json`, `passed_swapped`, 22/22, 153 s, RAM đỉnh 1.015,3 MB; lượt đầu 19:16 chỉ 18/18, 83 s); schema `gold` đã tồn tại; test hiện 246 OK** | Mục 3.3, 5.7 | `reports/gold_load/reconcile_20261109_125328_sample.json`, `reconcile_20261111_200739_sample.json`, `tests/test_gold_load.py` |
| Đo và mô phỏng 6 sửa dữ liệu trước khi chạy lại Silver (tên, hãng, model nhiều mã, nhóm hàng, vùng xuất xứ; 23/11) | **Đã đo/mô phỏng chỉ đọc; chờ chủ dự án duyệt từng mục** | Mục 5.11 | `reports/silver_rerun_prep/` |
| Chạy lại Silver trên Bronze mới (23/11): An Phú, cờ `manufacturer_nhieu_hang`, cờ `model_nhieu_ma`, nhóm hàng dự phòng | **Đã áp và chạy Silver** (run `20261123_125221_299319`); `--sample 24` đạt; 266 test OK; **Gold CHƯA nạp từ Silver mới** (chủ dự án chạy trên Windows) | Mục 5.12 | `reports/silver_rerun_prep/compare_run.md`, `tests/test_silver_rerun_2311.py` |
| Tầng loại hàng: luật nháp, mô phỏng, mẫu soát, đối chiếu `vidu.xlsx` (23/11) | **Đã soạn và mô phỏng chỉ đọc; chờ chủ dự án duyệt**; bản nháp đã được thay bằng v2 (mục 5.14) | Mục 5.13 | `reports/loai_hang_v1/REPORT.md`, `config/loai_hang_rules_draft.csv`, `tests/test_loai_hang_rules.py` |
| Loại hàng v2 vào Gold: họ hàng + trục thuộc tính, tên hiển thị, nhóm nước sản xuất, công cụ rà danh mục (23/11) | **Đã viết, chạy mẫu `--sample 24` (42/42), 317 test OK; Gold đã nạp lúc 18:37 bằng mã v2 (33/33); v3 sửa tiếp ở mục 5.16** | Mục 5.14 | `src/loai_hang.py`, `src/display_names.py`, `sql/gold/03_loai_hang.sql`, `config/loai_hang_*.csv`, `reports/loai_hang_v1/REPORT_v2.md`, `reports/tra_danh_muc/check_quotes.py` |
| Loại hàng v3: danh từ đầu, mã Latin có dấu, combo, vai trò, tên hiển thị (23/11) | **Đã viết, 339 test, `--sample 24` 42/42; chưa nạp Gold đầy đủ; chưa duyệt** | Mục 5.16 | `src/loai_hang.py`, `src/display_names.py`, `config/loai_hang_{tu_mo_dau,dau_danh_tu,tu_viet}.csv`, `reports/loai_hang_v1/REPORT_v3.md` |
| Loại hàng v7: luật lệch giá, ràng buộc "tên hứa thì luật đòi", khớp cụm dài nhất, mục `acc:` (06/12) | **Đã viết, 448 test, `--sample 24` 34/34; số đo trên toàn Silver 06/12 bằng DuckDB; chưa nạp Gold đầy đủ; nhãn AI chưa duyệt** | Mục 5.22 | `reports/loai_hang_v1/REPORT_v7.md`, `src/loai_hang_gia.py`, `src/loai_hang_hua.py`, `tests/test_loai_hang_v7.py` |
| Tên hiển thị v2: hãng, model, tên sản phẩm; ba dạng gốc/hiển thị/tìm kiếm (07/12) | **Đã viết, 498 test, `--sample 24` 42/42; số đo trên toàn Silver 06/12 bằng DuckDB; chưa nạp Gold đầy đủ; nhãn AI chưa duyệt** | Mục 5.23 | `reports/display_names_v2/REPORT.md`, `src/display_clean.py`, `tests/test_display_clean.py` |
| Khảo sát định hướng bệnh viện (danh mục, độ tin cậy giá theo nhóm, xuất xứ, crawler; 17/11) | **Đã đo chỉ đọc**; chưa quyết thiết kế | Mục 5.10 | `reports/hospital_orientation/REPORT.md` |
| Tầng 3 giá: `price_flag`, `mv_gia_san_pham`, view `v_tra_cuu_gia` | **Đã viết và ĐÃ NẠP ĐẦY ĐỦ** (22/22; `price_flag` không còn NULL, `v_tra_cuu_gia` 206.205 dòng); `nhom_phan_tan` chưa làm | Mục 5.9 | `sql/gold/02_tang3.sql`, `reports/tang3/` |
| `etl.etl_run_log`, `run_pipeline.py`, `scripts/run_pipeline.ps1` | **Đã viết và chạy thật trên Windows 29/11** (404 test; hai lượt `success`); chưa có lượt do lịch tự kích hoạt | Mục 5.19 | `src/run_pipeline.py`, `sql/gold/04_etl_run_log.sql`, `reports/run_pipeline/REPORT.md` |
| Dashboard Power BI (5 trang) | **Đã dựng và kiểm trên Gold 11/12** (đối chiếu SQL 28/28 khối); làm mới bằng tay | Mục 4.2 | `docs/powerbi_guide.md`, `reports/powerbi_check/` |
| Đăng ký Task Scheduler, trang hỗ trợ lập giá gói thầu | **Chưa làm**; hạn nộp cuối 12/2026 | Mục 3.7 | `docs/gold_design.md`, `docs/gold_setup.md` mục 3c |
| Contracts Silver, OLAP | Kế hoạch | Mục 4 | `docs/project_context.md` |

### Chưa có bằng chứng / biết là hạn chế

- Đường dẫn checkpoint vẫn lưu kiểu Windows (`D:\...`); từ 26/10 `resolve_checkpoint_path()` ánh xạ sang `/project/data/...` nên Silver chạy được trong Docker (đã chạy toàn bộ). Chủ dự án đã duyệt giữ hàm này; có `tests/test_checkpoint_path.py` (23/10 từng hoàn tác một resolver khác chưa duyệt).
- Độ bao phủ (coverage) ≠ độ chính xác: `extracted_single`/`auto_corrected` của origins và units (quy tắc nhãn O1 mới chỉ xem 20 dòng mẫu), và độ chính xác của `comparison_key` chỉ mới đo trên mẫu 150 dòng (xem `docs/report_facts.md`); cả 115 cụm alias (kể cả 45 cụm gắn cờ) đã được chủ dự án soát và xác nhận đúng; kết quả đo identity là deterministic chứ chưa kiểm chứng nghiệp vụ.
- Chưa làm (hướng phát triển): quy đổi ml/lít, g/kg; ~100.000 dòng xuất xứ cấu trúc dài; ghép `soLuuHanh` với dữ liệu Bộ Y tế; cờ giá ở Gold.
- Nguyên nhân thiếu hãng/model ở ~30% dòng (tập trung 8/2023–1/2024): chủ dự án xác định do nguồn chứ không do crawler, nhưng phương pháp kiểm tra chưa ghi trong repo (xem `docs/data_rules.md`, "Giới hạn nguồn dữ liệu").
- Quy tắc "đơn vị đã chuẩn hóa" (accepted/mapped/package_parsed, loại auto_corrected) cho `identity_tier` đã được chủ dự án xác nhận.
- Gold: **đã nạp đầy đủ 15/11** (mục 5.7). Các con số "số dòng chiều" ở mục 3 là số **đếm từ Silver ngày 12/11 (run `20261031_222552_210629`, 222.665 key)**, cũ hơn số đã nạp: chiều và fact thật ở mục 5.7 (`dim_san_pham` 206.206 từ Silver run `20261115_184419_043679`). Chưa kiểm: Power BI Desktop nối PostgreSQL, Tầng 3 giá (`price_flag` NULL).
- Lệch số cần biết: từ 15/11 Silver là run `20261115_184419_043679` (identified 642.858, **206.205** `comparison_key`); các mục 2.3, 3 và 5.1–5.3 phía dưới còn trích số của run `20261031_222552_210629` (222.665 key) hoặc số mô phỏng, đó là số của run trước/mô phỏng và được ghi rõ ở từng chỗ. Số mới nhất: `docs/report_facts.md`, 5.4.
- Đã có bằng chứng (không còn là hạn chế): số liệu donGia vs donGiaDuThau có script và output trong `reports/bronze_price_fields/` (26/10).

---

## Mục 1 — Bronze: thu thập dữ liệu thô (crawl)

### Bài toán và vai trò trong đồ án

Toàn bộ phân tích giá về sau dựa trên dữ liệu thu được từ cổng Mua sắm công. Bronze là "kho thô trung thực": mỗi dòng JSON là đúng thứ API trả về, không sửa trường, không đổi tên. Nếu crawl thiếu hoặc ghi sai, Silver không thể cứu được. Mục tiêu: lấy đủ kết quả công khai kết luận trúng thầu thiết bị/vật tư y tế từ 01/01/2023 đến hôm qua, có khả năng chạy lại/tiếp tục khi bị ngắt.

### Nguồn và payload (đã xác minh trong `src/equipments_crawl.py`, `config/payload_template.json`)

- Endpoint: `POST https://muasamcong.mof.gov.vn/o/egp-portal-winning-bid-data/services/smart/search_prc`.
- Index: `es-smart-pricing`; payload là danh sách query trong `config/payload_template.json`.
- Bộ lọc đang dùng cho thiết bị y tế (từ file template):
  - `ngay_dang_tai_kqlcnt`: khoảng ngày phát hành kết luận, `from` = `T00:00:00.000Z`, `to` = `T23:59:59.059Z` — code ghi đè bằng khoảng của chunk hiện tại (`edit_payload()`).
  - `type` = `["HANG_HOA"]`; `tab` = `["THIET_BI_VAT_TU_Y_TE"]`.
  - `matchFields`: ten_thiet_bi, ma_hs, xuat_xu, ma_tbmt, ky_ma_hieu, nhan_hieu, hang_san_xuat.
- `pageSize` trong template là 50 nhưng bị ghi đè lúc chạy thành `PAGE_SIZE = 2500` (`make_payload()`).

### Giới hạn 10.000 kết quả và cách xử lý (đã xác minh)

- Tổng số kết quả của một khoảng ngày đọc từ `data["agg"][0]["buckets"][0]["docCount"]` (`get_total()`).
- API chỉ trả tối đa `MAX_RESULTS = 10000` kết quả cho một truy vấn (`request_page`, `crawl_recursive`).
- Nếu tổng trong khoảng ≤ 10.000: phân trang bình thường, mỗi trang 2500 dòng (`number_of_pages = ceil(total/2500)`), mỗi trang ghi nối vào file chunk.
- Nếu tổng > 10.000: **chia đôi khoảng ngày theo ngày giữa** (`mid_date`) rồi crawl đệ quy hai nửa (`crawl_recursive`), đến khi mỗi mảnh ≤ 10.000.
- Nếu **một ngày đơn lẻ** vẫn > 10.000: raise lỗi "need another partition field" — tức là nếu xảy ra thì cần đổi cách phân vùng, code không tự xử.
- Giãn cách: `time.sleep(2)` trước mỗi request, `time.sleep(1)` giữa các chunk; `Retry` tổng 3 lần, backoff 1, bắt 429/500/502/503/504 (`create_session()`).
- SSL riêng: `EGPAdapter` đặt `DEFAULT:@SECLEVEL=1` vì máy chủ dùng tham số DH nhỏ; đây là workaround có chủ đích, **không** phải `verify=False`.
- Ký tự đặc biệt của cổng: host cũ từng 302-redirect sang domain mới và POST thành GET → 405; code in debug redirect để chẩn đoán (`request_page`, `debug_response`).

### Chunk ngày và tổ chức file Bronze (đã xác minh)

- `CHUNK_RANGE = 8`: khoảng 8 ngày, `date_partition()` đảm bảo chunk không vượt ranh giới tháng (chunk cuối tháng ngắn hơn). Kết quả cho tháng 31 ngày: 1–8, 9–16, 17–24, 25–31.
- `CRAWL_START = "2023-01-01"`; `CRAWL_END` = hôm qua (`date.today() - 1 ngày`); `round_date()` làm tròn điểm bắt đầu/kết thúc về biên chunk.
- File: `data/bronze/equipments/year_YYYY/month_M/equipments_{start}_{end}.jsonl`; mỗi dòng một JSON (một hàng hóa trong một kết quả trúng thầu), `ensure_ascii=False`.
- Ghi qua file tạm `.tmp` rồi `replace()` — tránh file dở dang bị coi là hoàn chỉnh.

### Checkpoint: lưu gì, chạy tiếp thế nào (đã xác minh)

- File `config/equipments_checkpoint.json`, cấu trúc `{"completed": {key: {...}}}` với key `"{start}_{end}"`.
- Mỗi mục lưu: `path` (đường dẫn tuyệt đối — hiện lưu đường dẫn Windows), `rows` (số dòng), `coverage {start, end}`, `closed` (True khi chunk đã crawl đến đúng ngày kết thúc chunk).
- Khi chạy lại: nếu chunk đã `closed`, file tồn tại, path khớp và **số dòng trong checkpoint bằng tổng docCount hiện tại** → bỏ qua (skip); nếu path lệch → raise; nếu rows lệch → cảnh báo và crawl lại chunk đó. Nhờ vậy bị ngắt giữa chừng chỉ cần chạy lại là tiếp tục.
- Lookback: `LOOKBACK_CHUNK = 2` — 2 chunk cuối cùng **luôn** được crawl lại (`force_refresh`) vì dữ liệu mới có thể được cổng cập nhật muộn cho những ngày gần đây.
- Checkpoint được lưu qua `.tmp` rồi `replace()` (nguyên tử).

### Kiểm tra độ đầy đủ đã làm (đã xác minh) và hạn chế

- Trong lúc crawl: số dòng thực ghi vào file phải bằng `docCount` của chunk, lệch là raise (`crawl_chunk`).
- Khi chạy lại: đối chiếu `saved["rows"]` với tổng hiện tại.
- **Hạn chế**: chưa có kiểm tra độc lập kiểu "quét toàn bộ dải ngày, phát hiện ngày nào thiếu file / tổng lệch" ngoài hai cơ chế trên; chưa có bảng đối chiếu tổng toàn tập sau mỗi lần chạy ngoài dòng log tổng.

### Quy mô đã xác minh (nguồn ghi kèm)

- Thiết bị: **183 file, 1.001.706 dòng** — log `logs/equipments_crawl_20261018_122623.log` (18/10 12:34, "Tổng số dòng đã có: 1001706"); số 183 file kiểm tra lại bằng `find` ngày 23/10 trong container.
- Hợp đồng: 113 file, 77.226 dòng (đọc toàn bộ trong phân tích 20/10 — `docs/progress.md`, `reports/contracts_progress/`). Script `src/contracts_crawl.py`: `PAGE_SIZE = 100`, `CRAWL_START = "2024-01-01"`, lookback 2 chunk, kiểm tra pageSize máy chủ trả về có khớp `PAGE_SIZE` và metadata phân trang có khớp số trang (lệch là raise).
- Nhà đầu tư: thư mục theo snapshot `data/bronze/investors/snapshot_date=2026-10-11/` và `snapshot_date=2026-10-18/`, mỗi snapshot một `investors.jsonl`; `src/investors_crawl.py`: `PAGE_SIZE = 10`, lọc `roleType.in=["NDT", "NDTPER"]`.

### Hiểu biết về dữ liệu thô (chỉ ghi điều đã đo)

- **donGia vs donGiaDuThau** (đo toàn bộ Bronze bằng `reports/bronze_price_fields/check_price_fields.py`, 26/10; trùng số chủ dự án đo 23/10; output `check_price_fields_output.json`):
  - 603.207 dòng chỉ có `donGia`; 396.934 dòng có cả hai và **bằng nhau 100%**; **1.565 dòng** thiếu cả hai; **không dòng nào** có `donGiaDuThau` mà thiếu `donGia`.
  - Kết luận của dự án: dùng `donGia` làm trường giá; `donGiaDuThau` không thêm thông tin.
- **Quan sát từ một dòng mẫu** (dòng đầu file `equipments_2025-10-01_2025-10-08.jsonl`, 23/10; **chưa đo toàn bộ**, chỉ minh họa):
  - Bản ghi có 28 trường: id, maTbmt, maCdt, tenCdtBmt, tenThietBi, kyMaHieu, nhanHieu, hangSanXuat, chungLoai, maHs, xuatXu, donViTinh, cauHinh, namSanXuat, soLuuHanh, khoiLuongDouble, donGia, donGiaDuThau, ngayDangTaiKqlcnt, ngayBanHanhQuyetDinh, winningCode, winningName, diaDiem, soNhaThauThamDu, soQuyetDinh, bidForm, type, tab.
  - `nhanHieu` ở mẫu này là "NTM-MED" (giá trị kiểu thương hiệu); nhưng ở các dòng khác có thể là tên sản phẩm (quan sát từ đo Silver trước đây: "Lyphochek Assayed Chemistry Control, Level 1") — cột này đa nghĩa, chưa khẳng định cách dùng duy nhất.
  - Quy cách đóng gói có thể nằm ở `cauHinh` (ví dụ "Hộp 12 x 5 ml") chứ không chỉ ở `donViTinh` — quan sát từ mẫu và từ dữ liệu Silver (`brand_raw` chứa mô tả đóng gói trong báo cáo identity 20/10).
  - `winningCode`/`winningName` là **danh sách** (mẫu: `["vn0107512970"]` / `["CÔNG TY CỔ PHẦN CÔNG NGHỆ Y TẾ VIỆT ĐỨC"]`); `diaDiem` là danh sách dict (`provCode`, `provName`, ...).
- Biết trước từ handover (chưa tự đo lại): `kyMaHieu` = model; `xuatXu` có thể là quốc gia, thương hiệu + quốc gia, hoặc mô tả dài; `districtName` trong `diaDiem` có thể chứa tên cấp phường.

### Quyết định quan trọng và phương án đã bỏ

- Chia ngày 8 ngày/khối, chạy đệ quy khi vượt 10.000 — phương án đã bỏ: chỉ phân trang bình thường (sẽ mất dữ liệu khi khoảng nào vượt 10.000).
- Ghi thẳng file đích — đã bỏ, dùng `.tmp` + kiểm số dòng + replace để file không hoàn chỉnh không lọt vào checkpoint.
- Bỏ qua chunk đã xong không xét số dòng — đã bỏ: phải đối chiếu `rows` với tổng hiện tại, tránh skip nhầm khi dữ liệu cổng thay đổi.
- SSL: hạ `SECLEVEL` có chủ đích; phương án bỏ là `verify=False` (mất kiểm tra chứng chỉ).

### Ví dụ đời thường

Crawl giống việc chụp ảnh kho hàng của một chuỗi cửa hàng: "chụp cả 3 năm" là quá lớn cho một khung hình (giới hạn 10.000), nên chụp theo lô 8 ngày; lô nào chụp được 2 trang thì ghép lại; nếu một ngày đông khách quá khung hình thì chụp tách sáng/chiều. Sổ tay checkpoint ghi "lô nào đã chụp, bao nhiêu hàng" để cúp điện chụp lại được từ chỗ dừng, và 2 lô cuối luôn chụp lại vì hàng mới có thể về muộn.

### Hạn chế

- **Crawl đang tạm dừng** (theo chủ dự án, trang nguồn đã yêu cầu đăng nhập; chưa có bằng chứng trong repo, chưa kiểm). Bronze thiết bị dừng ở `published_date` 2026-10-17; code crawler không có phần xử lý đăng nhập.
- Checkpoint vẫn lưu đường dẫn Windows; Silver đọc được nhờ `resolve_checkpoint_path()` (26/10), còn crawler chưa được kiểm tra chạy lại trong Docker.
- Một ngày > 10.000 dòng làm crawler dừng (chưa có phân vùng phụ theo trường khác).
- Chưa có audit độc lập toàn tập (trùng dòng giữa 2 lần lookback, ngày khuyết).
- Nguồn thiếu trường hãng/model: ~30,10% toàn tập (301.497 dòng) không có hãng và model; trong giai đoạn 8/2023–1/2024 tỷ lệ này là 99,76% (161.181/161.567 dòng theo `published_date`), ngoài giai đoạn đó 16,70%. Đo lại theo tháng ngày 12/11 (`reports/key_fragmentation/hang_model_by_month.csv`): thiếu gần hết suốt 2023 và 2024-01/02, rồi tăng dần đến ~92% có hãng ở 2024-09 và ≥98% từ 2024-10; số 8/2023–1/2024 ở trên chỉ là một phần của giai đoạn thiếu. Chủ dự án xác định đây là hạn chế của nguồn (không phải lỗi crawler); phương pháp kiểm tra chưa ghi trong repo (`docs/data_rules.md`, "Giới hạn nguồn dữ liệu").

### Câu hỏi hội đồng có thể hỏi (kèm gợi ý trả lời)

1. **"Vì sao phải chia nhỏ theo ngày 8 ngày mà không crawl cả 3 năm một lần?"**
   *Gợi ý*: API giới hạn 10.000 kết quả mỗi truy vấn; 3 năm có hơn 1 triệu dòng nên phải chia. Chọn 8 ngày cho khớp ranh giới tháng (4 khối/tháng) và đủ nhỏ để ít khi vượt 10.000; khi vẫn vượt thì chia đệ quy theo ngày giữa.
2. **"Nếu crawl bị ngắt giữa chừng thì sao?"**
   *Gợi ý*: checkpoint lưu mỗi chunk đã xong (path, số dòng, coverage, closed); chạy lại sẽ skip chunk khớp số dòng và crawl lại chunk thiếu; 2 chunk cuối luôn crawl lại (lookback) vì dữ liệu muộn.
3. **"Làm sao tin dữ liệu crawl đủ?"**
   *Gợi ý*: mỗi chunk đối chiếu số dòng ghi với tổng docCount API; khi chạy lại đối chiếu checkpoint với tổng hiện tại; tổng toàn tập khớp giữa log crawl và log Silver (1.001.706). Còn thiếu: audit độc lập toàn tập (đo donGia đã có artifact ở `reports/bronze_price_fields/`).

### Câu hỏi tự kiểm tra

1. Tổng kết quả đọc từ trường nào của response? Nếu vượt 10.000 thì code làm gì?
2. Điều kiện để một chunk được "skip" khi chạy lại?
3. `donGia` và `donGiaDuThau` khác nhau thế nào trong dữ liệu thực?

### Gợi ý đáp án (để riêng cuối mục)

1. `data["agg"][0]["buckets"][0]["docCount"]`; vượt 10.000 → chia đôi khoảng ngày theo `mid_date` và crawl đệ quy hai nửa; một ngày đơn > 10.000 → raise.
2. Chunk `closed`, file tồn tại, `path` khớp path kỳ vọng, và `saved["rows"] == docCount` hiện tại; lệch path → lỗi, lệch rows → crawl lại.
3. `donGia` có ở 1.000.141 dòng (1.001.706 − 1.565 thiếu cả hai); `donGiaDuThau` chỉ có 396.934 dòng và luôn bằng `donGia` (đo toàn bộ 26/10) → dự án dùng `donGia`.

---

## Mục 2 — Silver: làm sạch và chuẩn hóa

### Bài toán và vai trò trong đồ án

Bronze giữ nguyên payload, nên một bản ghi có đủ mọi kiểu "bẩn": text lẫn ký tự lạ, ngày giờ lẫn timezone, số dạng chuỗi, danh sách nhà thầu nhét trong một ô. Silver biến mỗi dòng Bronze thành bản ghi có schema cố định (Arrow/Parquet), giữ **luôn cột raw** để truy ngược, và gắn cột trạng thái (`*_status`, `*_rule`) cho từng lớp chuẩn hóa. Nguyên tắc lớn: không suy diễn khi không có bằng chứng (không tự tạo giá, không tự chia số lượng theo quy cách, không làm tròn lặng lẽ).

Điểm vào: `python src/equipments_silver.py`. Kết cấu chính (đã xác minh trong code): `FIELD_MAP` ánh xạ trường Bronze → cột Silver; `clean_text()` (NFC + gộp khoảng trắng + chữ thường) cho text chung; `clean_text_preserve()` cho `model` (giữ hoa/thường, dấu câu, số 0 đầu, khoảng trắng nội bộ); `parse_decimal()` (Decimal precision 38 / scale 15, không làm tròn lặng lẽ); `parse_datetime()` (giờ không timezone hiểu là giờ Việt Nam +07, có offset đổi về +07 rồi lưu local naive; `published_date`/`decision_date` dạng date32); mảng raw lưu chuỗi JSON không explode; output Parquet theo chunk + `equipments.csv` 10.000 dòng gần nhất + báo cáo JSON/log mỗi chunk.

Ví dụ đời thường: dán nhãn kho ở mục 0 — Silver là trạm dán nhãn: mỗi kiện (dòng Bronze) được đọc, gán mã kệ (schema), ghi "dán sai thì ghi chú vào biên bản" (cột status/rule) chứ không vứt hàng; tem gốc (cột raw) vẫn giữ để đối chiếu.

### 2.1 Đơn vị tính (units)

*(Nội dung giữ từ mục cũ, đã sắp lại)*

**Bài toán**: `donViTinh` ghi lộn xộn ("hộp", "hộp (10 cái)", "test", "ml", "cái"...). Cộng "hộp" với "cái" là vô nghĩa. Mục tiêu: trạng thái từng dòng + `unit_standard` + quy cách (`package_unit`, `package_content_amount`, `package_content_unit`).

**File và hàm (đã xác minh)**: `src/equipment_normalization/units.py` — `load_rules()`, `standardize_unit(unit)`, `auto_correct_unit(unit)` (SequenceMatcher), `parse_packaging()`, `normalize_unit_fields(unit)`; `config/units_rules.json` — `unit_aliases`, `accepted_units`, `review_units`, `invalid_units`, `packaging_pattern`, `packaging_content_unit_map`, `unit_typo_threshold = 0.85`. Quy tắc và số liệu chuẩn: `docs/data_rules.md`, mục "Chuẩn hóa đơn vị đo lường".

**Luồng**: missing → invalid → needs_review → alias (`mapped`) → accepted → auto_corrected (chỉ token toàn chữ cái, điểm > threshold, không hòa) → unmapped; sau đó `parse_packaging()` áp regex `packaging_pattern` trên `unit_standard` (hoặc giá trị đơn vị gốc đã làm sạch nếu standard rỗng nhưng status không phải invalid/needs_review); status invalid/needs_review → packaging `skipped_unit_status`. **Từ 31/10**: nếu quy cách parse được thì `unit_standard` = package (vd "hộp"), `unit_status` = `package_parsed` (coi là đã chuẩn hóa) và cột `unit_compare` = "hộp 100 test"; không có quy cách thì `unit_compare` = `unit_standard`. `comparison_key` dùng `unit_compare`, nên "hộp 100 test" và "hộp 300 test" là hai khóa khác nhau.

**Ví dụ** (đã chạy bằng code thật; `tests/test_rules_tuning_v2.py`): `"Hộp (24 test)"` → `unit_status=package_parsed`, `unit_standard="hộp"`, `unit_compare="hộp 24 test"`; `"chai/4L"` → `"chai 4 lít"`; `"Chiếc"` → mapped `"cái"`; `"Xấp"` → mapped `"tập"`; `"Vĩ"` → mapped `"vỉ"`. Số liệu thật (run `20261031_112520_812384`): accepted 951.852; mapped 27.286; package_parsed 3.641; auto_corrected 53; unmapped 17.551; needs_review 751; missing 453; invalid 119 → chuẩn hóa **98,1158%** (run 26/10: 97,6784%, các bản trước ghi 97,67% là làm tròn xuống).

**Quyết định và phương án bỏ**: fuzzy bằng `difflib.SequenceMatcher` thay vì thư viện ngoài; từ chối auto-correct giá trị chứa số/dấu (tránh sửa nhầm quy cách); không tự suy hệ số quy đổi (bằng chứng chưa có — ràng buộc của chủ dự án). Đợt 31/10 (bảng "Quyết định đã chốt" trong `project_context.md`): gộp các đơn vị đồng nghĩa có bằng chứng giá (chiếc→cái, cặp→đôi, xấp/tệp→tập, tấm→tờ), nhưng **không** gộp cuộn/khoanh (khác loại hàng) và **không** quy đổi ml/lít, g/kg (tỷ lệ giá ≈ 1/1000 là quan hệ hệ số, không phải đồng nghĩa).

**Hạn chế**: auto_corrected dựa điểm fuzzy, có thể chọn sai từ gần giống; packaging `not_parsed` không có nghĩa đơn vị sai; chưa sample-review độ chính xác auto_corrected; quy cách chỉ tách từ `donViTinh` (không từ `cauHinh`/`brand`), dạng nhiều số không xử lý; ml/lít và g/kg chưa quy đổi.

**Câu hỏi hội đồng**: (1) "98,12% nghĩa là gì?" — 982.832/1.001.706 dòng được gán đơn vị chuẩn hợp lệ; bao phủ ≠ chính xác, auto_corrected chỉ 53 dòng và chưa soát tay. (2) "Vì sao không suy 'hộp (10 cái)' = 10 đơn vị?" — quy tắc nghiệp vụ cần bằng chứng; regex chỉ trích xuất quy cách để phân biệt "hộp 10 cái" với "hộp 100 cái" trong khóa so sánh, không tự nhân chia giá. (3) "Vì sao invalid/needs_review không parse quy cách?" — tránh ghép thông tin từ giá trị đã coi là không đáng tin.

### 2.2 Xuất xứ (origins)

*(Nội dung giữ từ mục cũ)*

**Bài toán**: `xuatXu` phức tạp — nước, tổ chức + nước, mô tả dài, `\r\n`. Mục tiêu: `origin_standard`, `origin_status`, `origin_rule`, `origin_candidates`, `origin_reason`.

**File và hàm (đã xác minh)**: `src/equipment_normalization/origins.py` — `load_rules()`, `_normalized_with_offsets()` (NFC + chữ thường **giữ offset**), `_detect_prepared()`, `normalize_origin()`; `config/origin_rules.json` — 77 tên chuẩn, 75 alias (gồm cả tên tiếng Anh: germany, vietnam, usa...), `restricted_names`, `short_code_names` (`tq` chặn trong `tq123`), `typo_rules` (threshold 0,85, min_margin 0,10, ≥6 chữ, ≤4 từ), `candidate_rules` (decision_rule_ids: `country_first`, `manufacturer_country_suffix` v2, `organization_country_tail`, và từ 31/10 `origin_labeled`, `origin_territory_paren`; danh sách `review_terms_exempt_in_organization`, `territory_rules`). Quy tắc chuẩn: `docs/data_rules.md`, mục "Chuẩn hóa xuất xứ".

**Luồng**: chuẩn hóa giữ offset (phát hiện ranh giới `\r\n`) → tìm ứng viên → loại ứng viên bị chặn → cấu trúc đơn giản (`_simple_structure`) → typo có margin → quyết định cuối (exact/alias → accepted/mapped; pending → needs_review; scope_terms → scoped_origin; nhiều nước → **thử nhãn xuất xứ rồi quy tắc lãnh thổ**, nếu không được mới multiple_candidates; không ứng viên → unmapped). Với một ứng viên mà dính `review_terms`, **thử nhãn xuất xứ trước khi kết luận needs_review**.

**Ví dụ đã chạy (khớp ý định)**: `tq123` → unmapped; `acon biotech (hangzhou) co., ltd. trung quốc` → extracted_single/organization_tail_v1; `germany, roche diagnostics gmbh` → country_first_v1; `đức hoặc trung quốc` → needs_review; `máy chính: nhật bản / phụ kiện: trung quốc` → scoped_origin.

**Quy tắc nhãn xuất xứ (đợt 31/10, O1)** — `origins._labeled_origin`: tách chuỗi thành các đoạn (cùng cơ chế `_separators`); nếu một đoạn bắt đầu bằng nhãn "xuất xứ / nước sản xuất / country of origin / origin" và phần sau nhãn trong đoạn đó có **đúng một nước**, không có chữ "hoặc/không/trừ…", thì gán nước đó (`origin_labeled_v1`), kể cả khi các đoạn khác có chữ mô tả như "ký mã hiệu", "hãng sản xuất", "model". Áp cả cho dòng có hai nước (O1b), ví dụ `Hãng sản xuất: MTI Diagnostics GmbH/ Đức\r\nXuất xứ: Trung Quốc` → Trung Quốc (Đức là nước của hãng). Ví dụ thật: `Xuất xứ: Ấn Độ, Ký mã hiệu: SPL2347, Hãng sản xuất: Peters Surgical India` → ấn độ. Các quy tắc đi kèm: O2 (từ chung "công nghệ", "thiết bị"… không gây review khi nằm trong tên công ty: `Công ty cổ phần công nghệ Lavitec/Việt Nam` → việt nam), O3 (`TaiDoc Technology Corporation;Đài Loan (Trung Quốc)` → đài loan), O4 (alias `CH Sec` → séc, `Greece` → hy lạp).

**Ví dụ đời thường (tờ khai)**: muốn biết quê quán của một người, ta đọc ô "Quê quán" trên tờ khai; không thể vứt cả tờ khai chỉ vì ở ô khác có chữ "Họ tên" hay "Nơi làm việc". Quy tắc nhãn làm đúng như vậy: thấy ô "Xuất xứ:" có đúng một nước thì lấy, bỏ qua các ô khác. Nhưng nếu ô "Quê quán" ghi "Hà Nội hoặc Huế" thì vẫn không kết luận (chữ "hoặc" chặn quy tắc), và tờ khai không có ô "Quê quán" nào thì không đoán. Nhãn "chủ sở hữu" không phải ô quê quán nên không dùng.

**Số liệu thật** (run `20261031_112520_812384`): accepted 588.571; mapped 73.759; auto_corrected 1.062; extracted_single 151.440; multiple_candidates 13.650; scoped_origin 5.365; needs_review 150.877; unmapped 16.641; missing 341 → **81,3444%** (run 26/10: 77,3604%; 39.908 dòng đổi trạng thái: nhãn O1 31.686, O1b 5.853, O2 1.858, O3 465, O4 46). `extracted_single` là suy luận cấu trúc, chưa xác minh từ hồ sơ (coverage ≠ accuracy); quy tắc nhãn mới chỉ xem 20 dòng mẫu. Còn 100.144 dòng "có ứng viên nhưng cấu trúc chưa đủ" chưa xử lý (chuỗi dài kèm mã sản phẩm, ~29.000 dạng).

**Bài học quan trọng đã học (divergence 20/10, đã giải quyết)**: Silver đánh giá `origin_raw` (giữ `\r\n`), profile cũ dùng cột đã `clean_text` (mất ranh giới) → 18.265 dòng (1,82%) đổi trạng thái. Fix: profile cột `origin_raw`. Bằng chứng: `reports/origin_divergence/`; đối chiếu từng dòng sau fix: 0 mismatch.

**Câu hỏi hội đồng**: (1) "Vì sao giữ offset?" — ranh giới cấu trúc (`\r\n`) là bằng chứng; gộp trước sẽ mất. (2) "81,34% có đáng tin chưa?" — là độ bao phủ; độ chính xác chưa sample-review (quy tắc nhãn O1 mới xem 20 dòng mẫu). (3) "tq123 vì sao không ra trung quốc?" — mã ngắn nằm trong `restricted_names`/`short_code_names`, không có phân cách.

**Tự kiểm tra (đợt tối ưu quy tắc 31/10)**: (a) Vì sao quy tắc nhãn O1 bỏ qua `review_terms` ở đoạn khác nhưng vẫn dừng khi gặp "hoặc"/"không"? (b) Vì sao `package_parsed` được coi là đã chuẩn hóa, và nó làm `comparison_key` khác trước thế nào? (c) Vì sao cụm "mua tại" bị bỏ khỏi `reference_phrases` còn "chi tiết tại" thì giữ? *(Gợi ý: (a) nhãn xác định đúng ô cần đọc, còn "hoặc/không" làm nghĩa không chắc; (b) quy cách đã được tách thành số lượng + đơn vị rõ ràng, và khóa so sánh phân biệt "hộp 100 test" với "hộp 300 test"; (c) "mua tại" xuất hiện cùng tên hãng thật, "chi tiết tại" thì chỉ xuất hiện trong câu tham chiếu.)*

### 2.3 Định danh sản phẩm (identity) — 4 tầng

Sơ đồ 4 tầng (trạng thái ngày 31/10; **quy tắc chi tiết và số liệu chuẩn nằm ở `docs/data_rules.md`, mục "Định danh sản phẩm"** — đây chỉ là phần giải thích):

```
Tầng 1: chuẩn hóa từng trường (hãng, model, đơn vị, quy cách, xuất xứ)   [ĐÃ LÀM; đã tích hợp vào Silver 26/10, tối ưu quy tắc 31/10]
Tầng 2: ghép comparison_key theo bậc tin cậy (identity_tier)             [ĐÃ LÀM 26/10; dùng unit_compare từ 31/10]
Tầng 3: kiểm tra nhóm nghi lẫn (model quá chung, alias cần duyệt)        [model quá chung: cờ `is_generic_model` đã viết ở Gold, mới chạy mẫu; cờ giá CHƯA LÀM]
Tầng 4: đánh giá (độ phủ; độ chính xác qua lấy mẫu)                      [độ phủ đã đo (identified 64,18% ở run cuối); độ chính xác đã đo trên mẫu 150 dòng]
```

**Case study xuyên suốt (dữ liệu thật)**: dòng kẹp rốn trẻ sơ sinh — `hangSanXuat` "công ty cổ phần nhựa y tế việt nam" (và biến thể "công ty cp...", "ctcp...", "…việt nam/việt nam"), `kyMaHieu` "KR"; "TNT" là túi nước tiểu cùng hãng; "66300" là model Bio-Rad do OEM sản xuất. Qua các tầng:
- Tầng 1: token pháp nhân ("công ty", "cp", "ctcp", "cổ phần") cắt đúng vị trí; "việt nam" trong tên công ty không bị cắt vì không có dấu phân cách (phương án B đã chốt); alias duyệt "mpv" → "nhựa y tế việt nam"; `model_status("KR") = present`.
- Tầng 3: model "KR" có 76 cách ghi hãng thô (`manufacturer_raw`), ra **7 key hãng** ở v1.4 (trước gộp alias; `simulation_summary.json`) và còn **3 key hãng = 3 công ty** sau alias v1.5: `nhựa y tế việt nam` 354 dòng, `nhựa y tế sài gòn` 27 (có thể là công ty khác — không tự gộp), `tanaphar` 2 (`kr_tnt_keys.csv`). Cờ "model quá chung" (>= 3 key) không tính ở Silver mà ở Gold (`is_generic_model` trong `gold_load.py`, đã viết, mới chạy mẫu; mục 3.1).
- Tầng 4: độ phủ đã đo (bảng chéo accepted×present 655.141 dòng = 65,40%; identified 643.152 = 64,21% ở run trước lần chạy cuối; run cuối `20261031_222552_210629`: 642.858 = 64,18%); độ chính xác sau đó đã lấy mẫu (xem mục 0).
- Tầng 2 đã làm: dòng KR hội tụ về **5 `comparison_key`** (run 31/10): `nhựa y tế việt nam|kr|cái` 350, `nhựa y tế sài gòn|kr|cái` 27, `tanaphar|kr|cái` 2, `nhựa y tế việt nam|kr|bộ` 2, `nhựa y tế việt nam|kr|cây` 1. Trước 31/10 là 7 key vì `chiếc` bị coi khác `cái` (23 + 1 dòng); alias `chiếc`→`cái` đã gộp. Diễn biến KR: 76 cách ghi hãng thô → 7 key hãng (v1.4) → 3 key hãng (v1.5) → 5 comparison_key (31/10). `bộ` và `cây` giữ riêng vì khác đơn vị đếm (chưa chắc thì không gộp).

**manufacturer_key và model_status (tầng 1)** — quy tắc đầy đủ (luồng từng bước, token pháp nhân, trạng thái, placeholder) ở `docs/data_rules.md`, mục "Định danh sản phẩm". Ý chính để giải thích: chuẩn hóa **xác định** (không fuzzy) → cắt pháp nhân đúng vị trí → chỉ cắt quốc gia khi có dấu phân cách → alias do người duyệt áp cuối cùng; giá trị gốc không bao giờ bị sửa. Chi tiết quyết định: `docs/progress.md` (v1.3–v1.5) và bảng "Quyết định đã chốt" trong `docs/project_context.md`.

**Số liệu thật** (đo v1.5 trên run 26/10, `reports/identity_profile/summary.json`; số run 31/10 ở `docs/report_facts.md`): 43.463 giá trị hãng thô → 28.493 key trước cắt quốc gia → 23.760 key sau cắt → **23.502 key accepted** (giảm 45,33% so với giá trị thô); cắt quốc gia 132.771 dòng (mỹ 36.370, đức 13.022, việt nam 11.775...); country_only 10.090; OEM 23.355; alias áp 19.463 dòng. Model: present 688.248 (68,71%) → 172.912 match key; placeholder 10.146 (1,01%). Độ phủ top 100/500/2000 key: 38,85/66,68/86,95%. Model quá chung: 5.898 `model_match_key` (tiêu chí >= 3 key; đây là số model, không phải số dòng).

**Câu tham chiếu hồ sơ (31/10)**: một số ô hãng/model không ghi tên mà ghi "Tham chiếu bảng chào giá", "Chi tiết tại bảng phạm vi cung cấp". Trước đây chúng thành `manufacturer_key` giả và vẫn vào nhóm `identified`. Nay danh sách cụm trong `identity_rules.json` (`reference_phrases`) đánh dấu hãng là `needs_review` (699 dòng) và model là `placeholder` (724 dòng); dòng hãng-tham-chiếu nhưng có model thật rơi vào `pending`. Cụm "mua tại" bị bỏ vì bắt nhầm tên hãng thật ("Harris/ Mua tại Việt Nam"). Đây là ví dụ cho nguyên tắc "chỉ dùng danh sách cụm đã duyệt, không suy rộng; cụm nào bắt nhầm thì bỏ".

**Ví dụ đời thường**: (1) danh bạ — bỏ "công ty/corp" để gom "Minh", nhưng không tự đoán hai "Minh" là một người (không fuzzy, alias phải duyệt); (2) tên đăng nhập — "An.Nguyen" và "an nguyen" là một người, "an-nguyen" là người khác (model_match_key giữ dấu câu); (3) phong bì — "Nguyễn Văn A, Hà Nội" (Hà Nội là địa chỉ, cắt được) vs "Công ty Sữa Hà Nội" (Hà Nội là tên, không cắt) — hành vi v1.4 chỉ cắt quốc gia khi có dấu phân cách ngay trước tên nước.

**Hạn chế**: deterministic ≠ đúng nghiệp vụ; tên quốc gia ngắn ("anh") đứng sau dấu phân cách vẫn bị cắt (941 dòng ở mô phỏng mode B); quy cách trong `donViTinh` đã nằm trong `unit_compare` từ 31/10, còn quy cách trong `cauHinh`/`brand` thì `comparison_key` chưa gồm; độ chính xác tầng 4 đã lấy mẫu (xem `docs/report_facts.md`); script `simulate_country_cut.py` là lưu trữ v1.3, không chạy được.

**Gộp alias bằng Union-Find (v1.5)** — liên kết bằng chứng: `docs/progress.md` mục "Identity v1.5".
- Bài toán: người duyệt chấm từng CẶP (A~B, B~C) nhưng cần CỤM (A,B,C cùng một hãng) và mỗi key trỏ thẳng về một đích. Đầu vào: `alias_candidates_reviewed_v1.csv`; đầu ra: `alias_clusters.csv` + `config/manufacturer_aliases.json`.
- Ví dụ cây gia phả (minh họa, không phải dữ liệu): "An~Bình" và "Bình~Chi" được duyệt → ba người cùng một dòng họ dù An~Chi chưa ai chấm. Union-Find giữ mỗi người một "tổ tiên" (parent): `find` đi lên đến tổ tiên, `union` nối tổ tiên hai bên. Sau mọi cặp, những ai cùng tổ tiên là một cụm; chọn người đông nhất (key nhiều dòng nhất) làm đích.
- Ví dụ thật (chạy 25/10): 'gold tier medical instrument' (148 dòng), 'goldtier' (141), 'gold tier' (113), 'gold tier mic medical instrument' (106), 'goldtier medical instrument' (42), 'gold tier medical instrusments' (23) thành một cụm 6 member nhờ cạnh rank 106 (số liệu 25/10 sau sửa lỗi join-strip: 115 cụm, 143 alias; lỗi: ghép 's r o'→'sro' sau cắt nước phải cắt tiếp, nếu không còn key 'erba lachema sro') và các cạnh bắc cầu.
- Rủi ro: MỘT cặp duyệt nhầm nối hai cụm đúng thành một cụm to (hai công ty bị coi là một) và lan ra mọi member — vì vậy ghi đè rank 73/78/128 (fuzzy gợi ý sai: vital~ideal healthcare, asanus~signus, venusa~npa) và gắn cờ cụm >5 member hoặc khác từ đầu.
- Kiểm tra: không dây chuyền (đích không là nguồn), không xung đột với alias cũ — đã chạy, 0 lỗi. Tự kiểm tra: (a) vì sao gộp theo cụm thay vì áp từng cặp? (b) vì sao đích là key nhiều dòng nhất, và nhược điểm? (c) khi nào cụm bị gộp sai dù mọi cặp đều "đúng"? (gợi ý: bắc cầu qua key trung gian mơ hồ như 'ningbo').

**Tầng 2 — identity_tier và comparison_key (đã làm 26/10, `src/equipments_silver.py`: `derive_identity_tier`)**
- Bài toán: mỗi dòng cần biết "đủ tin để so sánh chưa". Đầu vào: manufacturer_status, model_status, unit_status/unit_compare; đầu ra: identity_tier + comparison_key.
- Luồng: identified (hãng accepted + model present + đơn vị accepted/mapped/package_parsed) → key = `manufacturer_key|model_match_key|unit_compare`; pending (hãng needs_review/country_only + model present) → chưa có key, chờ duyệt; unidentified còn lại.
- Ví dụ thật (đã chạy): "Công ty CP Nhựa Y tế Việt Nam" + "KR" + "Cái" → `nhựa y tế việt nam|kr|cái`, tier identified.
- Quyết định: đơn vị auto_corrected KHÔNG tính là chuẩn hóa (fuzzy chưa rà mẫu) → 29 dòng bị loại; tổng 11.989 dòng accepted×present không đạt điều kiện đơn vị. Kết quả: run trước lần chạy cuối (31/10, `20261031_112520_812384`) identified 643.152 (64,21%), unidentified 326.216 (32,57%); **run cuối `20261031_222552_210629`: identified 642.858 (64,18%), unidentified 326.510 (32,60%)** (294 dòng model chỉ dấu câu rời khỏi identified); pending 32.338 (3,23%) ở cả hai. So với run 26/10 (641.278): +2.633 dòng nhờ quy cách và alias đơn vị, −759 dòng do câu tham chiếu hồ sơ.
- Hạn chế: key chưa phân biệt quy cách nằm trong `cauHinh`/`brand`; key đúng cú pháp ≠ cùng sản phẩm (model chung như "kr" ở nhiều hãng cần cờ "model quá chung" ở Gold); model chứa `|` gây mơ hồ (16 dòng); chưa lấy mẫu độ chính xác (tầng 4).
- Tự kiểm tra: (a) vì sao đơn vị nằm trong comparison_key? (b) vì sao pending không có key dù có model? (c) khi nào hai dòng cùng key nhưng khác sản phẩm?

**Câu hỏi hội đồng**: (1) "Vì sao không fuzzy ngay?" — fuzzy tự do gộp sai rất khó truy vết; bước 1 chỉ làm deterministic + liệt kê ứng viên để người duyệt. (2) "65,40% accepted×present nghĩa là gì, 35% còn lại đi đâu?" — phần lớn là manufacturer trống (30,10% empty×empty) và model trống; không phải mất dữ liệu mà là thiếu trường ở nguồn. (3) "Vì sao chỉ cắt quốc gia khi có dấu phân cách?" — "Việt Nam" trong "Công ty CP Nhựa y tế Việt Nam" là tên pháp lý, không phải xuất xứ; chỉ cắt khi dấu phẩy/gạch cho thấy nó là phần địa chỉ (mode A cũ cắt tên nước "việt nam" ở 22.446 dòng so với 11.775 của mode B, gồm cả trường hợp "việt nam" là một phần tên công ty).

### 2.4 Nhóm hàng (product group)

**Bài toán**: gán mỗi dòng vào nhóm cấp 1 (Hóa chất/sinh phẩm, Vật tư y tế, Máy/thiết bị, Vật tư khác) và cấp 2 (N01–N09 của Phụ lục 01 TT 04/2017/TT-BYT, hợp nhất 14/VBHN-BYT 2025, cho Vật tư y tế).

**Thứ tự gán** (`src/equipment_normalization/product_groups.py`, khung ở `config/product_group_rules.json`): mã HS (hs) → từ khóa trong tên (keyword) → nhóm đa số của cùng comparison_key (key_majority, ≥ 60%, key ≥ 2 dòng đã gán) → chưa phân loại. Trong Vật tư y tế, từ khóa Phụ lục 01 thắng HS ở cấp 2.

**Ví dụ đời thường**: chia thư theo mã bưu chính trước; thư thiếu mã hoặc mã mơ hồ mới đọc địa chỉ; thư vẫn không rõ thì xem các thư cùng người gửi đã chia vào đâu. Để kiểm tra "người chia tay", dùng các thư có cả mã bưu chính lẫn địa chỉ rồi so hai cách: đó chính là so HS với từ khóa (nhất quán 94,25% ở cấp 2) — nhưng đây là độ nhất quán, chưa phải độ chính xác; độ chính xác cần mẫu soát tay (`product_group_sample.csv`).

**Hạn chế**: 19,21% dòng chưa phân loại (mục tiêu < 15% chưa đạt); 54,93% dòng thiếu maHs hợp lệ nên phụ thuộc từ khóa.

### 2.5 Các mục Silver khác

- **Truy vết**: mọi cột đều có bản raw; Parquet lưu `source_file`, source line/chunk để quay về Bronze.
- **Kiểm tra dữ liệu không hợp lệ**: `src/checkinvalid.py`, báo cáo `reports/invalid_numbers_detail.json`, `reports/check_invalid_numbers.log` (nội dung chưa review trong learning.md này).
- **Profiling**: `src/equipments_profile.py` (unit_*, origin_rule_report* dưới `reports/profiling/`); đã đổi profile input sang `origin_raw` (fix divergence).
- **Khảo sát định danh**: `src/equipments_identity_profile.py` (20/10) — 752.583 profile rows; kết luận đã liệt kê ở mục 0 bảng trạng thái.
- **Checkpoint Silver (hash input + rules, bỏ qua gated version)**: kế hoạch, chưa triển khai.

---

## Mục 3 — Gold: kho dữ liệu phân tích (đã viết code, đã nạp đầy đủ 15/11)

Mục này giải thích phần đã làm; thiết kế đầy đủ nằm ở [`docs/gold_design.md`](gold_design.md) (không chép lại ở đây), cách dựng và chạy ở [`docs/gold_setup.md`](gold_setup.md), bằng chứng theo ngày ở `docs/progress.md` (các mục 8/11, 9/11, 11/11). Ba mức độ được phân biệt xuyên suốt: **viết** (có code/file), **chạy mẫu** (chạy thật trên một phần Silver), **chạy đầy đủ** (toàn bộ 1.001.706 dòng). Hiện **chưa có phần nào của Gold được chạy đầy đủ**; schema `gold` chưa tồn tại trong PostgreSQL, chỉ có `gold_staging` chứa kết quả của lượt mẫu gần nhất (`--sample 24`).

| Phần | Mức hiện tại | Ghi chú |
|---|---|---|
| `sql/gold/01_schema.sql` | Đã viết; đã chạy trong mọi lượt `--sample` | Đã chạy đầy đủ 15/11 (xem 5.7) |
| `src/gold_load.py` | Đã viết; 31 test (hàm thuần) OK, toàn suite 179 test OK; chạy mẫu `--sample 5` (80 dòng) và `--sample 24` (25.041 dòng), cả hai đạt 18/18 điều kiện | Đã nạp đầy đủ trên Windows 15/11 và đổi tên `gold_staging` → `gold` (xem 5.7); số test hiện 237 |
| `config/reference/tinh_cu_moi.csv` | Đã sinh bằng script, 105 cặp (mã, tên), 0 cặp trống | Mã 411 do chủ dự án duyệt 9/11; các dòng còn lại khớp theo tên, chưa có ghi nhận soát toàn bộ |
| Tầng 3 giá (`price_flag`, `mv_gia_san_pham`, `v_tra_cuu_gia`) | **Đã viết, chạy mẫu và đã nạp đầy đủ** (xem 5.9) | `nhom_phan_tan` chưa làm |
| `etl.etl_run_log`, `run_pipeline.py`, `scripts/run_pipeline.ps1` | **Đã viết và chạy thật trên Windows 29/11** (mục 5.19) | |
| Task Scheduler (đăng ký), trang lập giá gói thầu | **Chưa làm** (báo cáo Power BI đã dựng, mục 4.2) | |

### 3.1 Star schema, grain và 8 bảng chiều

**Bài toán và vai trò trong đồ án**: Silver là một bảng phẳng hơn 1 triệu dòng. Để Power BI trả lời ba câu hỏi phân tích (chênh giá của cùng một sản phẩm; cơ cấu nhóm hàng; mức phụ thuộc nhà cung cấp) mà không phải tự viết join mỗi lần, cần một mô hình dễ lọc và dễ cộng: một **bảng sự kiện** (`fact_trung_thau`) nối với các **bảng chiều** (lược đồ sao, star schema). Gold chỉ tổ chức lại, thêm khóa và cờ; không sửa giá trị nào của Silver.

**Grain** (một dòng fact là gì): một dòng Silver, tức một mặt hàng trúng thầu trong một kết quả; `source_id` là `UNIQUE` và nối ngược về Silver/Bronze. Chọn grain mịn nhất để cộng lên mọi mức, và giữ cả dòng chưa định danh (D2) vì câu 2 và 3 cần mọi dòng.

**Tám bảng chiều**, mỗi bảng có một dòng `Không xác định` với khóa **-1** để khóa ngoại của fact không bao giờ trống. Cột giữa là số **đếm từ Silver ngày 12/11** (chỉ đọc, run cũ); cột cuối là số **đã nạp thật ngày 15/11** (`reports/gold_load/reconcile_20261115_191641.json`, đã gồm dòng -1; Silver run `20261115_184419_043679`):

| Bảng chiều | Khóa tự nhiên | Số dòng 12/11 (chưa tính dòng -1) | Đã nạp 15/11 (gồm dòng -1) |
|---|---|---|---|
| `dim_thoi_gian` | ngày đăng kết quả (`date_key` = yyyymmdd), lịch liên tục | 1.356 ngày (2023-01-31 → 2026-10-17) | 1.357 |
| `dim_don_vi_mua` | `maCdt` | 1.890 | 1.891 |
| `dim_san_pham` | `comparison_key` (chỉ dòng identified) | 206.205 (run 15/11; 222.665 ở run `20261031_222552_210629`) | 206.206 |
| `dim_hang` | `manufacturer_key` (chỉ trạng thái accepted) | 21.431 (run cũ) | 19.757 (19.756 accepted + 1) |
| `dim_nhom_hang` | (`product_group_l1`, `product_group_l2`) | 20 | 21 |
| `dim_xuat_xu` | `origin_standard` | 77 (187.038 dòng, 18,67%, không có xuất xứ chuẩn → khóa -1) | 78 |
| `dim_nha_thau` | mã nhà thầu (`winningCode`) | 2.711 | 2.712 |
| `dim_tinh` | tỉnh theo 34 tỉnh mới (+ 2 dòng đặc biệt Toàn quốc, Ngoài lãnh thổ Việt Nam) | 36 | 37 (34 tỉnh + Toàn quốc + Ngoài lãnh thổ + dòng -1; xem 3.4) |

Hệ quả của D2: 358.848 dòng fact (pending 32.338 + unidentified 326.510, 35,82%) có `product_key = -1`; chỉ 642.858 dòng identified trỏ vào `dim_san_pham`.

**Hàm và đoạn code cần hiểu** (`src/gold_load.py`): `build_dimensions()` dựng 7 chiều bằng truy vấn gộp trên Parquet; `build_products()` dựng `dim_san_pham` theo từng phần 50.000 dòng và **dừng** nếu một `comparison_key` có hơn một hãng/`model_loose`/`unit_compare`/`base_unit`; `mode_sql()` chọn **tên hiển thị = giá trị gốc phổ biến nhất** của mỗi khóa (hòa thì lấy theo thứ tự chữ); `base_key()` ghép `hãng | model_loose | base_unit` (D7); `is_generic_model()` bật cờ khi `model_loose` xuất hiện với từ 3 hãng trở lên.

**Ví dụ đời thường**: sổ bán hàng của một cửa hàng. Mỗi dòng hóa đơn là một dòng fact (grain); danh bạ khách, danh mục hàng, lịch ngày là các chiều. Dòng "Không xác định" giống ô "Khác" trong phiếu khảo sát: người điền không chọn được thì vẫn có chỗ ghi, thay vì để trống làm hỏng thống kê.

**Ví dụ dữ liệu thật (đã chạy mẫu, không phải toàn tập)**: một lượt chạy thử riêng trên 6 file Parquet giữa kỳ (41.361 dòng, `reports/gold_load/reconcile_20261108_225834_sample.json`) dựng được `dim_san_pham` 26.168 sản phẩm (+ dòng -1), trong đó 1.081 sản phẩm gắn `is_generic_model` và 0 sản phẩm có `base_key` rỗng; 3.647 dòng fact (= 2.077 pending + 1.570 unidentified) trỏ tới `product_key = -1`. Lượt này chạy bằng script tạm chọn file giữa kỳ, **không** qua tham số `--sample`, và trước khi duyệt mã 411.

**Hạn chế**: (1) (đã sửa 15/11, xem 5.6) `--sample N` từng lấy N file **đầu tiên**, mà các chunk đầu kỳ không có dòng identified (5 file = 80 dòng, 24 file = 25.041 dòng, **0 dòng identified**) nên không kiểm được `dim_san_pham`; nay lấy N file trải đều theo thời gian gồm file gần nhất, và kiểm tra bất biến Silver luôn chạy trên toàn bộ file; (2) tên hiển thị phổ biến nhất có thể không phải tên đúng; (3) `so_luong` không được cộng qua các đơn vị khác nhau; (4) hơn một phần ba dòng fact không có sản phẩm (khóa -1), nên mọi phân tích theo sản phẩm chỉ phủ 64,18% dòng.

**Tự kiểm tra**: (a) Grain của `fact_trung_thau` là gì và vì sao chọn mức đó? (b) Vì sao mọi bảng chiều đều có dòng khóa -1? (c) Khi nào "tên hiển thị = giá trị phổ biến nhất" gây hiểu nhầm?

### 3.2 Vì sao không dùng bảng cầu nối (kèm số đo)

**Bài toán**: một kết quả trúng thầu có thể có nhiều nhà thầu và nhiều địa điểm. Join thẳng sẽ nhân bản dòng (fan-out) và làm sai tổng; cách chuẩn là **bảng cầu nối** (bridge) có trọng số. Nhưng cầu nối làm mô hình phức tạp hơn, nên dự án **đo trước** xem dữ liệu thật có cần không (ràng buộc "kiểm tra cardinality trước khi tổng hợp").

**Số đo** (`reports/gold_prep/measure_bridges.py` → `REPORT.md`, `summary.json`; DuckDB đọc Silver run `20261031_222552_210629`; đo 8/11):
- Nhà thầu: 1.001.705/1.001.706 dòng có **đúng 1** mã (1 dòng NULL); 0 dòng có từ 2 mã; 0 dòng số mã ≠ số tên; 2.711 mã phân biệt. 61.058 dòng là liên danh nhưng nguồn vẫn chỉ ghi **1** mã.
- Địa điểm: 99 `provCode` thuộc hai hệ mã (65 mã 3 chữ số cho 719.123 dòng; 34 mã 2 chữ số cho 282.166 dòng; không dòng nào trộn hai hệ). Sau chuẩn hóa tên: 1 tỉnh 99,87% dòng, **từ 2 tỉnh 844 dòng (0,0843% dòng, 0,0182% giá trị ước tính)**, 0 tỉnh 417 dòng. 15.794 dòng có tỉnh lặp lại trong danh sách địa điểm (nhiều phần tử cùng một tỉnh). Theo số đo của script, cầu nối địa điểm sẽ có 1.002.165 cặp (dòng, tỉnh) phân biệt cho 1.001.706 dòng.

**Quyết định D3 (duyệt 8/11)**: không dùng cầu nối; `fact_trung_thau` nối thẳng `dim_nha_thau` và `dim_tinh`; dòng nhiều tỉnh lưu **tỉnh đầu tiên** trong `locations_raw` kèm cờ `nhieu_tinh` (844 dòng). Hàm `split_supplier()` lấy phần tử duy nhất của `supplier_codes_raw` và `supplier_names_raw`; nếu gặp từ 2 mã thì trả `multiple` (không chọn bừa) và đối chiếu sẽ **dừng** vì điều kiện "không có dòng nhiều hơn 1 mã nhà thầu". `province_summary()` lấy tỉnh đầu tiên và đếm số tỉnh mới phân biệt.

**Ví dụ đời thường**: sổ điểm danh lớp học. Hầu hết học sinh học đúng một lớp, nên không ai lập thêm một cuốn sổ "học sinh – lớp" riêng; chỉ vài em học hai lớp thì ghi lớp chính và đánh dấu sao. Nếu một ngày nhiều em học hai ba lớp thì lúc đó mới cần sổ phụ.

**Hạn chế**: (1) liên danh được tính như **một** nhà thầu, nên mức tập trung nhà cung cấp (câu 3) coi cả liên danh là một bên; (2) tỉnh đầu tiên không nhất thiết là nơi giao hàng chính; (3) số đo thuộc Silver hiện tại, nếu crawl lại hoặc nguồn đổi cấu trúc thì phải chạy lại `measure_bridges.py`.

**Tự kiểm tra**: (a) Fan-out là gì và nó làm sai tổng thế nào? (b) Dựa vào số đo nào mà bỏ bảng cầu nối? (c) Nếu một ngày nguồn bắt đầu ghi 2 mã nhà thầu trong một dòng thì pipeline phản ứng ra sao?

### 3.3 Luồng nạp: `gold_staging` → đối chiếu → đổi tên (`src/gold_load.py`)

**Bài toán**: nạp Gold sao cho Gold cũ vẫn phục vụ Power BI nếu lượt nạp mới hỏng, và sai lệch với Silver bị phát hiện chứ không lặng lẽ lọt vào. **Đầu vào**: Parquet Silver, `config/reference/tinh_cu_moi.csv`, `.env` (biến `PG*`). **Đầu ra**: schema `gold` trong PostgreSQL (chỉ khi đạt hết) và `reports/gold_load/reconcile_<thời điểm>.json`.

**Luồng** (mỗi lượt xóa và dựng lại toàn bộ, D6):
1. `check_silver_run()`: **mọi** file Parquet (kể cả khi `--sample`) phải chỉ có đúng run `20261031_222552_210629`, sai thì dừng.
2. Mở Silver bằng một *view* DuckDB trên danh sách file (không nạp toàn bộ vào RAM Python); `build_lookups()` áp hàm Python (`split_supplier`, `province_summary`) lên các **chuỗi JSON phân biệt**, không lên từng dòng.
3. `build_dimensions()` dựng 8 chiều trong DuckDB; `write_to_postgres()` chạy DDL (`split_schema_sql()` tách phần trước và sau dòng `-- @after_load`) rồi `INSERT` từng chiều vào `gold_staging`.
4. Fact nạp **theo lô** `--batch-files` file Parquet (mặc định 20): mỗi lô tra khóa ngoại trong DuckDB, đẩy sang bảng đệm `_fact_batch`, rồi `INSERT ... SELECT` ngay trong PostgreSQL. Chỉ mục khóa ngoại tạo **sau** khi nạp (nạp nhanh hơn).
5. `reconcile()`: 18 điều kiện ở chế độ mẫu, 20 ở chế độ đầy đủ (thêm hai số kỳ vọng 1.001.706 dòng fact và 222.665 sản phẩm): số dòng fact = số dòng Silver, mỗi `source_id` một lần, tổng `so_luong`/`don_gia` khớp chính xác (so bằng `Decimal`), không khóa ngoại NULL, số dòng các chiều, mọi mã tỉnh ánh xạ được, `gia_tri_uoc_tinh` đúng ở các dòng đủ điều kiện, `price_flag` còn NULL.
6. `swap_schemas()`: chỉ khi **chế độ đầy đủ và mọi điều kiện đạt**: một giao dịch `DROP SCHEMA gold CASCADE` + `ALTER SCHEMA gold_staging RENAME TO gold`. Không đạt thì `gold` cũ giữ nguyên và `gold_staging` được giữ để xem. `--sample N` **không bao giờ** đổi tên.

**Bộ nhớ và đo lường**: `memory_limit` và `threads` của DuckDB đặt bằng tham số hoặc biến `GOLD_MEMORY_LIMIT`/`GOLD_THREADS`; mặc định 1GB/2 luồng (an toàn cho sandbox), lượt đầy đủ trên Windows dùng `--memory-limit 4GB --threads 4`. Mỗi bước in thời gian và RAM đỉnh; lượt `--sample 24` (đã chạy) có RAM đỉnh 203,7 MB, tổng thời gian các bước 11,8 giây (`reconcile_20261111_200739_sample.json`).

**Ví dụ (đã chạy mẫu)**: `--sample 24` đọc 24 file (2023-01-01 → 2023-06-30), 25.041 dòng; điều kiện "số dòng fact = số dòng Silver" cho kỳ vọng 25.041 và thực tế 25.041; "mọi mã tỉnh ánh xạ được" đạt sau khi ghi đè mã 411 (trước đó trượt vì 163 dòng mã 411). Kết quả: `sample_reconcile_passed`, không đổi tên schema.

**Lỗi thật đã gặp và sửa trong lúc làm** (`docs/progress.md` mục 9/11): (1) `fact_id` NULL khi đẩy sang PostgreSQL (nay cấp tường minh rồi đặt lại bộ đếm); lượt đầy đủ thử ngày 8/11 theo kiến trúc cũ dừng đúng ở lỗi này, **không phải một lượt thành công** (`reconcile_20261108_224204.json`); (2) tổng `numeric` đọc về DuckDB thành DOUBLE làm lệch số lẻ, nay đọc dưới dạng chuỗi rồi so bằng `Decimal`; (3) nhân hai `DECIMAL(38,15)` trong DuckDB bị tràn, nên `gia_tri_uoc_tinh` được nhân phía PostgreSQL.

**Hạn chế**: (1) (đã khác từ 15/11) điều kiện 1.001.706 đã đạt khi nạp đầy đủ, điều kiện số key nay là 206.205 (222.665 là của Silver cũ); (2) bước đổi tên đã chạy thật trên `gold` ngày 15/11 (`swapped` true) nhưng vẫn không có test tự động; chú thích trong code nói đã thử trên schema tạm nhưng không còn script hay log kiểm trong repo; (3) 31 test chỉ phủ hàm thuần và đọc file (tách nhà thầu, tỉnh, `base_key`, `is_generic_model`, tách file DDL, chọn file Silver theo thứ tự chunk, kiểm `memory_limit`, đọc bảng ánh xạ tỉnh), không phủ luồng nạp vào PostgreSQL, `reconcile()` hay `swap_schemas()`; (4) "đối chiếu đạt" nghĩa là Gold **khớp Silver**, không phải Silver đúng nghiệp vụ; (5) RAM đỉnh trên Windows lấy từ `PeakWorkingSetSize`: lượt đầy đủ 15/11 ghi 1.028,6 MB và 83 s (ước 2–5 phút trước đó là ngoại suy, cao hơn thực tế); chưa đối chiếu độc lập với bộ đo của Windows.

**Ví dụ đời thường**: tòa soạn in nguyên một số báo mới mỗi sáng rồi mới đổi lên sạp, thay vì dán bản đính chính lên số hôm qua; máy in hỏng thì số hôm qua vẫn ở trên sạp. `gold_staging` là bản in thử; `gold` là sạp.

**Tự kiểm tra**: (a) Vì sao dựng trong `gold_staging` rồi mới đổi tên, thay vì ghi thẳng vào `gold`? (b) Vì sao tổng `don_gia` phải so bằng `Decimal` chính xác chứ không so số thực? (c) Khi nào "đối chiếu đạt" vẫn chưa đủ để tin Gold?

### 3.4 Ánh xạ tỉnh cũ → mới và quyết định mã 411

**Bài toán**: từ 2025 cả nước sắp xếp lại còn 34 đơn vị cấp tỉnh (Nghị quyết 202/2025/QH15), nhưng dữ liệu nguồn có **hai hệ mã** cùng lúc: 65 mã 3 chữ số (cũ) và 34 mã 2 chữ số (mới). Nếu không quy về một hệ thì cùng một địa bàn bị tách thành hai tỉnh khi phân tích theo khu vực.

**Đầu vào → đầu ra**: các cặp (`provCode`, `provName`) trong `locations_raw` (105 cặp phân biệt trên toàn Silver) → `config/reference/tinh_cu_moi.csv` (`ma_nguon`, `ten_nguon`, `he_ma`, `ten_tinh_moi`, `loai`, `can_cu`, `so_dong`). Script `reports/gold_prep/build_tinh_cu_moi.py` sinh file này; `gold_load.py` đọc bằng `load_province_map()`.

**Cách khớp**: so **tên** tỉnh nguồn với tên trong nghị quyết sau khi bỏ tiền tố (Tỉnh/Thành phố) và bỏ dấu (nguồn viết "Đăk Lăk", nghị quyết "Đắk Lắk"). Ví dụ thật trong file: mã `201` "Tỉnh Hà Giang" (7.470 dòng) và mã `211`/`08` "Tuyên Quang" cùng về "Tỉnh Tuyên Quang" (Điều 1 khoản 1); mã `711` "Tỉnh Bình Dương" (5.587 dòng) và mã `701`/`79` về "Thành phố Hồ Chí Minh" (khoản 16). Hai giá trị đặc biệt của nguồn (Toàn quốc 239 dòng, Ngoài lãnh thổ Việt Nam 232 dòng) có `loai` riêng; 417 dòng không có địa điểm trỏ tới khóa -1. Không đoán: tên không có trong nghị quyết thì để trống và liệt kê ở `reports/gold_prep/tinh_chua_xac_dinh.md`. Ghép ở **mức tỉnh** là đủ vì các sáp nhập năm 2025 gộp nguyên tỉnh.

**Quyết định mã 411 (chủ dự án duyệt 9/11)**: mã `411` "Tỉnh Thừa Thiên Huế" (9.566 dòng) ban đầu để trống vì nghị quyết 202 chỉ có "thành phố Huế" (không sắp xếp, mã `46`). Chủ dự án quyết 411 → "Thành phố Huế" (đúng chuỗi của dòng mã `46`), căn cứ Nghị quyết 175/2024/QH15 (thành lập thành phố Huế trên cơ sở toàn bộ tỉnh Thừa Thiên Huế, hiệu lực 01/01/2025). Quyết định nằm trong danh sách ghi đè có duyệt `DUYET_GHI_DE` của script (mã, tên, căn cứ, ngày duyệt) chứ **không sửa tay CSV**, để chạy lại script vẫn tái lập được. Phương án đã bỏ: để trống (lượt đầy đủ sẽ không đạt đối chiếu), sửa tay CSV (mất khi sinh lại). Ghi ở `docs/data_rules.md` (mục "Ánh xạ tỉnh") và bảng "Quyết định đã chốt" của `docs/project_context.md`.

**Kiểm tra** (chỉ đọc, 12/11, dùng chính `build_lookups()` của `gold_load.py` trên Silver đủ): 0 mã chưa ánh xạ, 417 dòng thiếu địa điểm, 844 dòng nhiều tỉnh. Trong lượt `--sample 24`, 163 dòng mã 411 vào "Thành phố Huế".

**Vì sao `dim_tinh` có 37 dòng chứ không phải 34 + 1 (đo chỉ đọc 15/11, `reports/gold_key_uniqueness/dim_tinh_37_rows.csv`)**: 37 = 34 tỉnh/thành mới (cột `loai` = `tinh`) + `Toàn quốc` (mã nguồn 824, `loai` = `toan_quoc`, 239 dòng fact) + `Ngoài lãnh thổ Việt Nam` (mã 825, `loai` = `ngoai_lanh_tho`, 232 dòng) + dòng khóa -1 `Không xác định` (417 dòng thiếu địa điểm). Hai mã 824, 825 là giá trị đặc biệt của nguồn, không thuộc NQ 202/2025/QH15 (ghi trong cột `can_cu` của `tinh_cu_moi.csv`), nên giữ riêng thay vì ép vào một tỉnh. Đối chiếu 34 tên với danh sách tỉnh sau sáp nhập: đủ 34, không còn tên tỉnh cũ chưa gộp (không có Hà Giang, Bình Dương, Thừa Thiên Huế... trong chiều); tổng fact theo tỉnh = 1.001.706. Lớn nhất: Hà Nội 203.525, TP. Hồ Chí Minh 168.298; nhỏ nhất trong 34 tỉnh: Lai Châu 4.160, Cao Bằng 4.300. 844 dòng nhiều tỉnh chỉ tính vào tỉnh đầu tiên (D3).

**Ví dụ đời thường**: đổi tên đường và sáp nhập phường trên bưu thiếp cũ: để thống kê thư theo địa chỉ mới, cần một bảng tra "địa chỉ cũ → địa chỉ mới", mỗi dòng ghi căn cứ pháp lý; địa chỉ nào chưa có căn cứ thì để trống và hỏi, không tự điền.

**Hạn chế**: (1) khớp theo tên nên tên viết lạ hoặc đổi tên thì phải bổ sung; (2) trừ mã 411, các dòng còn lại do script khớp, chưa có ghi nhận chủ dự án soát toàn bộ trong repo; (3) văn bản NQ 175/2024/QH15 **chưa nằm trong `docs/references/`**, căn cứ theo lời chủ dự án; (4) chỉ lấy tỉnh đầu tiên của danh sách địa điểm (xem 3.2).

**Tự kiểm tra**: (a) Vì sao ánh xạ ở mức tỉnh là đủ? (b) Vì sao mã 411 không được tự điền mà phải chờ duyệt, và vì sao ghi đè đặt trong script thay vì sửa CSV? (c) Điều kiện nào trong đối chiếu sẽ bắt được một mã tỉnh mới chưa có trong bảng ánh xạ?

### 3.5 Các quyết định D1–D10 kèm lý do ngắn

Bảng đầy đủ (phương án, đề xuất) ở [`docs/gold_design.md`](gold_design.md), mục "Kế hoạch triển khai và quyết định cần duyệt"; bản ghi ngày duyệt ở `docs/project_context.md`, bảng "Quyết định đã chốt". Tất cả D1–D10 được chủ dự án duyệt ngày 8/11 (riêng D7 duyệt 1/11).

| # | Quyết định | Lý do ngắn | Trạng thái |
|---|---|---|---|
| D1 | DuckDB ghi thẳng sang PostgreSQL qua extension `postgres` (dự phòng: Python + `COPY`) | Ít code; extension đã cài và ghi thử được | Đang dùng trong `gold_load.py`, chạy mẫu OK |
| D2 | Giữ cả dòng chưa định danh trong fact, `product_key = -1` | Câu 2 và 3 cần mọi dòng | Đã viết, chạy mẫu |
| D3 | Không dùng bảng cầu nối; tỉnh đầu tiên + cờ `nhieu_tinh`; về 34 tỉnh mới | 1 mã nhà thầu/dòng; 0,08% dòng nhiều tỉnh (mục 3.2) | Đã viết, chạy mẫu |
| D4 | Cờ giá lưu thành cột `price_flag` trong fact | Power BI lọc nhanh, dễ giải thích | Cột đã tạo, **để NULL** (Tầng 3 chưa làm) |
| D5 | Phần mở rộng là trang hỗ trợ lập giá gói thầu (so với mức BHYT chỉ làm ví dụ) | Phục vụ mục tiêu tra cứu giá để mua sắm | **Chưa làm** (thiết kế ở `gold_design.md`) |
| D6 | Mỗi lượt xóa và dựng lại toàn bộ Gold | Silver cũng dựng lại toàn bộ; cờ giá dựa trung vị cả nhóm; KISS | Đã viết (`DROP SCHEMA gold CASCADE` khi đổi tên) |
| D7 | `comparison_key` vẫn là khóa chính; thêm `base_key` = hãng \| `model_loose` \| `base_unit` làm chế độ xem phụ | So giá theo đơn vị gốc mà không đổi nhóm tính cờ giá | Đã viết (`base_key()`); 0 dòng identified có `base_unit` NULL, nên mọi sản phẩm có `base_key` |
| D8 | Lập lịch bằng `run_pipeline.py` + Windows Task Scheduler | Dự án chạy trên Windows; có chạy bù khi lỡ lịch | **Đã viết và chạy thật 29/11** (`run_pipeline.py`; `Register-ScheduledTask` ở `gold_setup.md` 3c, đã đăng ký task); chưa có lượt do lịch tự kích hoạt |
| D9 | Chạy hằng tuần | Khớp chunk khoảng 8 ngày; giá trúng thầu không cần theo ngày | **Chưa đăng ký lịch** (lệnh Chủ nhật 02:17 đã viết ở `gold_setup.md` 3c) |
| D10 | Làm mới Power BI bằng tay trong Desktop | Không cần Power BI Service và gateway | **Đang dùng**: Desktop nối PostgreSQL, Refresh tay (mục 4.2) |

**Ví dụ đời thường cho D6**: xem tòa soạn ở mục 3.3. **Hạn chế**: D1 mới thử ghi qua extension với phần Silver nhỏ; D6 giả định nạp lại cả triệu dòng chỉ mất vài phút, nhưng con số này chưa đo đầy đủ; D8–D10 phụ thuộc máy Windows phải bật khi đến lịch.

**Tự kiểm tra**: (a) Vì sao D6 chọn dựng lại toàn bộ thay vì nạp tăng dần? (b) `base_key` khác `comparison_key` ở đâu và vì sao không thay hẳn? (c) Quyết định nào trong D1–D10 chưa có code, và hệ quả với dashboard?

### 3.6 Chẩn đoán: vì sao `comparison_key` ít trùng, và vì sao hoãn nạp đầy đủ

**Bài toán**: sau buổi báo cáo 11/11, giảng viên nhận xét sản phẩm so sánh được có quá ít lần trùng (thường 2–3) và đồng ý `comparison_key` phải có hãng (hãng + model + đơn vị). Vì Gold dùng `comparison_key` làm khóa `dim_san_pham` và làm nhóm tính cờ giá, nạp Gold thật khi key còn có thể đổi sẽ phải nạp lại; nên lượt nạp đầy đủ **tạm hoãn**, chỉ chạy `--sample`. Mục này tóm tắt báo cáo chỉ đọc `reports/key_fragmentation/REPORT.md` (script `analyze.py`, nhận xét ở `conclusions.md`); **không đề xuất sửa quy tắc**.

**Số đo chính** (Silver run cuối, 642.858 dòng identified, 222.665 key):
- 2,89 dòng/key (khớp "2–3") nhưng **64,98% số key chỉ có 1 dòng** (22,51% số dòng); trung vị cỡ key = 1, P90 = 5. Chỉ 10.784 sản phẩm (4,84%) có ≥10 lượt, chiếm 42,07% số dòng; 216 sản phẩm ≥100 lượt (5,47% dòng).
- Thử gom lại (mô phỏng, không đổi Silver): bỏ đơn vị, (hãng, `model_loose`), còn 184.449 key (−17,2%); key 1 dòng vẫn 63,29%. Gom theo (hãng, `model_loose`, `base_unit`) gần như không đổi (220.770 key). Tức đơn vị **không** phải nguyên nhân chính.
- Dòng identified chỉ bắt đầu từ 2024-01-17: năm 2023 (175.880 dòng) không có hãng `accepted` và không có model `present`. Vì sao nguồn thiếu hãng/model năm 2023 chưa được kiểm trong báo cáo; đo theo tháng cho thấy tỷ lệ có hãng chỉ lên ~92% ở 2024-09 (`hang_model_by_month.csv`).
- Dấu hiệu phân mảnh (chỉ là gợi ý): 15,14% dòng identified có model dạng danh sách/khoảng (heuristic, là cận trên); 23,32% `model_loose` có model gần giống cùng hãng, đa số chỉ khác chữ số và nhiều cặp là **sản phẩm khác thật** (BTK1/BTK10/BTK5); 9.671 cặp hãng giống nhau từ 90 điểm trở lên chưa gộp, phần lớn là lỗi gõ.
- Phạm vi: không có thuốc theo nghĩa dược phẩm (crawler lọc tab `THIET_BI_VAT_TU_Y_TE`; 811 dòng khớp từ khóa thuốc, mẫu chủ yếu là viên khử khuẩn, hóa chất, vật tư), kiểm bằng từ khóa và mẫu chứ không soát toàn bộ.

**Ví dụ đời thường**: đếm số lần khách mua một mặt hàng trong siêu thị. Nếu mỗi hộp mã vạch ghi theo "hãng + mã + cỡ + cách đóng", cùng một món bán rộng vẫn dồn về vài mã dày, còn rất nhiều mã chỉ bán đúng một lần. Gộp bao nhiêu mã thì hợp lý là quyết định nghiệp vụ, không phải kỹ thuật: gộp "ống tiêm 1ml" với "ống tiêm 5ml" cho số lần đẹp hơn nhưng so giá sai.

**Hạn chế**: cặp tên giống nhau chưa chứng minh cùng sản phẩm; chưa tách được phần "khác thật" và "cùng sản phẩm viết khác" của các cặp model gần giống (cần soát tay mẫu); báo cáo chưa quyết định chỉnh gì, nên chưa biết Gold sẽ đổi tới đâu.

**Tự kiểm tra**: (a) "2,89 dòng/key" và "64,98% key chỉ 1 dòng" nói về hai điều khác nhau thế nào? (b) Bỏ đơn vị khỏi khóa giảm bao nhiêu key và điều đó nói gì về nguyên nhân? (c) Vì sao một cặp model "gần giống" chưa đủ để gộp?

### 3.6b Mô phỏng gộp hãng có bằng chứng model chung (chỉ đọc, chưa là quy tắc)

**Bài toán**: B4 tìm 9.671 cặp tên hãng giống từ 90 điểm. Gộp hết là rủi ro (hai công ty khác nhau có thể tên gần giống), nên chỉ gộp cặp có **bằng chứng thêm**: hai hãng cùng có một `model_loose`. Vai trò: kiểm tra giả thuyết "hãng ghi khác là nguyên nhân chính của đuôi dài" trước khi sửa quy tắc.

**Luồng** (`reports/manufacturer_merge_sim/simulate.py`, đã chạy trên toàn Silver run cuối, báo cáo `reports/manufacturer_merge_sim/REPORT.md`): cặp hãng ratio ≥90 → giữ cặp có model chung (bỏ model `is_generic` = có ở ≥3 hãng, và model <4 ký tự) → Union-Find gom cặp thành cụm (A~B, B~C thì cùng cụm) → thay `manufacturer_key` bằng đại diện cụm (hãng nhiều dòng nhất) trong bộ nhớ → đếm lại key.

**Số đo thật**: 9.671 → 725 cặp → 609 cụm; số key 222.665 → 221.148 (−0,68%); sản phẩm ≥100 lượt vẫn 216. Kết luận chỉ cho phép: gộp hãng kiểu này **ít tác động**, đuôi dài do nguyên nhân khác (mặt hàng ít mua, model danh sách/khoảng, thiếu hãng/model năm 2023).

**Ví dụ thật**: cụm `roche diagnostic` (29.644 dòng) + `roche diagnosics` (7 dòng) có 5 model chung (vd `05007232190`); cặp lỗi gõ nhỏ này được gộp, nhưng chỉ 7 dòng đổi key.

**Hạn chế**: model chung chỉ là gợi ý; Union-Find bắc cầu có thể nối nhầm; cụm chưa soát tay (`merge_review.csv` chờ chủ dự án).

**Tự kiểm tra**: (a) Vì sao phải bỏ model `is_generic` và model quá ngắn khi tìm model chung? (b) Union-Find khác gì xét từng cặp riêng lẻ, và rủi ro của nó? (c) Số key chỉ giảm 0,68% thì nói gì về nguyên nhân đuôi dài?

### 3.6c Xuất mẫu hãng và sản phẩm để soát tay (chỉ xuất dữ liệu)

**Bài toán**: các số đo ở 3.6 và 3.6b chỉ nói "bao nhiêu", chưa cho thấy giá trị cụ thể. Để chủ dự án tự nhìn nguyên nhân phân mảnh, script `reports/key_fragmentation/export_manufacturer_samples.py` xuất bốn tập: 3.000 `manufacturer_raw` nhiều dòng nhất (kèm key, status, rule); mẫu theo 5 kiểu `manufacturer_raw` bất thường; 100 tên thiết bị phổ biến từ 2024-10 kèm các `comparison_key` của từng tên; 500 dòng identified ngẫu nhiên.

**Luồng**: Silver (đọc một lần qua DuckDB) → gộp theo từng giá trị `manufacturer_raw` → phân loại bằng regex Python (a danh sách đánh số, b ≥2 nhãn như "hãng sản xuất"/"chủ sở hữu", c địa chỉ, d key số hoặc <3 ký tự, e từ đầu key có ≥5 key) → lấy 100 nhiều dòng nhất + 50 ngẫu nhiên cố định seed. Định nghĩa đầy đủ: `reports/key_fragmentation/EXPORT_NOTES.md`.

**Số đo thật (đã chạy toàn Silver)**: kiểu e chiếm 498.201 dòng (49,74%) vì từ đầu như `roche` có nhiều key khác nhau (cùng hãng viết nhiều kiểu hoặc nhiều pháp nhân thật); kiểu a 716 dòng, b 3.921 dòng, c chỉ 90 dòng, d 2.782 dòng (phần lớn là hãng thật `3m`, `gc`). Mẫu a và b cho thấy `manufacturer_raw` có chứa danh sách nhiều hãng và nhãn "Hãng sản xuất … Chủ sở hữu …", và `manufacturer_key` của chúng vẫn là một chuỗi dài hoặc chỉ hãng đứng đầu.

**Hạn chế**: regex là heuristic, chưa soát tay (kiểu c từng bắt nhầm "thành phố", "Mẫu số 21"); chưa nói mẫu nào là lỗi chuẩn hóa; không đề xuất sửa quy tắc.

**Tự kiểm tra**: (a) Vì sao đếm theo giá trị raw và theo dòng cho hai bức tranh khác nhau? (b) Vì sao kiểu e không chứng minh được hãng bị chia nhỏ sai? (c) Regex nào dễ bắt nhầm và cách phát hiện?

### 3.7 Chưa làm (kế hoạch, không ghi như đã làm)

(Tầng 3 giá đã viết 15/11, xem 5.9; cờ `nhom_phan_tan` vẫn chưa làm), đăng ký Windows Task Scheduler (D8–D9; `run_pipeline.py` và bảng `etl.etl_run_log` đã viết 29/11, mục 5.19), Power BI Desktop (D10) và các trang dashboard (kể cả trang hỗ trợ lập giá gói thầu, D5), lượt chạy thử Silver và Gold trên Windows bằng `.venv`. Thiết kế của các phần này ở [`docs/gold_design.md`](gold_design.md) (mục "Tầng 3", "Vận hành định kỳ", "Phác thảo dashboard"); ở đây chỉ nêu để phân biệt với phần đã làm.

### Câu hỏi hội đồng có thể hỏi (mục 3, kèm gợi ý trả lời)

1. **"Gold đã làm đến đâu?"** *Gợi ý*: schema và `gold_load.py` đã viết, test hàm thuần OK, đã chạy mẫu 5 và 24 file (đạt 18/18 điều kiện); đã nạp đầy đủ 15/11 (1.001.706 dòng fact, 18/18 điều kiện) sau khi chỉnh `comparison_key` và sửa `base_unit`; Tầng 3 giá đã viết và chạy mẫu (chưa nạp đầy đủ), lập lịch và dashboard chưa làm.
2. **"Vì sao không có bảng cầu nối?"** *Gợi ý*: đo thấy mỗi dòng có 1 mã nhà thầu và chỉ 0,0843% dòng có từ 2 tỉnh; fan-out chỉ đáng lo khi nhiều dòng nhiều giá trị; có hàng rào: nếu xuất hiện dòng nhiều mã thì đối chiếu dừng.
3. **"Làm sao biết Gold đúng?"** *Gợi ý*: đối chiếu số dòng, `source_id`, tổng `so_luong`/`don_gia` (Decimal), khóa ngoại và mã tỉnh với Silver; nhưng đó chỉ chứng minh Gold khớp Silver, độ đúng nghiệp vụ của key đo riêng ở Tầng 4 (mẫu 150 dòng).
4. **"Vì sao dừng nạp Gold?"** *Gợi ý*: key ít trùng (64,98% key chỉ 1 dòng); đổi key sẽ đổi `dim_san_pham` và cờ giá, nên nạp thật sau khi chốt key.

### Câu hỏi tự kiểm tra (mục 3, gợi ý đáp án để riêng cuối mục)

Xem các câu (a)–(c) cuối từng mục 3.1–3.6.

### Gợi ý đáp án (để riêng cuối mục)

**3.1** (a) Một dòng fact = một dòng Silver (`source_id`): mức mịn nhất nên cộng lên được mọi mức và giữ cả dòng chưa định danh. (b) Để khóa ngoại của fact không bao giờ trống; dòng thiếu thông tin trỏ về "Không xác định", thống kê không bị mất dòng. (c) Khi giá trị phổ biến nhất chỉ chiếm một phần nhỏ các cách ghi, hoặc hai cách ghi hòa nhau (script chọn theo thứ tự chữ), nên tên hiển thị không phản ánh toàn bộ.

**3.2** (a) Fan-out là khi join một dòng với nhiều dòng bên kia làm dòng nhân bản, nên tổng (giá trị, số lượng) bị cộng nhiều lần. (b) 1.001.705/1.001.706 dòng đúng 1 mã nhà thầu; 844 dòng (0,0843%, 0,0182% giá trị) có từ 2 tỉnh. (c) `split_supplier()` trả `multiple` và đối chiếu có điều kiện "không có dòng nhiều hơn 1 mã nhà thầu" nên lượt nạp dừng, `gold` cũ giữ nguyên (hành vi theo code, chưa xảy ra trên dữ liệu thật).

**3.3** (a) Để `gold` cũ vẫn phục vụ Power BI nếu lượt mới hỏng; chỉ đổi tên khi đối chiếu đạt hết. (b) Số thực làm tròn nên hai tổng bằng nhau về nghiệp vụ vẫn có thể lệch số lẻ; thực tế đã gặp (DuckDB đọc `numeric` thành DOUBLE). (c) Khi lỗi nằm ở chính Silver (Gold khớp Silver nhưng Silver sai nghiệp vụ), hoặc khi chưa chạy đầy đủ.

**3.4** (a) Các sáp nhập 2025 gộp nguyên tỉnh, nên tỉnh cũ chỉ về đúng một tỉnh mới. (b) Không có căn cứ trong văn bản đã dùng nên chờ chủ dự án duyệt; ghi đè trong script để chạy lại không mất quyết định. (c) "Mọi mã tỉnh trong Silver ánh xạ được sang tỉnh mới"; mã chưa có trong bảng làm lượt đầy đủ không đổi tên sang `gold`.

**3.5** (a) Silver vốn dựng lại toàn bộ, cờ giá cần trung vị của cả nhóm, nên nạp tăng dần vẫn phải tính lại và phức tạp hơn. (b) `base_key` bỏ quy cách trong `unit_compare` (chỉ giữ `base_unit`) để xem giá theo đơn vị gốc; không thay hẳn vì làm nhóm tính cờ giá rộng hơn. (c) D5, D8, D9, D10 và phần Tầng 3 của D4; dashboard chưa có, nên chưa có gì cho người dùng cuối xem.

**3.6** (a) 2,89 là trung bình trên toàn tập (kéo lên bởi vài key rất dày); 64,98% là phần số key chỉ có 1 dòng; trung vị cỡ key = 1. (b) Giảm từ 222.665 xuống 184.449 (−17,2%) và key 1 dòng vẫn 63,29%, nên đơn vị không phải nguyên nhân chính. (c) Các model gần giống có thể là sản phẩm khác (cỡ, phiên bản); gộp nhầm làm so giá sai.

---

## Mục 4 — Phần mở rộng: Power BI; hợp đồng / tiến độ

### 4.1 Hợp đồng / tiến độ (không phải luồng chính thiết bị)

`learning.md` chưa có mục học chi tiết cho hợp đồng; nội dung đã làm nằm ở:

- `src/contracts_progress.py` — phân tích khám phá chỉ đọc 113 file/77.226 dòng Bronze hợp đồng: chọn bản ghi mới nhất theo contractCode (fallback idNo/id/vị trí nguồn), phân loại tiến độ theo hiệu ngày lịch Việt Nam, xuất CSV chi tiết. **Không phải Contracts Silver.** Bằng chứng: `reports/contracts_progress/README.md`, `docs/progress.md` (20/10).
- `src/contracts_equipment_coverage.py` — phủ nhà đầu tư thiết bị trong hợp đồng: 735/1.890 mã `maCdt` có ít nhất một hợp đồng (38,8889%); khớp chặt kèm TBMT 345/1.890 (18,2540%). Khớp chỉ chứng minh cùng nhà đầu tư/TBMT, không chứng minh join hợp đồng duy nhất. Bằng chứng: `reports/contracts_equipment_coverage/README.md`.
- Điểm chưa xác minh: ý nghĩa mã `contractStatus`/`contractQualityPer` chưa đối chiếu tài liệu chính thức; 197 nhóm contractCode có nhiều `idNo`.

Câu hỏi hội đồng: (1) "98,48% đúng hạn có ý nghĩa gì?" — đó là tỷ lệ "đúng hạn hoặc sớm" trên mẫu số 76.204 cặp ngày hợp lệ của bản ghi chọn mới nhất; vẫn còn 1.155 hợp đồng trễ (bản ghi chọn; 1.165 theo toàn bộ dòng), trung bình 40,5 ngày. **Cảnh báo**: có 444 bản ghi có ngày thực tế trước ngày ký và 371 bản ghi có ngày kế hoạch trước ngày ký; các bản ghi này vẫn nằm trong tổng. Tỷ lệ này tính **theo dữ liệu công bố**, chưa phải kết luận về chất lượng nhà cung cấp (nghĩa mã trạng thái chưa xác minh, hợp đồng có thể có nhiều `idNo`). (2) "Vì sao không coi một dòng = một hợp đồng?" — có version/updatedDate; phải chọn bản ghi mới nhất trước khi đếm. (3) "38,89% khớp nghĩa là 61% không có hợp đồng?" — không; chỉ nghĩa là không tìm thấy trong dataset hiện tại.

### 4.2 Power BI: báo cáo tra cứu giá (đã dựng; chạy trên Gold đầy đủ 11/12)

**Bài toán và vai trò**: Gold có hơn một triệu dòng giá, người mua sắm không đọc được bằng SQL. Báo cáo cho họ gõ tên, hãng, model hoặc loại hàng và thấy khoảng giá (P25, trung vị, P75) kèm bằng chứng từng lần trúng. Hướng dẫn đầy đủ: `docs/powerbi_guide.md`.

**Đầu vào → đầu ra**: schema `gold` (Import) → mô hình ngữ nghĩa (`powerbi/EGP_TraCuuGia.SemanticModel`, TMDL) → năm trang báo cáo (`powerbi/EGP_TraCuuGia.Report`, PBIR): tra theo loại hàng, tra theo sản phẩm, chi tiết loại hàng (trang ẩn), tổng quan, chất lượng dữ liệu.

**Measure chính**: `Đơn vị tính giá` (tự chọn đơn vị gốc nhiều dòng sạch nhất, không trộn đơn vị trong một trung vị), `Cửa sổ (tháng)` (12 → 24 → 36 theo số dòng sạch), `P25` / `Trung vị` / `P75` (nội suy giống `percentile_cont`), `Phạm vi hợp lệ` (chỉ tính giá khi đã chọn một loại hàng hoặc đã tìm).

**Quyết định chính và lý do**
- *Import, không DirectQuery*: phân vị không đẩy được xuống SQL, dữ liệu chỉ đổi mỗi tuần.
- *Trang đích drill-through tách khỏi trang tìm*: trang đích giữ bộ lọc drill-through và nút "Xóa lựa chọn" không xóa được nó; một trang làm hai việc khiến người dùng bị kẹt.
- *Không ghi cứng số liệu*: số dòng, tỷ lệ, ngày mốc lấy từ dữ liệu; ngưỡng nghiệp vụ định nghĩa một chỗ (thư mục `0 Tham số`); đáp án kiểm sinh bằng SQL lúc chạy.
- *Culture `en-US`, định dạng Việt ghi rõ*: xem bài học chữ ghép.
- *Thẻ đọc measure chữ* để không hiện "(Blank)": 0 cho số đếm, "—" cho giá.
- *Nhiều thẻ trong ô tìm*: ô Tên nối VÀ để thu hẹp ("hiệu chuẩn" + "cea"), ô Hãng và Model nối HOẶC để liệt kê nhiều hãng hoặc nhiều mã. Hạn chế: người dùng không thấy ô nào nối kiểu nào nếu không thử.

**Bài học**
1. **Chữ ghép trong tìm kiếm**: culture `vi-VN` coi `ch, nh, th, tr…` là một đơn vị chữ, nên gõ `roc` không ra `Roche`. Lỗi không thấy khi gõ trọn từ; chỉ lộ ra khi so tập kết quả của Power BI với SQL `ILIKE` trên cùng dữ liệu. Sửa culture thì lộ tiếp lỗi thứ hai: tên lưu dạng dấu rời (NFD) trông giống hệt mà khác chuỗi, phải chuẩn hóa NFC ở Gold. Kết quả đo ở `docs/powerbi_guide.md` mục 17.
2. **Phép kiểm tự chọn ca bằng tên hiển thị thì gãy khi tên đổi**: một khối kiểm chọn loại hàng theo tên đã ra rỗng sau khi tên đổi; chọn theo mã loại hàng.
3. **Bộ lọc đặt trên ô tìm không lọc kết quả tìm**: nó chỉ lọc danh sách gợi ý của ô. Muốn loại các giá trị ghép nhiều hãng phải để trống chúng ngay trong cột mà ô tìm dùng.
4. **Kiểm tĩnh không thay được chạy thật**: lỗi DAX chỉ hiện khi mô hình chạy trong Desktop (kiểm bằng DMV).
5. **Một ngày mốc duy nhất, và kiểm đúng bản đang mở (19/12)**: Power BI từng lấy mốc từ `etl_run_log` (12/12) còn view Gold lấy ngày đăng lớn nhất (11/12), nên cửa sổ 36 tháng lệch một ngày đầu kỳ (HHI khí y tế 723 so với 724). Nay measure `Ngày mốc dữ liệu` = ngày đăng lớn nhất trong fact, mọi nơi cùng một định nghĩa; nhật ký chỉ còn cho chữ "cập nhật lúc". Chạy thật: `kiem_dap_an.py` 28/28 KHỚP, HHI khí y tế 723,93 ở cả SQL và DAX. Bài học phụ: sửa tệp rồi vẫn thấy số cũ thì trước hết hỏi mô hình đang mở bằng DMV/ADOMD xem nó chạy biểu thức nào; lần này Desktop mở nhầm bản `.pbip` ngoài repo. Xem `docs/dong_bang_1912.md`.

**Ví dụ đời thường (tự tạo)**: danh bạ xếp "Ng" thành một chữ cái riêng thì tìm "an N" sẽ không thấy "Văn Nga", dù mắt người thấy rõ ba ký tự đó nằm liền nhau.

**Hạn chế**: số trên bảng và biểu đồ theo định dạng vùng của Windows (trên Service theo người xem), chữ trên thẻ luôn kiểu Việt; nhóm hàng cấp 2 còn hiện mã; chưa thử xuất dữ liệu và Power BI Service.

**Câu hỏi tự kiểm tra**
1. `Đơn vị tính giá` chọn đơn vị thế nào, và vì sao không lấy trung vị của mọi đơn vị?
2. Vì sao đổi culture mô hình lại sửa được ô tìm, và phải trả giá gì?
3. Khi nào thẻ để trống, khi nào ghi 0, khi nào ghi "—"?

*Gợi ý*: (1) đơn vị nhiều dòng sạch nhất trong cửa sổ dài; giá theo "hộp" và theo "ml" không cùng thang. (2) phép "chứa" so theo luật ngôn ngữ của culture; `en-US` không gộp chữ ghép; đổi lại thứ tự sắp xếp tên tiếng Việt khác đi. (3) trống khi chưa chọn gì; 0 khi đã chọn mà không còn dòng để đếm; "—" khi không có giá để tính.

---

## Mục 5 — Sửa định danh: mô phỏng (5.1–5.3), áp vào Silver (5.4, 5.5), sự cố Gold (5.6), nạp Gold đầy đủ (5.7), mẫu soát độ chính xác (5.8), Tầng 3 giá (5.9), định hướng bệnh viện (5.10) và chuẩn bị chạy lại Silver (5.11)

### Bài toán và vai trò trong đồ án
`reports/key_fragmentation/product_split.csv` cho thấy cùng một sản phẩm bị tách thành nhiều `comparison_key` vì ba nguyên nhân: đơn vị đếm khác chữ (cái/bộ/ống...), tên hãng thừa mô tả ngành hoặc gõ sai token pháp nhân, và model viết dạng mô tả. Mục này ghi cách thử từng sửa **trong bộ nhớ** (không đụng Silver/config) để đo tác động trước khi chủ dự án quyết. Báo cáo: `reports/identity_fix_sim/REPORT.md`; nhật ký: `docs/progress.md` (mục 2026-11-12).

### Đầu vào, đầu ra, luồng (script `reports/identity_fix_sim/simulate.py`, đã chạy toàn Silver run cuối)
- **A. Đơn vị đếm tương đương theo giá**: trong cùng (hãng, `model_loose`), hai đơn vị trong {cái, chiếc, cây, sợi, bộ, ống} được coi là một nếu mỗi bên có ≥2 dòng giá > 0 và tỷ lệ giá trung vị trong [0,77; 1,3]; gộp bắc cầu bằng Union-Find. Lý do dùng giá: nếu "cái" và "bộ" cùng giá thì nhiều khả năng cùng một vật đếm; nếu bộ đắt gấp ~2 lần thì khác thật. Kết quả: 1.984 cặp đạt / 302 bị từ chối; 9.945 dòng đổi đơn vị.
- **B. Hãng chứa nhau + model chung**: chuẩn hóa thử tên (bỏ cụm ngành, token pháp nhân, "việt nam" cuối), cặp ứng viên khi tập token của một bên nằm trong bên kia **và** có model chung (không generic, ≥4 ký tự). Kết quả: 1.350 cụm, 95.511 dòng đổi hãng; có cụm 41 tên nên cần soát tay.
- **C. Model dạng mô tả**: đếm dòng `model_raw` có ≥3 từ có dấu, trùng phần lớn `equipment_name`, hoặc chứa "không có"/"theo"/"các cỡ": 30.624 dòng (4,76%). Chỉ đếm; loại khỏi identified chỉ là giả định ở kịch bản A+B+C.
- **D. Tác động** (B0): key 222.665 → 220.786 (A) → 204.754 (A+B) → 185.033 (A+B+C); sản phẩm ≥100 lượt 216 → 234 → 292 → 291.

### Ví dụ thật (đã chạy)
`wenzhou jianda … | ak20811`: 65 dòng "cái" (giá trung vị 144.000) và 28 dòng "bộ" (253.375), tỷ lệ 1,76 → bị từ chối (không gộp). `nhựa y tế việt nam | btk3eco`: cái (171 dòng, 595) và ống (6 dòng, 646,5), tỷ lệ 1,09 → gộp.

### Quyết định, giả định, hạn chế
- Tỷ lệ giá lấy theo thứ tự đơn vị nhiều dòng làm mẫu số; bằng chứng ≥2 dòng giá mỗi bên là mỏng; hơn 4.000 cặp đơn vị không kiểm được nên không gộp.
- B vẫn có thể nối hai pháp nhân khác nhau (công ty mẹ/con); chưa soát tay. C là heuristic.
- Chưa chạy lại Silver; chưa kiểm tác động lên Gold và độ chính xác.

### Câu hỏi tự kiểm tra
(a) Vì sao dùng giá trung vị thay vì trung bình, và vì sao đòi ≥2 dòng giá mỗi bên? (b) Vì sao B đòi cả "tên chứa nhau" lẫn "model chung"? (c) Vì sao nói A+B+C giảm key nhưng chưa chứng minh sản phẩm đúng hơn?

### Gợi ý đáp án
(a) Trung vị ít bị ảnh hưởng giá lệch; 1 dòng không đủ để nói giá điển hình. (b) Tên chứa nhau một mình bắt cả công ty khác nhau; model chung là bằng chứng thêm cùng sản phẩm. (c) Giảm key chỉ là đếm lại; đúng/sai cần soát mẫu bằng tay (chưa làm).

### 5.2 Bản v3: siết bằng chứng B, C chỉ gắn cờ, và quyết định đã chốt 12/11

**Bài toán**: bản v2 gộp hãng có thể nối nhầm (cụm 41 tên, `nhựa y tế sài gòn` chung cụm với `nhựa y tế việt nam` nhờ model ngắn như `kr`). v3 siết để cụm tin cậy hơn trước khi chủ dự án soát. Báo cáo: `reports/identity_fix_sim/v3/REPORT.md`; quyết định: `docs/project_context.md` (bảng 12/11).

**Luồng B v3** (`reports/identity_fix_sim/v3/simulate_v3.py`, đã chạy toàn Silver): (1) model chung chỉ tính khi `model_loose` có chữ số, ≥5 ký tự, không generic (≥3 hãng), và không thuộc tiêu chí C; (2) loại key hãng "rác" (chứa `làm từ`, `chất liệu`, số tờ khai/đăng ký, hoặc dài >80 ký tự); (3) cạnh Union-Find chỉ tạo khi hai key **chứa nhau trực tiếp và có model chung trực tiếp**; (4) sau Union-Find, cụm có hai thành viên không chứa nhau và không có model chung được in ra là "cụm nghi nối chuỗi" (A~B, B~C nhưng A và C không liên quan). C chỉ tính cờ `model_mo_ta`, không loại dòng.

**Số đo thật**: 1.112 cụm, 89.177 dòng đổi hãng (v2: 1.350 cụm, 95.511 dòng); 170 cụm nghi nối chuỗi; `nhựa y tế sài gòn` không còn chung cụm với `nhựa y tế việt nam`; key 222.665 → 206.021 sau A+B (v2: 204.754): siết bằng chứng đổi lấy ít key hơn nhưng đáng tin hơn.

**Quyết định liên quan (12/11, CDA duyệt)**: giữ cấu trúc hãng + model + đơn vị; áp A, B, C vào config sau khi soát `merge_review_v3.csv`, hạn 18/11. B thay quy tắc 25/10 "không gộp nhà máy ở nước khác" **cho mục đích so giá**: vì cần so giá theo thương hiệu, nên `roche diagnostic suzhou` được phép chung cụm với `roche diagnostic` nếu có model chung thật. Xuất xứ vẫn là chiều phân tích riêng (quyết định 23/10).

**Hạn chế**: model hợp lệ vẫn chỉ là gợi ý; bỏ model ngắn/không có chữ số làm B bỏ sót cặp thật; cụm nghi nối chuỗi chỉ phát hiện cấu trúc, không chứng minh đúng chủ sở hữu; chưa áp vào config, chưa chạy lại Silver.

**Tự kiểm tra**: (a) Chống nối chuỗi khác gì chỉ yêu cầu model chung? (b) Vì sao model `kr` không còn đủ làm bằng chứng? (c) Vì sao việc thay quy tắc 25/10 chỉ áp cho mục đích so giá và không đổi xuất xứ?

**Gợi ý đáp án**: (a) Model chung giữa A-B và B-C không bảo đảm A-C liên quan; cạnh phải trực tiếp và cụm được kiểm lại. (b) Dưới 5 ký tự và không có chữ số nên dễ trùng giữa hãng khác nhau. (c) So giá cần gom thương hiệu; xuất xứ vẫn dùng để giải thích chênh lệch giá.

### 5.3 Hai luật chung phòng nối nhầm (v4) và vì sao dừng trước khi ghi config

**Bài toán**: chủ dự án chỉ soát tay một phần cụm gộp hãng; phần còn lại (~750 cụm) cần luật chung để không nối nhầm. (a) **Danh sách chặn**: key hãng chỉ gồm địa danh (tỉnh/thành Trung Quốc, Việt Nam) hoặc từ chung (`prime`, `suture`, `demo`...) không được làm bí danh hay cầu nối, vì cụm như `huaian helen` + `huaian angel` chỉ chung địa danh. (b) **Tên ghép**: key chứa hai hãng (dấu hiệu `csh`, `nsx`, `chủ sở hữu`, `oem`, `cho`, hoặc chứa trọn tên của hai cụm) chỉ được gắn vào một cụm, không được nối hai cụm, vì kiểu "A sản xuất cho B" sẽ kéo hai tập đoàn khác nhau vào cùng cụm. Báo cáo: `reports/identity_fix_sim/v4/REPORT.md`.

**Luồng** (`reports/identity_fix_sim/v4/simulate_v4.py`, đã chạy toàn Silver): dựng lại cụm v3 (có assert khớp 1.112 cụm), rồi chạy bốn biến thể v3, v3+a, v3+b, v3+a+b và so từng cụm v3 với kết quả mới. Luật b làm hai bước: dựng cụm lõi không có tên ghép, rồi gắn mỗi tên ghép vào cụm có nhiều model chung nhất.

**Số đo thật**: luật a đổi 27 cụm v3 (chặn 35 key trong cụm); luật b đổi 131 cụm; cả hai đổi 108 cụm; dòng đổi hãng 89.177 → 86.796; B0 gần như không đổi (206.021 → 206.560 key). Hai lỗi đã gặp: khớp địa danh theo token đơn chặn nhầm tên công ty (`an phú`, `bình an`); xem hai tên lồng nhau (`abbott`, `abbott ireland`) là hai hãng làm luật b cắt nhầm nhiều cụm. Cả hai đã sửa; tiêu chí "chứa tên hai cụm" vẫn nhiễu (`sharma ortho system`).

**Quy trình và kỷ luật**: `verdict` là quyết định của chủ dự án; khi cột này trống (cả 363 dòng) thì không được thay bằng cột gợi ý và không ghi config. Quy ước đã chốt: cụm `verdict` trống mà gợi ý là `dong_y` coi là `dong_y` **sau khi** chủ dự án điền và xác nhận. Việc ghi config, chạy lại Silver, `gold_load.py --sample 24`, report_facts, test chưa làm (chờ `verdict`).

**Hạn chế**: danh sách địa danh/từ chung do tôi soạn, có thể thiếu hoặc thừa; token `cho` có thể bắt nhầm; chưa soát tay 30 cụm đổi nhiều nhất.

**Tự kiểm tra**: (a) Vì sao khớp địa danh theo cụm từ thay vì từng token? (b) Vì sao tên ghép chỉ được gắn vào một cụm? (c) Vì sao không dùng `goi_y_verdict` thay `verdict` khi cột `verdict` trống?

**Gợi ý đáp án**: (a) Token như `an`, `phú`, `bình` là thành phần tên công ty; chỉ cụm nguyên tên tỉnh/thành mới là địa danh. (b) Nếu nối hai cụm thì mọi hãng của cụm này bị gộp sang cụm kia dù không liên quan (A~B, B~C). (c) Quyết định cuối là của chủ dự án; gợi ý chỉ tham khảo.

### 5.4 Áp sửa định danh vào Silver (15/11): gộp hãng theo chủ sở hữu, đơn vị đếm theo giá, cờ model mô tả — **đã chạy Silver**

**Bài toán**: giảng viên nhận xét sản phẩm so sánh được có ít lượt trùng (2–3). Chủ dự án giữ `comparison_key` = hãng | model | đơn vị nhưng sửa cách chuẩn hóa từng phần: gộp hãng cùng chủ sở hữu thương hiệu (B), coi đơn vị đếm tương đương khi giá gần nhau (A), gắn cờ model dạng mô tả (C). Đây là lần đầu các mô phỏng ở 5.1–5.3 được áp thật vào Silver.

**Đầu vào, đầu ra, luồng**:
- B: danh sách bí danh trong `config/manufacturer_aliases.json` (1.819 alias = 144 cũ + 1.675 mới), áp ở `identity.manufacturer_key` bằng đúng cơ chế alias cũ (tra một lần, không dây chuyền). Cụm gồm 363 cụm đã soát tay (verdict `dong_y`/`tach`/`loai_ten`, ưu tiên cao nhất) và ~750 cụm chưa soát (áp luật a: chặn tên trần; luật b: dấu hiệu tên ghép; luật gia công: tên ghép đứng riêng). Hàm thuần: `identity_fixes.build_alias_clusters`, `is_bare_name`, `is_compound_name`, `choose_representative`.
- A: `equipments_silver.apply_unit_equivalence` chạy sau khi ghi xong mọi chunk, trước `apply_key_majority`; đọc từng file Parquet bằng pyarrow, gom giá theo (hãng, model_loose, đơn vị), quyết định bằng `identity_fixes.unit_equivalence_map` (trung vị giá trong [0,77; 1,3], >= 2 dòng giá mỗi bên), ghi lại `unit_compare` và `comparison_key`.
- C: `identity_fixes.is_model_mo_ta` tính cột `model_mo_ta` ngay trong `transform_equipment`; không đổi `identity_tier`.

**Quyết định quan trọng**: verdict tay ưu tiên hơn luật a, b; chặn tên trần chứ không chặn "ngành + địa danh" (`dược vật tư y tế hải dương` là công ty thật); tên ghép gia công "A sản xuất cho B" đứng riêng để không kéo hai tập đoàn vào một cụm; cổng dừng đặt trước khi áp (số cụm đổi, % dòng ở key >= 10, key lớn bị tác động) để biết lúc nào mô phỏng lệch.

**Số đo thật (Silver chạy lại toàn bộ)**: `comparison_key` 222.665 → 206.205; % dòng identified ở key >= 10 dòng 42,07% → 46,08%; số key >= 100 dòng 216 → 289; `manufacturer_key` accepted 21.431 → 19.756. Mô phỏng dự đoán 206.542 / 45,98% / 288: lệch nhỏ vì mô phỏng tính A trước khi gộp hãng còn Silver tính A sau. Chi tiết: `reports/identity_fix_sim/v4b/APPLY_RESULT.md`.

**Ví dụ thật**: `nhựa y tế việt nam|kr|bộ` (2 dòng) nay gộp vào `nhựa y tế việt nam|kr|cái` (giá trung vị gần nhau), còn `nhựa y tế sài gòn|kr|cái` (27 dòng) vẫn là hãng riêng. `Roche Diagnostics (Suzhou) Ltd` từ trước là `roche diagnostic suzhou` nay về `roche diagnostic` (đã chạy; test được sửa theo).

**Hạn chế**: lúc đầu tên đại diện là key nhiều dòng nhất nên có đại diện kiểu `dược hậu giang chi nhánh nhà máy ...` (đã sửa ở 5.5); 325 cụm `dong_y` duyệt theo nhóm; A dựa trên >= 2 dòng giá mỗi bên (bằng chứng mỏng); chưa đo độ chính xác sau sửa.

**Tự kiểm tra**: (a) Vì sao bước A phải chạy sau khi ghi mọi chunk và trước `apply_key_majority`? (b) Vì sao verdict tay ưu tiên hơn luật a, b và điều đó có thể gây gộp sai ở đâu? (c) Vì sao số key Silver (206.205) khác mô phỏng (206.542) dù cùng luật?

**Gợi ý đáp án**: (a) A cần nhìn mọi dòng của (hãng, model) nên chỉ làm được sau khi có toàn bộ chunk; nhóm hàng (`key_majority`) dùng `comparison_key` nên phải đợi A xong. (b) Chủ dự án đã đọc cụm cụ thể; nhưng 325 cụm duyệt theo nhóm nên tên trần/tên ghép trong đó (35 key) vẫn gộp. (c) Mô phỏng tính A trên hãng gốc, Silver tính A trên hãng sau gộp nên có thêm nhóm đủ dòng giá để gộp.

### 5.5 Đổi luật chọn tên đại diện cụm hãng và cho `gold_load.py` tự lấy run Silver (15/11) — **đã chạy Silver**

**Bài toán**: sau 5.4, tên đại diện của cụm hãng là tên có nhiều dòng nhất, nên có cụm lấy tên nhà máy làm đại diện (`dược hậu giang chi nhánh nhà máy dược phẩm dhg tại hậu giang`, `ashitaka factory of terumo`). Tên này khó đọc trong báo cáo và làm test `dược phẩm dhg mtv` fail. Ngoài ra `gold_load.py` còn mặc định đúng run Silver cũ nên chạy lại Silver là nó dừng, phải truyền `--silver-run` bằng tay.

**Luật mới (Phú Thanh, 15/11)**: đại diện = thành viên có nhiều dòng identified nhất, nhưng bỏ qua tên chứa từ chỉ địa điểm sản xuất (factory, plant, office, facility, division, operations, manufacturing, nhà máy, chi nhánh). Mọi tên trong cụm đều chứa các từ này thì giữ luật cũ; hòa thì theo thứ tự chữ. Danh sách từ nằm ở `config/alias_representative_rules.json`, không viết cứng trong code.

**Luồng**: `identity_fixes.choose_representative` đọc config (`load_representative_rules`, `has_location_word` khớp theo token nguyên, nên `plantation` không bị tính là `plant`) → `reports/identity_fix_sim/v5_rep/regen_aliases.py` đọc cụm từ `v4b/B_clusters_v4b.csv`, dựng lại alias, assert luật cũ tái hiện đúng alias đang chạy rồi mới ghi `config/manufacturer_aliases.json` (alias chỉ tra một lần: đích là đại diện, không là khóa nguồn) → chạy lại Silver → so hai bộ Parquet.

**Số đo thật**: 27/1.079 cụm đổi đại diện (22.078 dòng đổi nhãn `manufacturer_key`). Bất biến giữ đúng: `comparison_key` 206.205, 46,08% dòng identified ở key >= 10, 289 key >= 100 (trước và sau như nhau), 0 dòng đổi `identity_tier`, `unit_compare`, `model_loose`. `dược phẩm dhg mtv` → `dược phẩm dhg`, test cũ qua không sửa. Test 225 OK. `gold_load.py --sample 24` không truyền `--silver-run` tự lấy run `20261115_145502_505214` và đạt 18/18.

**`gold_load.py`**: `--silver-run` mặc định rỗng; `resolve_silver_run` lấy run duy nhất trong mọi file Silver, dừng và liệt kê các run nếu có nhiều hơn một; truyền cờ thì Silver vẫn phải chỉ có đúng run đó.

**Vì sao chọn cách này**: luật chỉ đổi nhãn nên số key không đổi và có thể dùng làm phép kiểm (lệch là có lỗi). Dừng khi có nhiều run chống nạp Gold từ Silver lẫn hai lần chạy (cùng `source_id` xuất hiện hai lần).

**Hạn chế**: luật chỉ nhìn từ khóa, nên 79/106 cụm đáng ngờ vẫn giữ đại diện dài và vài đại diện mới là tên nhà máy không có từ khóa (`medtronic sofamor danek deggendorf`, `smiths medical asd`); 1 đại diện là biến thể gõ thiếu (`chi công ty tnhh dược phẩm quốc tế tại long an`). Danh sách ở `reports/identity_fix_sim/v5_rep/REPORT.md`. Nạp Gold đầy đủ trên Windows chưa chạy.

**Tự kiểm tra**: (a) Vì sao số `comparison_key` phải giữ 206.205 sau khi đổi luật? (b) Vì sao `has_location_word` khớp theo token, không theo chuỗi con? (c) Vì sao `gold_load.py` dừng khi Silver có hai run thay vì lấy run mới nhất?

**Gợi ý đáp án**: (a) Đại diện chỉ là nhãn của cả cụm; số nhóm (hãng, model, đơn vị) không đổi nên số key không đổi; lệch nghĩa là cụm bị tách hoặc gộp thêm. (b) Chuỗi con sẽ loại nhầm tên như `plantation` hay `officer`. (c) File của hai run lẫn nhau có thể chứa cùng dòng hai lần; lấy run mới nhất sẽ che lỗi Silver chưa dọn.

### 5.6 Sự cố Gold đầy đủ: `comparison_key` có hai `base_unit` (15/11) — **đã chẩn đoán và đã sửa, chạy lại Silver**

**Bài toán**: chạy `gold_load.py` đầy đủ trên Windows (Silver `20261115_175506_981847`) dừng ở bước dựng 8 bảng chiều: một `comparison_key` có hơn một `base_unit`. `--sample 24` trước đó đạt 18/18 vì 24 file đầu (đến 2023-06-30) không có dòng identified nào (nguồn chỉ có hãng từ 2024-10), nên không có sản phẩm nào để kiểm.

**Cách chẩn đoán** (chỉ đọc, DuckDB 1GB): đếm số giá trị khác nhau của từng cột trong mỗi `comparison_key`, rồi đối chiếu `unit_compare` hiện tại với `unit_compare` của Silver trước bước A (bản sao 31/10) để biết dòng nào do A đổi. Mã: `reports/gold_key_uniqueness/diagnose*.py`.

**Kết quả chẩn đoán**: 1.754/206.205 key vi phạm (51.427 dòng); chỉ `base_unit` (và `unit_standard`) lệch; 100% key vi phạm chứa dòng bị A đổi, 0 vi phạm ngoài A; 10.500 dòng bị A đổi đều có `base_factor` = 1 và giữ `base_unit` của đơn vị cũ. Nguyên nhân: `base_unit` tính từng dòng trong `transform_equipment` trước bước A, còn A là hậu xử lý nhiều dòng chạy sau và chỉ ghi lại `unit_compare` + `comparison_key`. Ví dụ thật: `abbott|1267305|cái` có 47 dòng `base_unit` = `cái` và 11 dòng `base_unit` = `bộ` (11 dòng này ban đầu là `bộ`, A gộp về `cái`).

**Ví dụ đời thường (tự tạo)**: tiệm may đổi nhãn "áo" và "chiếc" thành một loại, nhưng cột "đơn vị đo" của vài phiếu vẫn ghi theo nhãn cũ; bảng tổng hợp theo loại thấy một loại có hai đơn vị đo và từ chối.

**Cách sửa (Phú Thanh chọn phương án 1, 15/11)**: `apply_unit_equivalence` ghi thêm `base_unit` = `unit_compare` mới cho đúng các dòng nó đổi, qua hàm thuần `identity_fixes.rebase_unit_after_equivalence(base_unit, base_factor, đơn_vị_cũ, đơn_vị_mới)`; dòng bị đổi mà `base_factor` ≠ 1 hoặc `base_unit` ≠ đơn vị cũ thì dừng (ValueError), vì chỉ khi hệ số 1 thì đổi nhãn đơn vị mới không đổi giá quy đổi. D7 giữ nguyên (`lít` → `ml`, `kg` → `g` nhân 1000, hộp → đơn vị chứa; A không chạm các đơn vị này vì chỉ gộp nhóm đếm cái/chiếc/cây/sợi/bộ/ống). Silver chạy lại: run `20261115_184419_043679`.

**Hai chốt chặn thêm trong `gold_load.py`**: (1) `--sample N` lấy N file trải đều theo thời gian, gồm file đầu và file gần nhất (hàm `spread_indices`), in danh sách file và số dòng identified trong mẫu; (2) `silver_invariant_checks` chạy các truy vấn gộp trên TOÀN BỘ Silver kể cả `--sample` (mỗi `comparison_key` một hãng/model/đơn vị/`base_unit`, `comparison_key` = hãng|model|đơn vị, dòng không identified không có key, identified có `base_unit` và `base_factor` > 0, `source_id` không trùng) và dừng trước khi dựng bảng nếu sai.

**Số đo thật (sau sửa, Silver chạy lại trong sandbox)**: key vi phạm 1.754 → **0**; `base_key` phân biệt 206.149 → **204.284** (đúng dự đoán trước khi sửa); chỉ 10.500 dòng đổi `base_unit` và không cột nào khác đổi (`comparison_key`, `unit_compare`, `unit_standard`, `base_factor`, `price_per_base_unit`, nhóm hàng đều 0 dòng đổi). Bất biến giữ đúng: 1.001.706 dòng, 642.858 identified, 206.205 `comparison_key`, 46,08% dòng ở key >= 10, 289 key >= 100. `gold_load.py --sample 24` (mẫu mới: 117.100 dòng, 80.287 identified, 46.700 sản phẩm) 18/18; kiểm tra bất biến trên 183 file đạt; 237 test OK. Chi tiết: `reports/gold_key_uniqueness/REPORT.md`, `verify_after_fix_output.txt`.

**Hạn chế**: `unit_standard` vẫn là đơn vị gốc của nguồn nên khác `unit_compare` ở 10.500 dòng (Gold không đọc cột này); bảng chiều và fact đầy đủ vẫn phải chạy trên Windows để xác nhận; kiểm tra bất biến chỉ bắt các lỗi đã nghĩ tới (key, base_unit, source_id), không thay thế lấy mẫu soát độ chính xác.

**Tự kiểm tra**: (a) Vì sao `--sample 24` cũ đạt 18/18 mà bản đầy đủ dừng? (b) Vì sao chỉ cần đổi `base_unit` mà không đổi `base_factor` và `price_per_base_unit`? (c) Vì sao kiểm tra duy nhất phải chạy trên toàn Silver chứ không trên mẫu?

**Gợi ý đáp án**: (a) 24 file đầu không có dòng identified nên `dim_san_pham` rỗng. (b) Các dòng bị A đổi đều có hệ số 1, nên giá chia 1 không đổi và chỉ nhãn đơn vị cần đổi; nếu hệ số khác 1 thì đổi nhãn sẽ làm sai giá quy đổi, vì vậy mã dừng. (c) Lỗi chỉ lộ khi hai dòng của cùng một key cùng nằm trong dữ liệu được kiểm; mẫu nhỏ có thể không chứa cả hai, còn truy vấn gộp trên toàn Silver chỉ tốn vài giây.

### 5.7 Nạp Gold đầy đủ trên Windows (15/11) — **đạt, schema `gold` đã tồn tại**

**Bài toán**: sau khi sửa `base_unit` (5.6) và chạy lại Silver (run `20261115_184419_043679`), chạy `gold_load.py` ở chế độ đầy đủ: dựng 8 bảng chiều + fact trong `gold_staging`, đối chiếu với Silver, rồi đổi tên thành `gold` trong một giao dịch. Chủ dự án chạy trên Windows (`--memory-limit 4GB --threads 4`, không truyền `--silver-run`); trợ lý đọc báo cáo và kiểm lại chỉ đọc từ sandbox.

**Ví dụ đời thường (tự tạo)**: nhập kho một đợt hàng lớn: đếm phiếu nhập và cộng tiền đối chiếu với sổ gốc trước khi cho nhân viên dùng kho; nếu khớp mới đổi nhãn "kho tạm" thành "kho chính".

**Kết quả** (`reports/gold_load/reconcile_20261115_191641.json`): `status` = `passed_swapped`; 18/18 điều kiện; bất biến Silver 9/9; 1.001.706 dòng fact; `dim_san_pham` 206.206 (206.205 key + dòng -1), `dim_hang` 19.757, `dim_nha_thau` 2.712, `dim_don_vi_mua` 1.891, `dim_thoi_gian` 1.357, `dim_tinh` 37, `dim_xuat_xu` 78, `dim_nhom_hang` 21; 83 giây; RAM đỉnh 1.028,6 MB. 358.848 dòng fact có `product_key` = -1 (= 326.510 unidentified + 32.338 pending); 642.858 dòng có sản phẩm. Số dòng chiều và fact khớp số đếm từ Silver; tổng `so_luong` và `don_gia` khớp từng chữ số.

**Kiểm tra độc lập từ sandbox** (chỉ đọc, `ATTACH ... READ_ONLY`; `reports/gold_key_uniqueness/verify_gold_readonly.py`): schema `gold` có 9 bảng, `gold_staging` không còn; số dòng fact và `source_id` phân biệt khớp Silver đọc từ Parquet; 0 `comparison_key` có hai `base_unit`; 204.284 `base_key`; `price_flag` NULL ở mọi dòng (Tầng 3 chưa làm).

**Lần chạy đầu thất bại**: 19:16:29 báo `OutOfMemoryException` sau 2 giây (`reconcile_20261115_191629.json`), chạy lại sau 12 giây thì đạt; nguyên nhân chưa xác định.

**Vì sao bước kiểm bất biến ở 5.6 quan trọng**: lần chạy đầy đủ trước (18:12) dừng ngay ở bước dựng chiều vì lỗi `base_unit`, sau khi sửa và thêm kiểm tra trên toàn Silver thì lượt này qua; `--sample` mới (trải đều) cũng chứa dòng identified.

**Hạn chế**: "đối chiếu đạt" là Gold khớp Silver, không phải Silver đúng nghiệp vụ; chưa kiểm Power BI nối `gold`; `price_flag` NULL; độ chính xác gộp hãng/A chưa lấy mẫu soát; nguyên nhân lần OOM đầu chưa rõ.

**Tự kiểm tra**: (a) Vì sao `dim_san_pham` có 206.206 dòng mà Silver chỉ có 206.205 key? (b) Vì sao 358.848 dòng fact có `product_key` = -1? (c) Vì sao so tổng `so_luong` đủ chữ số quan trọng hơn so số dòng?

**Gợi ý đáp án**: (a) Có thêm một dòng khóa -1 cho "không có sản phẩm". (b) Chỉ dòng identified (642.858) có `comparison_key`; 326.510 + 32.338 dòng còn lại không có sản phẩm. (c) Số dòng khớp vẫn có thể che việc đọc sai hoặc làm tròn giá trị; tổng khớp từng chữ số chứng tỏ số liệu không bị đổi khi nạp.

### 5.8 Mẫu soát độ chính xác cho đợt sửa định danh (v2) và tóm tắt cho buổi gặp 18/11 — **đã rút mẫu và đã soát**

**Bài toán**: đợt sửa 12–15/11 (gộp hãng theo chủ sở hữu, gộp đơn vị đếm theo giá) làm số sản phẩm giảm 222.665 → 206.205, nhưng "gộp" chỉ đúng khi hai bên thật sự là một. Mẫu v1 (`reports/accuracy_sample_v1/`) đo trước đợt sửa, không đo được riêng phần mới. Cần một mẫu nhỏ có seed để chủ dự án soát tay và con số tỷ lệ đúng kèm khoảng tin cậy.

**Đầu vào → đầu ra**: so Silver run `20261115_184419_043679` với bản sao Silver trước đợt sửa (run `20261031_222552_210629`) theo `source_id` (1.001.706 dòng, `identity_tier` không đổi) → `reports/accuracy_sample_identity_v2/sample_to_review.csv` (100 dòng) + `draw_summary.json` (seed, quần thể, md5). Quần thể: B (`manufacturer_key` đổi, identified) 100.765 dòng, chia `B_nhom` 93.226 (cụm duyệt theo nhóm 70.320 + ngoài `merge_review_v3` 22.906) và `B_tay` 7.539 (cụm duyệt tay); A (`unit_compare` đổi do bước A) 10.500 dòng. Rút 40 + 20 + 40 bằng `random.Random(20261115)` trên danh sách sắp theo `source_id`; chạy hai lần cho cùng md5.

**Hàm chính**: `draw_sample.py` (rút, gắn nhóm duyệt qua `manufacturer_key` cũ → cụm trong `merge_review_v3.csv`, thêm trung vị giá của `comparison_key` mới và bằng chứng giá cho tầng A); `evaluate_accuracy.py` (`wilson(k, n)`, `count_labels`, `stratified_estimate`): tỷ lệ đúng = Đ/(Đ+S), `?` và ô trống không vào mẫu số, khoảng Wilson 95% từng tầng, thêm ước lượng gộp cho quần thể B theo trọng số quy mô tầng (khoảng gần đúng).

**Quyết định**: mẫu rút theo dòng nên cụm lớn (vd nhựa y tế Việt Nam) xuất hiện nhiều; tầng B tách "duyệt theo nhóm" khỏi "duyệt tay" để biết phần chưa soát từng cụm có đáng tin không; cột nhóm duyệt chỉ ghi nhãn nhóm, không ghi tên người duyệt vì repo công khai; mẫu và kết quả được đưa vào git (`!reports/accuracy_sample_identity_v2/**` trong `.gitignore`) làm bằng chứng.

**Kết quả soát** (chủ dự án điền `reports/accuracy_sample_identity_v2/sample_reviewed.csv`; các cột khác chỉ khác định dạng số do lưu lại, danh sách `source_id` trùng mẫu; `evaluate_accuracy.py` chạy 17/11 trực tiếp trên file này, ghi `accuracy_result.csv` và `accuracy_result.md` cạnh mẫu; phương pháp chấm: chủ dự án chấm, trợ lý AI chấm bổ sung 7 dòng có ghi chú `Claude:` (1 B_nhom, 6 B_tay), chủ dự án duyệt): A_don_vi 40/40 đúng (Wilson 95%: 91,2–100%); B_nhom 40/40 đúng (91,2–100%); B_tay 15 đúng, 3 sai, 2 chưa chắc (83,3%, 60,8–94,2%); ước lượng gộp cho quần thể B 98,8% (khoảng gần đúng 94,2–100%). Cả 3 dòng sai và 2 dòng chưa chắc thuộc một cụm: `dược phẩm và thiết bị y tế an phú` và `an phú` bị gộp vào `đầu tư y tế an phú`, trong khi `dược phẩm và thiết bị y tế an phú` là pháp nhân khác (ghi chú của người soát). Ghi chú khác của người soát (chưa xử lý, không phải quyết định): ở một số cụm tên đại diện là pháp nhân con chứ không phải hãng mẹ (Terumo Việt Nam thay vì Terumo Nhật cho nhà máy Ashitaka; Becton Dickinson INC/Diagnostic; Medtronic).

**Tóm tắt `for_supervisor.md`**: cập nhật số trước → sau (222.665 → 206.205; 42,07% → 46,08%; 216 → 289; 754 → 863 lượt), ba ví dụ lấy từ dữ liệu thật (Roche mã 04880293214: 2 sản phẩm 98 + 2 lượt gộp thành 1 sản phẩm 100 lượt; DTD01 của Nhựa y tế Việt Nam: bộ 127 / cái 20 / sợi 2 lượt gộp thành 149 lượt vì giá trung vị 4.950 / 4.958 / 4.929; mã KR của MPV 352 lượt, giá 1.300 và của Nhựa Y Tế Sài Gòn 27 lượt, giá 861 vẫn tách), Gold đã nạp; số tính ở `reports/key_fragmentation/for_supervisor_numbers.py`.

**Hạn chế**: mẫu 60 + 40 dòng nên khoảng tin cậy rộng (tầng chỉ có 40/40 đúng vẫn chỉ cho cận dưới 91,2%); ước lượng gộp cho B dùng khoảng gần đúng; nhãn `?` không vào mẫu số; tiêu chí soát (README của mẫu) là đề xuất, chủ dự án chốt; mẫu theo dòng không đại diện cho từng cụm; ví dụ trong tóm tắt là ba trường hợp chọn để minh họa, không phải tỷ lệ chung.

**Tự kiểm tra**: (a) Vì sao tầng B tách "duyệt theo nhóm" và "duyệt tay"? (b) Vì sao dòng `?` và ô trống không vào mẫu số? (c) Khi nào khoảng Wilson dùng được còn xấp xỉ chuẩn thì không?

**Gợi ý đáp án**: (a) Hai nhóm cụm có mức soát khác nhau; nếu tỷ lệ đúng khác nhau thì phải báo riêng và biết nên soát thêm nhóm nào. (b) Chưa biết đúng hay sai nên đưa vào sẽ làm lệch tỷ lệ; nhưng phải báo số `?` để người đọc thấy mức chưa chắc. (c) Khi n nhỏ hoặc tỷ lệ gần 0 hoặc 1: Wilson vẫn cho khoảng hợp lý (không vượt [0, 1]), còn xấp xỉ chuẩn cho sai số bằng 0.

### 5.9 Tầng 3 giá: cờ `price_flag` và view tra cứu giá `v_tra_cuu_gia` (15/11) — **đã viết, chạy mẫu và đã nạp đầy đủ**

**Bài toán và vai trò**: `comparison_key` (206.205 sản phẩm) cho phép so giá, nhưng có dòng giá bất thường (nhập thành tiền vào ô đơn giá, thiếu/thừa số 0) làm méo trung vị. Tầng 3 gắn cờ để thống kê giá mặc định chỉ dùng dòng sạch, và view `v_tra_cuu_gia` cho trang tra cứu giá khi lập giá gói thầu (D5) một dòng mỗi sản phẩm.

**Đầu vào → đầu ra**: `gold_staging.fact_trung_thau` sau khi nạp (`price_flag` NULL) → `sql/gold/02_tang3.sql` → `price_flag` mọi dòng một trong 5 giá trị, `mv_gia_san_pham`, `v_tra_cuu_gia`; `gold_staging` đổi tên thành `gold` mang theo cả hai.

**Luồng và hàm chính** (`src/gold_load.py`): `write_to_postgres` → **`apply_tang3`** (chạy file SQL) → `reconcile` → `swap_schemas`. Hàm thuần `classify_price()` là đặc tả một dòng; `expected_price_flag_counts()` tính lại cờ trong DuckDB từ Silver để đối chiếu độc lập.

**Ví dụ**: nhóm có trung vị 100. Giá 1.000 (gấp 10) là `price_outlier`; giá 500 với `so_luong` 5 cho 500/100/5 = 1 nên là `suspected_total` (khả năng 500 là thành tiền của 5 cái giá 100); nhóm chỉ có 2 dòng là `no_group` dù giá lệch; dòng chưa định danh hoặc giá NULL/0 là `not_evaluated`. Ví dụ thật từ mẫu `--sample 24` (`reports/tang3/check_readonly_output.txt`): bơm tiêm 5ml, `so_luong` 24.000, `don_gia` 14.616.000, trung vị nhóm 568 → 14.616.000/568/24.000 ≈ 1,07 nên `suspected_total`; "Quả lọc máu hấp phụ Bilirubin" đơn giá 1 đồng so với trung vị 24.675.000 → `price_outlier`.

**Quyết định**: luật đúng bản đã duyệt 31/10 (không tự chỉnh ngưỡng); thêm `not_evaluated` để không còn NULL (NULL không phân biệt "chưa đánh giá" với "chưa chạy"); chạy trước đối chiếu để swap mang theo cờ và view; đối chiếu tính cờ lần hai bằng DuckDB (engine khác, cùng luật) để bắt lỗi SQL; trung vị dùng `double precision` vì `percentile_cont` của PostgreSQL không nhận numeric; `nhom_phan_tan` chưa làm vì ngưỡng chưa chốt.

**Số đo thật**: `--sample 24` (117.100 dòng): none 33.461, price_outlier 55, suspected_total 7, no_group 46.632, not_evaluated 36.945; 22/22 điều kiện. Chạy thử chỉ đọc trên Gold đã nạp bằng cùng biểu thức CASE, khớp tính độc lập từ toàn Silver: none 450.805, price_outlier 765, suspected_total 70, no_group 190.424, not_evaluated 359.642 (tổng 1.001.706). 246 test OK (9 test mới chạy đúng file SQL trên DuckDB). **Đã nạp đầy đủ** (chủ dự án chạy trên Windows 22:19, `reports/gold_load/reconcile_20261115_221959.json`, `passed_swapped`, 22/22, 152,6 s, Tầng 3 mất 68,3 s, RAM đỉnh 1.015,3 MB): số dòng từng cờ đúng bằng dự báo (none 450.805, price_outlier 765, suspected_total 70, no_group 190.424, not_evaluated 359.642); `v_tra_cuu_gia` 206.205 dòng; sandbox đọc lại `gold`: 0 `price_flag` NULL. Demo `reports/tang3/demo_tra_gia.md` đã chạy trên `gold`: sản phẩm Roche mã 11298500316 (176 dòng sạch, trung vị 1.630.535 đồng, 95 đơn vị mua), vật tư MPV mã ODD (624 dòng, trung vị 3.500, 388 đơn vị mua) và một nhóm gắn cờ nhiều nhất.

**Cập nhật 17/11 — hai cột tên hiển thị và kiểm tra số cho Power BI**: view thêm `ten_hang_hoa_dai_dien` (= `lower(dim_san_pham.ten_thiet_bi)`, tên hàng hóa gốc xuất hiện nhiều nhất của `product_key`, hòa thì theo thứ tự chữ) và `model_hien_thi` (= `dim_san_pham.model_goc`, model gốc xuất hiện nhiều nhất). Lý do đọc từ dim: fact không giữ tên/model gốc, `build_products` đã tính mode bằng `mode_sql`. Hạn chế đã đo (`reports/tang3/check_ten_hang_hoa_dai_dien_output.txt`): mode lấy trên chữ gốc rồi hạ chữ thường khác mode lấy sau khi hạ chữ thường ở 2.325/206.205 sản phẩm (1,1%; do biến thể hoa/thường và dấu); muốn khớp tuyệt đối phải đổi `build_products` (cần nạp lại Gold). `--sample 24` 22/22, 246 test OK; đã nạp đầy đủ trong lượt 17/11 10:35 (`reconcile_20261117_103542.json`, 22/22; `gold.v_tra_cuu_gia` có hai cột, 0 NULL). Power BI báo 3 lỗi khi import fact: kiểm tra chỉ đọc (`reports/tang3/check_fact_numeric_anomalies.py`) cho thấy KHÔNG có giá trị numeric nào vượt Decimal .NET (`numeric(38,15)` nhưng giá trị lớn nhất 1,7e15; tối đa 22 chữ số có nghĩa), nên nguyên nhân phải tìm ở chỗ khác (cần nội dung lỗi). Tự kiểm tra thêm: vì sao `numeric(38,15)` có thể vượt Decimal .NET về lý thuyết nhưng dữ liệu thật thì không?

**Hạn chế**: sản phẩm gắn cờ nhiều nhất trong demo là một "hãng" rác (cụm từ "Theo biểu đáp ứng yêu cầu kỹ thuật của E-HSDT" làm khóa hãng, gộp nhiều mặt hàng khác nhau) nên cờ chỉ phản ánh nhóm lẫn, chưa xử lý; biên "≤ 0,1" so số thực (không chính xác tuyệt đối ở các dòng sát biên); cờ chỉ phát hiện lệch so với trung vị của nhóm, không biết giá nào đúng (nhóm lẫn sản phẩm khác nhau cho trung vị sai: lỗi `model` là dòng sản phẩm, vốn là việc của `nhom_phan_tan`); nhóm dưới 3 dòng không đánh giá được (190.424 dòng `no_group`); view tính trung vị trên mọi lần truy vấn (chưa vật chất hóa).

**Tự kiểm tra**: (a) Vì sao `suspected_total` đứng trước `price_outlier` trong CASE? (b) Vì sao dòng không có giá được gán `not_evaluated` thay vì để NULL? (c) Khi nào trung vị nhóm làm cờ sai?

**Gợi ý đáp án**: (a) Một dòng nhập thành tiền cũng lệch hàng chục lần so với trung vị, nên nếu `price_outlier` đứng trước thì mất thông tin nguyên nhân (nghi nhập tổng); `suspected_total` cụ thể hơn. (b) NULL không phân biệt được "dòng không đủ điều kiện" với "Tầng 3 chưa chạy"; điều kiện đối chiếu "không còn NULL" chỉ kiểm được khi mọi dòng có giá trị. (c) Khi nhóm gồm nhiều sản phẩm thật sự khác nhau (model là dòng sản phẩm) hoặc nhóm nhỏ bị vài dòng sai kéo trung vị.

### 5.10 Định hướng bệnh viện: danh mục, độ tin cậy giá theo nhóm, xuất xứ (17/11) — **đã đo chỉ đọc; chưa quyết thiết kế**

**Bài toán và vai trò**: giảng viên yêu cầu phục vụ người lập báo giá ở bệnh viện, tra theo danh mục chứ không chỉ theo tên, biểu đồ có ý nghĩa. Cần biết dữ liệu hiện có hỗ trợ đến đâu trước khi dựng trang tra cứu.

**Đầu vào → đầu ra**: `gold.fact_trung_thau`, `dim_nhom_hang`, `dim_xuat_xu`, Silver (`model_raw`, `product_group_source`), Bronze (toàn bộ trường), `config/reference/bhyt_phu_luc_01.csv` → số đo ở `reports/hospital_orientation/REPORT.md`.

**Quyết định và hàm chính**: nhóm hàng đã có luật HS → từ khóa → đa số theo key → `Chưa phân loại` (`product_groups.py`); mã mục BHYT (351) CHƯA nối vào sản phẩm, nhóm chỉ ở cấp N01–N09. Đo "độ tin cậy giá" bằng ba thước: % dòng nằm trong sản phẩm lặp lại (≥ 3 và ≥ 10 dòng sạch), % ô `model_raw` chứa nhiều mã (`,` `;` `/` hoặc xuống dòng; cận trên vì `/` có thể nằm trong một mã), độ rộng khoảng giá giữa các sản phẩm. So xuất xứ: cùng `product_key` gần như không đo được vì khóa đã chứa hãng; thay bằng cùng tên hàng + đơn vị (khớp tên chính xác, 200–270 cặp), nên chỉ là chỉ báo thô.

**Ví dụ số thật** (đã chạy 17/11): `Vật tư phòng xét nghiệm` 45,8% dòng ở sản phẩm ≥ 10 dòng sạch, 4,0% model nhiều mã → giá tham khảo đáng tin; `N06` (cấy ghép) 26,0% và 48,6% nhiều mã → chỉ nên liệt kê. Chi tiết và hạn chế: báo cáo.

**Hạn chế**: nhận định chưa kiểm với người dùng thật; vùng xuất xứ do tôi chọn; trung vị tỷ lệ không có khoảng tin cậy; `Chưa phân loại` 18,73% dòng.

**Tự kiểm tra**: (a) Vì sao so giá theo xuất xứ trong cùng `product_key` gần như không đo được? (b) Vì sao `% nhiều mã` chỉ là cận trên? (c) Khi nào "nhiều dòng lặp lại" vẫn không đủ để tin giá tham khảo của một nhóm?

**Gợi ý đáp án**: (a) `product_key` chứa hãng, mà xuất xứ gần như trùng hãng nên mỗi sản phẩm hầu như chỉ có một xuất xứ. (b) Dấu `/` hoặc `,` có thể nằm trong một mã duy nhất (vd "A/B"); regex không phân biệt được. (c) Khi sản phẩm lặp lại nhưng là dòng sản phẩm gộp nhiều cấu hình (model chung), hoặc khoảng giá trong nhóm rất rộng nên phải tra theo sản phẩm chứ không theo nhóm.

### 5.11 Chuẩn bị dữ liệu sạch trước khi chạy lại Silver: đo và mô phỏng 6 mục (23/11) — **đã đo chỉ đọc; chưa sửa Silver/config; chờ duyệt từng mục**

**Bài toán và vai trò**: chủ dự án chốt (23/11) sẽ chạy lại Silver MỘT lần gộp mọi sửa lỗi, và ưu tiên tầng "loại hàng" (tên chung + đơn vị gốc, không có hãng) để tra như bệnh viện xin báo giá. Tầng đó chỉ dùng được nếu tên, hãng, model, nhóm, xuất xứ sạch. Mỗi sửa được ĐO và MÔ PHỎNG trước (số dòng/sản phẩm bị ảnh hưởng, trước/sau trên mẫu ngẫu nhiên có seed và mẫu nhiều dòng nhất) để chủ dự án duyệt từng mục, rồi mới đưa vào code/config.

**Đầu vào → đầu ra**: Silver run `20261115_184419_043679` (Parquet) + Gold qua `ATTACH READ_ONLY` → `reports/silver_rerun_prep/` (`t0_` Bronze mới, `t1_` tên, `t2_` hãng, `t3_` model, `t4_` nhóm, `t5_` xuất xứ; mỗi mục có script và báo cáo markdown). Kỹ thuật mô phỏng chung: tính lại bằng chính hàm của pipeline với cấu hình đã vá trong bộ nhớ (vd `identity.manufacturer_key` với alias đã bỏ), và kiểm khung mô phỏng trùng Silver trước (100% khớp ở mục hãng).

**Hàm/quyết định chính**: (1) `clean_display_name` (bỏ nháy, gạch đầu dòng, số thứ tự, mã catalogue trùng model; GIỮ số đầu của tên hóa chất: chỉ bỏ số khi đứng sau gạch, dạng `(n)` hoặc `n.`/`n)` + khoảng trắng + chữ cái); (2) `split_codes` đếm mã trong ô model: tách theo xuống dòng/`;`/dấu phẩy ngoài số/`hoặc`; dấu `/` không tách; (3) từ khóa bổ sung cho nhóm hàng đặt vào một mục RIÊNG chỉ dùng khi luật cũ không khớp, nên không đổi nhóm của dòng đã có; (4) vùng xuất xứ là một cột ở Gold (`dim_xuat_xu`), không cần Silver.

**Ví dụ số thật** (đã chạy 23/11): `Thuốc thử xét nghiệm định lượng\nurea/urea nitrogen` — chỉ lấy dòng đầu cho "Thuốc thử xét nghiệm định lượng" (mất tên chất), nối dòng ngắn cho tên đầy đủ; 66.478 dòng model nhiều mã (regex thô báo ~109 nghìn: thừa vì `9003/003`, mô tả, xuống dòng cuối); 186 từ khóa mới phân loại thêm 43.506 dòng "Chưa phân loại" (23,2%). Các nhãn đúng/sai là của trợ lý, chưa được chủ dự án duyệt.

**Hạn chế**: số đo trên Silver cũ (1.001.706 dòng), không phải Bronze mới (1.030.452 dòng); regex tên hiển thị hãng còn lỗi (xem báo cáo); luật "hòa → tên ngắn hơn" đổi tên đại diện của 17.417 sản phẩm chỉ vì hòa và có ca đổi sai nghĩa; mẫu 50 dòng do AI chấm.

**Tự kiểm tra**: (a) Vì sao tên hóa chất như `1-butanol` không bị bỏ số đầu còn `12. Chỉ Caresilk` thì bị bỏ? (b) Vì sao cần xóa `lru_cache` của `manufacturer_key` khi mô phỏng đổi alias? (c) Vì sao đặt từ khóa mới vào mục dự phòng thì không đổi nhóm của dòng đã phân loại?

**Gợi ý đáp án**: (a) Số liền với ký tự khác (`-`, `,`, `%`) là một phần tên hóa học; số + dấu chấm/ngoặc + khoảng trắng + chữ cái là số thứ tự danh sách. (b) Hàm được cache theo chuỗi gốc; đổi alias mà không xóa cache sẽ trả kết quả cũ (lần chạy đầu cho 0 dòng đổi). (c) Mục dự phòng chỉ được xét khi mọi luật hiện hành không khớp, nên các dòng đã có nhóm giữ nguyên theo cấu tạo; còn trộn vào mục chính thì cụm dài hơn thắng và đổi nhóm của 3.132 dòng trong mô phỏng.

### 5.12 Chạy lại Silver trên Bronze mới: gắn cờ thay vì sửa key, nhóm hàng dự phòng (23/11) — **đã áp và chạy Silver; Gold đã nạp từ Silver này lúc 15:25 (22/22), chưa có lớp loại hàng**

**Bài toán và vai trò**: sau khi kéo thêm Bronze (mốc báo cáo 23/11), chạy lại Silver MỘT lần gộp các sửa chủ dự án duyệt. Nguyên tắc phân tầng: Silver chỉ nhận sửa ảnh hưởng ĐỊNH DANH và CỜ; thứ chỉ để HIỂN THỊ làm ở Gold, để đổi được mà không chạy lại Silver.

**Đầu vào → đầu ra**: Bronze 187 file JSONL → `src/equipments_silver.py` → Silver 187 file Parquet (run `20261123_125221_299319`, 1.030.452 dòng) + hai cột cờ mới. Bản sao lưu Silver cũ: `data/silver_backup_20261115_184419_043679_pre_2311/`.

**Hàm/quyết định chính**: (1) `identity_fixes.split_model_codes`: đếm mã trong ô model, `/` KHÔNG là dấu tách vì nằm trong mã ("9003/003"); chỉ gắn cờ `model_nhieu_ma` để Gold quyết có hiện giá tham khảo hay không, không đổi `comparison_key` (tách mã 1/n sẽ thêm ~442 nghìn dòng ảo và đổi hạt của fact). (2) `product_groups.fallback_match`: từ khóa mới đặt ở mục `keywords_fallback`, chỉ chạy khi hs và từ khóa chính đều không khớp, nên dòng đã có nhóm không bao giờ đổi (đo: 0 dòng); nếu trộn vào `keywords` chính thì 3.132 dòng đổi nhóm, có lỗi điện cực → hóa chất. (3) An Phú: bỏ bí danh `an phú` trần, gộp hai tên dược phẩm về `cpdp và tbyt an phú` để không nối nhầm với `đầu tư y tế an phú`.

**Ví dụ số thật** (đã chạy): Silver 1.001.706 → 1.030.452 dòng (id chung 999.335; 31.117 mới, 2.371 biến mất); identified 64,18% → 64,97%; `Chưa phân loại` 18,73% → 14,36% (phần lớn do luật mới: −4,40 điểm trên id chung); `model_nhieu_ma` 71.694 dòng; `manufacturer_nhieu_hang` 789 dòng. Chi tiết tách "do dữ liệu" và "do luật": `reports/silver_rerun_prep/compare_run.md`.

**Hạn chế**: bước đơn vị tương đương chạy trên toàn bộ dữ liệu nên 488 dòng id chung đổi `unit_compare` do dữ liệu mới (lẫn vào phần "luật"); nhãn đúng/sai của 50 mẫu nhóm hàng là của trợ lý AI, chưa duyệt; địa danh trần mới chưa áp; Gold chưa nạp lại nên `gold` vẫn là run 15/11.

**Sự cố vận hành**: lần chạy Silver đầu bị dừng giữa chừng khi container khởi động lại (log dừng sau bước "Đơn vị tương đương"; Parquet đã ghi nhưng chưa có bước nhóm đa số, summary, CSV). Script ghi đè từng file qua file tạm nên chạy lại sạch; chạy tách khỏi phiên terminal bằng `setsid nohup`, log ghi vào `logs/`.

**Tự kiểm tra**: (a) Vì sao `9003/003` là một mã còn `RQ9140A, RQ9140B` là hai? (b) Vì sao từ khóa mới nằm ở `keywords_fallback` chứ không trộn vào `keywords`? (c) Vì sao so sánh hai run phải chỉ xét các id có ở cả hai?

**Gợi ý đáp án**: (a) `/` nối các phần của cùng một mã sản phẩm, còn dấu phẩy/chấm phẩy/xuống dòng ngăn cách các mã độc lập. (b) Để dòng đã có nhóm không đổi và không gây lỗi như điện cực → hóa chất (từ khóa chung "định lượng"). (c) Tách tác động của luật mới (cùng dữ liệu thô) khỏi tác động của dữ liệu mới (id mới, id biến mất).

### 5.13 Tầng loại hàng: luật khớp tên + đơn vị gốc, nhãn báo giá (23/11) — **đã soạn và mô phỏng chỉ đọc; chưa duyệt, chưa vào Gold**

**Bài toán và vai trò**: bệnh viện xin báo giá theo TÊN CHUNG + ĐƠN VỊ GỐC (ví dụ "Cholesterol" theo ml, "Đầu típ 10µL có lọc" theo hộp), không theo hãng/model. `comparison_key` (hãng|model|đơn vị) quá hẹp cho việc này, nên cần một tầng "loại hàng" phía trên: khoảng 100 loại phổ biến định nghĩa bằng luật duyệt tay, sản phẩm khác tìm tự do.

**Đầu vào → đầu ra**: Silver run mới (qua bảng làm việc `prod`/`fact` trong `data/work_loai_hang.duckdb`) + `config/loai_hang_rules_draft.csv` → bảng gán sản phẩm → loại hàng, thống kê giá theo đơn vị gốc, mẫu soát 60 cặp, đối chiếu 50 dòng báo giá `vidu.xlsx` (`reports/loai_hang_v1/`).

**Hàm/quyết định chính**: (1) `engine.classify`: khớp tên (tất cả từ bắt buộc, không từ loại trừ, ranh giới chữ-số) rồi xét đơn vị; sản phẩm khớp nhiều luật lấy luật ưu tiên nhỏ nhất. (2) Đơn vị gốc là điều kiện gộp giá: hóa chất bán theo "hộp" không quy đổi ml/test nên chỉ liệt kê; vì vậy mỗi chất phân tích có hai loại hàng (ml và test). (3) Loại trừ chống nhầm: HDL/LDL với Cholesterol toàn phần, calibrator/control với thuốc thử, mỗi cỡ (5ml, 10ml, 24G, 200µL) là loại hàng riêng, tên liệt kê nhiều cỡ không gán. (4) Nhãn báo giá 4 mức theo P25–P75, ≥ 10 lần hoặc ≤ 0,1 lần trung vị, và dưới 3 kết quả; luôn kèm % chênh.

**Ví dụ số thật (đã chạy)**: 126 luật gán 16.622 sản phẩm (7,84%) / 95.424 dòng identified (14,25%); 14.429 sản phẩm khớp tên nhưng khác đơn vị chỉ liệt kê. Đối chiếu `vidu.xlsx`: 49/50 dòng có loại hàng; Cholesterol báo 7.000 đ/ml so với trung vị 12 tháng 5.270 đ/ml (+32,8%, trong P25–P75). Phép thử đầu bắt được lỗi luật: "băng ca" khớp nhầm "băng cá nhân", "tiết trùng" khớp nhầm "không tiệt trùng", ống ly tâm theo túi lẫn theo cái (lệch 800.000 lần).

**Hạn chế**: bản nháp chưa duyệt; nhãn đúng/sai của mẫu soát để trống; calibrator/control lẫn mọi chất phân tích; giả định quy đổi giá `vidu.xlsx` (nghìn đồng khi thành tiền là số thuần nhỏ) chưa được xác nhận; tên sản phẩm lấy từ tên phổ biến nhất của `comparison_key`.

**Tự kiểm tra**: (a) Vì sao "Cholesterol theo ml" và "theo test" là hai loại hàng? (b) Vì sao phải loại trừ "chất hiệu chuẩn" khỏi luật thuốc thử? (c) Nhãn "nghi sai số/đơn vị" xuất hiện khi nào và nó cho biết điều gì?

**Gợi ý đáp án**: (a) Giá theo ml và theo test không cùng đơn vị, gộp sẽ cho trung vị vô nghĩa; chỉ gộp khi `base_unit` khớp. (b) Chất hiệu chuẩn cùng tên chất phân tích nhưng đắt gấp hàng chục lần và là hàng khác; để lẫn sẽ làm lệch trung vị. (c) Khi giá báo ≥ 10 lần hoặc ≤ 0,1 lần trung vị: thường do nhập sai đơn vị hoặc đơn giá/thành tiền, không phải giá thật.

### 5.14 Loại hàng v2: họ hàng + trục thuộc tính, vào Gold, công cụ rà danh mục (23/11) — **đã viết, chạy mẫu `--sample 24` và 317 test; đã nạp Gold 18:37 (33/33); v3 ở mục 5.16**

**Bài toán và vai trò**: soát mẫu bản nháp cho 57/60 đúng (95,0%); 3 cặp sai thuộc hai kiểu lỗi chung: (A) khớp nhầm phụ kiện ("Nắp ống PCR" khớp luật "Ống PCR"), (B) bỏ qua thuộc tính phân biệt (nước cất 1 lần vs 2 lần; test nhanh kháng nguyên vs kháng thể). Thay vì sửa từng ca, đổi cơ chế để mọi luật hưởng: danh từ chính + họ hàng với trục thuộc tính. Đồng thời đưa loại hàng, tên hiển thị sản phẩm/hãng và nhóm nước sản xuất vào Gold để Power BI và công cụ rà báo giá dùng.

**Đầu vào → đầu ra**: Silver run `20261123_125221_299319` + `config/loai_hang_rules.csv`, `loai_hang_truc.csv`, `loai_hang_phu_kien.csv`, `origin_regions.csv`, `manufacturer_display_overrides.csv` → `dim_loai_hang`, các cột mới ở `dim_san_pham`/`dim_hang`/`dim_xuat_xu`, `mv_dong_sach_loai_hang`, `v_tra_cuu_loai_hang`, `v_gia_theo_nhom_nuoc`, `v_tra_cuu_gia` (cột mới). `check_quotes.py`: file báo giá → Excel kết quả có nhãn 4 mức.

**Hàm/quyết định chính**: (1) `loai_hang.Catalog.classify`: bỏ họ nếu tên bắt đầu bằng từ phụ kiện; họ khớp khi đủ từ bắt buộc; mỗi trục phải ra đúng một giá trị, thiếu hoặc mâu thuẫn thì không gán; hòa ưu tiên thì không gán. (2) Loại hàng không chứa đơn vị gốc; thống kê giá tách theo (loại hàng, đơn vị gốc). (3) `display_names.pick_display_name`: đếm không phân biệt hoa thường rồi lấy biến thể gốc phổ biến nhất. (4) `sql/gold/03_loai_hang.sql`: `mv_dong_sach_loai_hang` giữ dòng sạch trong 36 tháng tính từ ngày mốc dữ liệu (max `ngay` trong fact); view chọn cửa sổ 12, 24 hoặc 36 tháng (cửa sổ nhỏ nhất có ≥ 3 dòng). (5) `check_quotes.py` import cùng `src/loai_hang.py`, không chép luật.

**Ví dụ số thật (đã chạy)**: 67 họ, 25 trục, 154 loại hàng có sản phẩm; gán 24.497 sản phẩm / 120.070 dòng identified (17,94%; nháp 14,25%); 20.821 sản phẩm không gán vì thiếu trục; 22 cặp vào hàng đợi soát giá. `--sample 24`: 126.381 dòng, 42/42 điều kiện đạt, 143 loại hàng, 229 dòng thống kê. `vidu.xlsx`: Cholesterol 7.000 đ/ml, trung vị 5.270 (+32,8%, trong mức phổ biến).

**Hạn chế**: luật chưa duyệt; mẫu v2 (20 cặp) chờ chủ dự án chấm; hệ máy đóng/mở chưa tách nên P25–P75 hóa chất rộng; đo trên bảng làm việc chứ chưa phải Gold nạp lại (Gold hiện có là lượt 23/11 15:25, trước lớp loại hàng); khoảng 20% sản phẩm khớp họ nhưng không gán vì thiếu thuộc tính.

**Tự kiểm tra**: (a) Vì sao "Nắp ống PCR" không được gán "Ống PCR"? (b) Vì sao thiếu một trục thì không gán thay vì gán vào giá trị phổ biến nhất? (c) Vì sao cửa sổ giá tính theo ngày mốc dữ liệu thay vì ngày hôm nay?

**Gợi ý đáp án**: (a) Danh từ chính của tên là "nắp"; loại hàng xác định theo danh từ đầu tên, không theo từ khóa xuất hiện bất kỳ đâu. (b) Gán đoán sẽ trộn hai mặt hàng khác giá (1 lần/2 lần, kháng nguyên/kháng thể) vào một trung vị; chọn không gộp khi không chắc. (c) Dữ liệu dừng ở ngày kéo; tính theo hôm nay sẽ làm cửa sổ 12 tháng thiếu dần khi bảng không được nạp lại.

### 5.15 Kiểm kê luật: phân biệt từ điển, luật tổng quát, quyết định duyệt và vá (23/11) — **đã đo chỉ đọc; chưa sửa luật**

**Bài toán và vai trò**: nhiều luật cũ được viết để chữa từng trường hợp, nên khi có dữ liệu mới người ta phải sửa lại. Kiểm kê xếp mỗi luật vào đúng một trong bốn loại: `tu_dien` (danh sách sự thật về thế giới), `tong_quat` (luật cấu trúc áp cho mọi giá trị cùng dạng), `quyet_dinh_duyet` (quyết định của người, lưu theo nội dung, có lý do) và `va` (ngoại lệ cho chính luật của mình, khóa theo vị trí, hoặc nằm cứng trong code). Chỉ loại `va` cần cơ chế thay thế.

**Đầu vào → đầu ra**: `config/*`, `src/equipment_normalization/*.py`, `src/equipments_silver.py`, `src/gold_load.py`, các script sinh config trong `reports/` + Silver run `20261123_125221_299319` → `reports/rules_audit_v1/` (`inventory.csv`, `M2_confusion.csv`, `M3_agreement.csv`, `M4_candidates.csv`, `M5_candidates.csv`, `stale_decisions.csv`, `REPORT.md`).

**Hàm/quyết định chính**: tái hiện `manufacturer_key` trên giá trị hãng phân biệt (khớp 100% với Silver) rồi bỏ riêng từng mục `identity_rules.json` để đếm số dòng đổi key; dựng lại cụm hãng từ bảng quyết định theo nội dung (M1) thay cho rank; đo M2 (bỏ token chung theo tần suất, độ giống rapidfuzz trên 182 cặp) và M3 (tên trần theo cấu trúc).

**Ví dụ số thật (đã chạy)**: 46 mục: `tu_dien` 25, `tong_quat` 7, `quyet_dinh_duyet` 3, `va` 11. M1: 115/115 cụm trùng. `FORCE_MERGE` rank 79: 0 dòng vì hai key cuối đã trùng. Bỏ `NO_MERGE`: 12 key đổi cụm. 7 alias v1.5 không còn dòng; 3/363 cụm v3 có key hai phía đã khác. M2 tốt nhất 156/161 cạnh gộp giữ được nhưng chỉ tự loại 7/21 cặp không gộp: đồng thuận 89,6% (gộp tất cả: 88,5%). Ngưỡng Gold n≥3: nếu đổi 3→2 thì `no_group` 195.387→135.403.

**Hạn chế**: phân loại là nhận định của trợ lý AI, chưa được chủ dự án duyệt; M1 sinh bảng từ chính nguồn cũ nên chỉ chứng minh không mất thông tin, không chứng minh quyết định đúng; M3, M4, M5 chưa có nhãn người; `dong_anh_huong` không cùng nghĩa giữa các mục và không cộng được.

**Tự kiểm tra**: (a) Vì sao một quyết định khóa theo số rank là `va` dù người duyệt đúng? (b) Vì sao M1 trùng 100% chưa đủ để kết luận các quyết định đúng? (c) Vì sao M2 tự loại ít cặp "không gộp" dù giữ được 96,9% cạnh gộp?

**Gợi ý đáp án**: (a) Rank là chỉ số trong file sinh tự động; khi sinh lại ứng viên, thứ tự đổi thì quyết định trỏ sang cặp khác, nên quyết định phải khóa theo giá trị. (b) Bảng M1 dựng từ chính kết quả cũ; trùng chỉ cho thấy biểu diễn mới không làm mất thông tin. (c) Các cặp ở đây đều đã có độ giống toàn khóa ≥ 90%; bỏ token chung chỉ làm tên riêng giống nhau hơn nữa cho cặp như `anh phát`/`an phát`, không phân biệt được hai công ty khác nhau.

### 5.16 Loại hàng v3: danh từ đầu, mã Latin có dấu, combo, vai trò (23/11) — **đã viết, 339 test, `--sample 24` 42/42; chưa nạp Gold đầy đủ; luật và nhãn AI chưa duyệt**

**Bài toán và vai trò**: v2 gán loại hàng bằng từ khóa trong tên nên nhận nhầm khi tên chỉ NHẮC TỚI một thứ (đệm giường bệnh nhân bị gán thành giường bệnh nhân; một tên có hai vai trò vẫn được gán một). v3 thêm bốn điều kiện chung để không gán khi tên mơ hồ: danh từ đầu của tên phải là danh từ đầu hợp lệ của họ; mã Latin ngắn (AST, GOT, CA) không khớp từ tiếng Việt có dấu trùng khi bỏ dấu (gót); tên ghép nhiều sản phẩm bằng `+` là combo; trục có hai giá trị khớp cùng lúc là mâu thuẫn. Một điều không gán thì tốt hơn một điều gán sai, vì loại hàng sai thì khoảng giá "phổ biến" sai và báo giá bị kết luận sai.

**Đầu vào → đầu ra**: Silver run `20261123_125221_299319` + `config/loai_hang_{rules,truc,phu_kien,tu_mo_dau,dau_danh_tu,tu_viet}.csv` → loại hàng từng sản phẩm; `reports/loai_hang_v1/REPORT_v3.md` và các file review.

**Cách làm**: (1) danh từ đầu = từ đầu của tên sau khi bỏ từ mở đầu chung; danh sách cho từng họ sinh từ dữ liệu: một từ đầu được phép nếu chiếm ≥ X% sản phẩm của họ (X = 10%) hoặc là từ đầu của từ khóa chủ dự án khai báo; họ theo chất phân tích không áp dụng. (2) `norm_latin` giữ dấu thành `§` để mã ASCII ngắn chỉ khớp chữ không dấu thật; ngoại lệ là các từ có dấu thường gặp (`con`, `gac`) sinh từ dữ liệu. (3) combo: tách `+` ngoài ngoặc, mỗi vế cần bắt đầu bằng danh từ đầu của một họ. (4) bật từng bước và đo độ phủ bằng `evaluate_v3.py`.

**Ví dụ đời thường (tự tạo)**: tên "Đệm giường bệnh nhân" có từ "giường bệnh nhân" nhưng danh từ đầu là "đệm", nên không phải giường. "Bình oxy + Bộ làm ẩm + Mask thở" là một gói hai ba thứ, nên không có giá một loại hàng. Ví dụ thật: `GIUONG-BN` stt 4 và `SH.GLU.HIEU_CHUAN` stt 8 của mẫu v2 (nhãn sai do AI chấm, chưa duyệt) đều không còn được gán.

**Kết quả đo**: phủ dòng (cùng tiêu chí v2) 17,94% → 17,57% (giảm 0,37 điểm; ngưỡng dừng 3); phần lớn mức giảm do danh từ đầu (571 sản phẩm / 1.580 dòng), 501 sản phẩm bị loại hẳn bởi luật này; `review_queue` 22 → 18 cặp (`MASK.THO_OXY` 130,68 → 3,11; `PHIM-XQ` 71,21 → 1,31; DIEN-CHAM, HH.RUA, LAM-KINH... không đổi). Tên hiển thị: 637 tên đổi, 406 có thêm token định danh, 65 mất token định danh.

**Hạn chế**: chưa ai chấm đúng/sai mẫu 20 sản phẩm bị loại và mẫu 30 cặp mới; X = 10% và ngưỡng tên chung (0,1%, 5%, 2 từ) do tôi chọn, chưa duyệt; `ly_do = dau_danh_tu` ở 151.506 sản phẩm gồm cả sản phẩm vốn không thuộc loại hàng nào; số đo "sau tách trục" của `de_xuat_truc_v3.csv` dùng mẫu tên do AI soạn, chưa duyệt, DX4 không ủng hộ; đơn vị đóng gói không rõ chưa làm vì chưa có quyết định chủ dự án.

**Câu hỏi giảng viên có thể hỏi**: vì sao loại sản phẩm thay vì gán nhiều nhãn? (một sản phẩm một loại hàng để thống kê giá không đếm trùng); X = 10% từ đâu? (tham số thử, chưa duyệt, có thể thay bằng ngưỡng khác và đo lại bằng `v3_steps.py`).

### 5.17 Pha 2 kiểm kê luật: bảng quyết định theo nội dung, luật lỗi gõ pháp nhân, chạy lại Silver (24/11) — **đã viết, Silver chạy lại, 356 test, `--sample 24` 42/42; Gold đầy đủ chưa nạp lại**

**Bài toán và vai trò**: nhiều quyết định duyệt cũ nằm trong code dưới dạng số thứ tự ("không gộp cặp 73, 78..."). Khi danh sách ứng viên sinh lại, số thứ tự đổi và quyết định trỏ nhầm cặp. Pha 2 đổi chúng thành một bảng, mỗi dòng là một quyết định gắn với chính hai tên hãng, kèm lý do và người duyệt, rồi sửa các lỗi lặp lại bằng luật chung thay vì thêm từng alias.

**Đầu vào → đầu ra**: nhãn M4/M5/M6 và phát hiện mới của kiểm kê (5.15), Silver run `20261123_125221_299319` → `config/review_decisions.csv`, luật mới trong `identity_rules.json`, Silver run `20261123_231420_184449`.

**Cách làm**: (1) dựng bảng từ các quyết định rank cũ (đổi sang key hãng cuối), tái tạo cụm bằng Union-Find CHỈ từ bảng và so với cụm cũ trước khi thêm luật mới (115/115 cụm, 1.818/1.818 alias, và toàn bộ 44.368 giá trị hãng cho kết quả giống hệt). (2) Luật lỗi gõ: token cuối của key cách một token pháp nhân Latin dài ≥ 6 ký tự không quá 1 phép sửa (thêm, bớt, thay) thì bị cắt; kiểm trên 75 key đã soát và liệt kê mọi key ngoài 75 (0). (3) Bật/tắt từng mục riêng (`variants.py`) để quy từng giá trị bị đổi về đúng một mục; sau khi chạy Silver, mọi dòng khác được quy về mục (1.158 dòng, 0 không quy được). (4) Báo cáo quyết định lỗi thời mỗi lượt Silver, chỉ đọc.

**Ví dụ đời thường (tự tạo)**: tên công ty "Zeta Coporation" (gõ thiếu một chữ "r") và "Zeta Corporation" là cùng công ty; luật cắt cả hai về "zeta". Nếu chỉ thêm alias cho từng lỗi gõ thì mỗi lần gặp lỗi mới lại phải thêm tay. Ví dụ thật: "Hopf, Ringleb & Co. GmbH & CIE (HORICO)" và bản không có (HORICO) về cùng một key nhờ alias duyệt.

**Kết quả đo**: identified 64,9687% → 64,9383% (−313 dòng, vì thêm câu tham chiếu); số `comparison_key` 212.088 → 211.876; 983 dòng đổi `manufacturer_key`, 327 dòng đổi `model_status`.

**Hạn chế**: nhãn M4/M5 là của trợ lý AI (chủ dự án đã chốt dùng); `chi tiết theo` làm vài model dạng danh sách mã mất mã thật (chưa duyệt); `union_find_aliases.py` đã đổi sang đọc bảng nhưng chưa chạy lại đầy đủ; 28 alias nay hết dòng chưa được xóa.

**Câu hỏi giảng viên có thể hỏi**: vì sao không thêm 75 alias? (luật chung bắt cả lỗi gõ mới, và test đảm bảo 75 ca đã soát vẫn bị bắt); làm sao biết thay đổi này không làm hỏng dữ liệu cũ? (tắt mọi mục mới thì kết quả trùng run cũ 100% ở mức giá trị).

### 5.18 Loại hàng v4/v5: sửa lỗi bằng cơ chế chung, dung sai lỗi gõ theo từ hiếm (24/11, 29/11) — **đã viết, 403 test, `--sample 24` 34/34; chưa nạp Gold đầy đủ; nhãn AI chưa duyệt; mục C chờ chủ dự án**

**Bài toán và vai trò**: mẫu soát v3 (82,1%) và v4 (86,7%) cho thấy mỗi lỗi gán sai có một nguyên nhân chung: tên nhắc tới thứ khác ("không filter", "glucose-6-phosphate", "chưa tiệt trùng"), danh sách nhiều chất/loại mẫu, từ lĩnh vực khác, hoặc danh từ đầu bị loại oan do đồng nghĩa và lỗi gõ. v4/v5 sửa từng nguyên nhân bằng một cơ chế trong `src/loai_hang.py` và dòng config, không viết tên sản phẩm vào code.

**Đầu vào → đầu ra**: Silver run `20261123_231420_184449`, bảng tên hiển thị v4, nhãn AI ở `reports/loai_hang_v1/*_claude.csv`, `config/loai_hang_*.csv` → loại hàng từng sản phẩm, độ phủ 17,41% (v3 17,57%, v4 17,36%), hai cột mới của `v_tra_cuu_loai_hang`.

**Cách làm**: (1) danh từ đầu: thêm 38 từ duyệt, nhóm dùng chung, bỏ nhãn danh sách, xét mọi ranh giới mở đầu; (2) phủ định (có "chưa"), cụm ghép gạch nối, khoảng giá trị, nhiều chất, lĩnh vực, loại mẫu; (3) dung sai lỗi gõ: so trên dạng CÓ DẤU và chỉ cho từ hiếm (< 10 sản phẩm). So bỏ dấu làm nhuộm/nhóm, bình/định chỉ cách 1 ký tự nên bị cho qua oan; từ phổ biến là từ thật, không phải lỗi gõ; (4) COMBO phải có cả kháng nguyên và kháng thể; (5) đo từng cơ chế bằng cách hoàn nguyên riêng nó, và dựng lại bản v4 bằng cách hoàn nguyên mọi thay đổi 29/11 (khớp đúng số cũ); (6) `v_tra_cuu_loai_hang` thêm `khoang_gia_chua_dong_nhat` (cặp thuộc hàng đợi rà khoảng giá) và `don_vi_dong_goi` (đơn vị gốc là bao bì).

**Ví dụ đời thường (tự tạo)**: chấm chính tả cho tên hàng: "nhuộm" khác "nhóm" dù chỉ lệch một nét, vì cả hai đều là từ có thật và hay gặp; còn "tess" khác "test" mà không ai viết "tess" nên mới là lỗi gõ. Quy tắc "chỉ sửa từ hiếm, so cả dấu" mô phỏng đúng việc người đọc tin từ quen thuộc và nghi từ lạ.

**Kết quả đo**: dung sai 51 ca/6.299 sản phẩm → 7 ca/8 sản phẩm; 0/42 ca S còn lọt (một phần nhờ danh sách từ cưỡng bức theo nhãn S: luật tần suất đơn thuần còn để lọt 7 ca); ảnh hưởng thật của lỗi cũ chỉ 1 sản phẩm vì các điều kiện trục vẫn chặn. Mẫu bị loại 11/11 và 8/8; mẫu v3, v4 mọi ca S hết sai và mọi ca D giữ đúng.

**Hạn chế**: mục C chưa áp (tắt hai mặc định không đạt làm độ phủ giảm 5,26 điểm, vượt ngưỡng 3); `catheter`, `thanh` khai báo trực tiếp chờ xác nhận; nhãn S/D/? là của trợ lý AI; quy tắc cụm ghép áp cả cho mục loại trừ (`sars-cov-2`) chưa đo; Gold PostgreSQL chưa có v5.

**Câu hỏi giảng viên có thể hỏi**: vì sao không đặt N = 3 hay 100? (N = 10 nằm giữa tần suất cao nhất của lỗi gõ thật nhãn D là 5 và thấp nhất của từ thật phổ biến); vì sao lỗi dung sai nặng mà độ phủ gần như không đổi? (lỗi nằm ở bước kiểm danh từ đầu của hàng nghìn sản phẩm, nhưng chỉ 1 sản phẩm không bị điều kiện trục chặn sau đó); đã kiểm cách nào rằng bản dựng lại v4 là v4? (khớp đúng 23.351 sản phẩm / 116.143 dòng của lần đo trước, có assert).

### 5.19 `run_pipeline.py`: điều phối định kỳ và lập lịch Windows (29/11) — **đã viết, 22 test, đã chạy thật trên Windows 29/11 (hai lượt); chưa có lượt do lịch tự kích hoạt**

**Bài toán và vai trò**: mỗi tuần phải kéo dữ liệu mới, dựng lại Silver, nạp Gold và để lại dấu vết lượt chạy. Làm thủ công dễ bỏ sót bước hoặc chạy chồng; một bước lỗi mà vẫn chạy tiếp thì Gold có thể nạp từ Silver hỏng. `run_pipeline.py` là lớp mỏng nối ba lệnh đã có (D8, D9).

**Đầu vào → đầu ra**: ba lệnh `equipments_crawl.py`, `equipments_silver.py`, `gold_load.py` → log `logs/pipeline_<run_id>.log`, mã thoát, một dòng ở `etl.etl_run_log` (schema `etl`, DDL `sql/gold/04_etl_run_log.sql`), khóa `data/pipeline.lock`. Windows Task Scheduler gọi `scripts/run_pipeline.ps1` (`docs/gold_setup.md` mục 3c).

**Cách làm**: mỗi bước là tiến trình riêng cùng `sys.executable`; bước lỗi thì dừng ngay và trả mã của bước (Gold cũ giữ nguyên vì `gold_load.py` chỉ đổi tên schema khi qua đối chiếu); khóa tạo nguyên tử, quá 12 giờ là khóa chết, báo rồi mới gỡ; tiến trình con chạy `PYTHONUTF8=1` vì Windows dùng cp1252 khi chuyển hướng; nhật ký nằm ngoài `gold` vì `gold` bị thay mỗi lượt mà nhật ký phải giữ cả lượt lỗi. Việc 0: crawler dò `docCount` của mọi chunk mỗi lượt (≈ 200 request, ≥ 6,7 phút); chưa sửa, chờ duyệt.

**Ví dụ đời thường (tự tạo)**: dây chuyền ba công đoạn có công tắc dừng khẩn: công đoạn giữa hỏng thì băng chuyền dừng, hàng của tuần trước vẫn nằm trên kệ; một tấm biển "đang chạy" trên cửa xưởng ngăn hai ca làm cùng lúc, và biển quá 12 giờ không ai gỡ thì coi là biển bỏ quên.

**Kết quả đo**: 22 test (thứ tự bước, dừng khi lỗi, khóa, `--dry-run`, UTF-8, nhật ký); DDL trên DuckDB và PostgreSQL thật (trong `BEGIN ... ROLLBACK`); `compare_silver.py` chỉ đọc: Silver hiện tại khớp hết bản sao run mốc (73 cột, 0 khác biệt), và báo đúng số khác biệt khi so với run cũ.

**Kết quả chạy thật 29/11 (Windows)**: lượt `--skip-crawl` silver 283 s, gold 295 s; lượt đủ bước crawl 494 s, silver 307 s, gold 298 s, 1.031.433 dòng; `etl.etl_run_log` ghi đủ hai dòng. Đường dẫn có chữ có dấu, wheel Windows của `pyarrow==26.0.0` và `duckdb==2.0.0` chạy được.

**Hạn chế**: `schtasks` bị bỏ vì PowerShell 5.1 làm rơi dấu nháy kép (dùng `Register-ScheduledTask`); task chỉ chạy khi người dùng đăng nhập; chưa có lượt do lịch tự kích hoạt; khóa theo tuổi, không kiểm tiến trình còn sống; số `crawl_rows` lấy từ checkpoint; Power BI vẫn làm mới bằng tay (D10).

**Câu hỏi giảng viên có thể hỏi**: vì sao nhật ký nằm ngoài `gold`? (`gold` bị `DROP`/đổi tên mỗi lượt, nhật ký sẽ mất); nếu máy tắt giữa chừng? (khóa còn lại; sau 12 giờ lượt sau báo khóa chết rồi chạy; dòng `running` trong nhật ký cho biết lượt bị ngắt); vì sao mỗi lượt vẫn dựng lại toàn bộ? (D6: Silver và cờ giá đều tính trên toàn tập).

### 5.20 Vì sao Power BI nạp view `v_fact_trung_thau_pbi` thay vì bảng fact (29/11) — **đã viết SQL + test, `--sample 24` đạt; chưa nạp vào `gold`; chưa tái hiện lỗi trong Power BI**

**Bài toán**: ba lần import fact vào Power BI lỗi mà không rõ vì sao. Power BI Desktop đọc PostgreSQL bằng Npgsql 4.0.17, và đổi kiểu `numeric` của PostgreSQL thành `System.Decimal` của .NET. `System.Decimal` là số nguyên 96 bit (tối đa khoảng 7,9e28) chia cho 10 mũ scale. Cột `numeric(38,15)` luôn gửi kèm scale 15, nên giá trị từ khoảng 7,92e13 trở lên cần số nguyên lớn hơn 96 bit và Npgsql ném `OverflowException`. Phần này kiểm trên mã nguồn Npgsql v4.0.17 và issue #3627.

**Đo**: trong `gold.fact_trung_thau` (1.031.433 dòng) đúng 3 dòng `gia_tri_uoc_tinh` vượt ngưỡng (9,2e13; 1,47e14; 1,7e15), cả ba là dòng chưa định danh, không vào thống kê giá. Bốn cột numeric còn lại 0 dòng.

**Cách sửa**: view `v_fact_trung_thau_pbi` ép các cột số sang `double precision` (số thực 64 bit, ~15 chữ số có nghĩa) và Power BI nạp view. View phải nằm trong `gold_staging` và được tạo lại mỗi lượt, vì `gold` bị thay bằng đổi tên schema và view gắn với bảng theo OID, không theo tên.

**Ví dụ đời thường (tự tạo)**: một máy tính bỏ túi chỉ hiện được 12 chữ số; số lớn kèm 15 chữ số lẻ thì tràn màn hình dù số nghe không quá lớn. Đổi sang ghi dạng khoa học (double) thì hiện được, đổi lại bỏ bớt chữ số lẻ cuối.

**Hạn chế**: lỗi suy ra từ mã nguồn và số liệu, chưa tái hiện; double làm tròn ở chữ số thứ 15–17 (đo trên `gold`: 2 đến 266 dòng mỗi cột đổi giá trị); DAX trong `docs/powerbi_guide.md` chưa chạy.

**Câu hỏi giảng viên có thể hỏi**: vì sao không xóa 3 dòng? (mất dữ liệu; dòng thuộc nhóm chưa định danh nhưng vẫn là bản ghi thật); vì sao không dùng `numeric(20,4)`? (cắt phần lẻ, đổi giá trị 291 dòng `gia_don_vi_goc`).

### 5.21 Loại hàng v6: danh sách nhiều chất theo cấu trúc, "Cal" CamelCase, chặn danh từ đầu theo họ (29/11) — **đã viết, 19 test, `--sample 24` đạt; mẫu v6 chưa chấm; chưa duyệt, chưa nạp Gold đầy đủ**

**Bài toán**: mẫu v5 (30 cặp, nhãn AI) còn 5 ca sai: hai chất hiệu chuẩn nhiều chất mà từ điển không nhận hết chất (Iron, Cholinesterase, P.Amy), một chất hiệu chuẩn tên "TruCal" bị coi là thuốc thử, một ống nghiệm đựng mẫu bị coi là thuốc thử ALT vì tên có "máy Alt", một bơm tiêm lấy khí máu bị gộp với bơm tiêm thường.

**Cách làm (mỗi cơ chế một dòng config + một công tắc để đo riêng)**: (1) tên hiệu chuẩn/kiểm chuẩn có danh sách (sau dấu ":" hoặc sau từ vai trò, cách nhau bằng , ; / và) từ 2 chất KHÁC NHAU thì là đa thông số, kể cả chất chưa có trong từ điển; mục như "mức 1", "huyết thanh", "hộp" không phải chất; hai tên cùng một chất (CRP và CRP-hs) tính một. (2) "Cal" viết hoa chữ đầu và dính CamelCase thì tách ra để khớp từ vai trò "cal" (không dùng quy tắc "chứa cal" vì sẽ bắt nhầm calcium, medical, decal). (3) họ như SH không có danh sách danh từ đầu cho phép, nên có thêm danh sách danh từ đầu bị CHẶN theo họ ("ống"). (4) loại trừ "khí máu" khỏi bơm tiêm. (5) bỏ khai báo trực tiếp "catheter" của KIM-LUON.

**Ví dụ đời thường (tự tạo)**: người thủ kho xếp hàng theo tên thuốc nhưng gặp cái ống nghiệm có dán nhãn "Glucose" cũng bỏ vào kệ thuốc thử; cách sửa là dán thêm biển "không nhận ống" ở kệ đó, chứ không bắt thủ kho học thêm từng tên.

**Kết quả đo**: độ phủ 17,41% → 18,07%; 5/5 ca sai của mẫu v5 hết sai, 25/25 ca đúng giữ đúng; thử bỏ mọi token Hoa chữ đầu để loại "Alt" làm mất 1.244 sản phẩm nên bỏ cách đó.

**Hạn chế**: danh sách theo cấu trúc còn gán oan khoảng 5–10% trong các ca tôi xem (nhãn AI, chưa duyệt), và hai tên một chất ("HCG, beta-HCG") bị đếm hai; tên viết hoa toàn bộ (AUTOCAL) không tách; **mã v6 nằm trong thư mục làm việc nên lịch Chủ nhật sẽ nạp nó nếu không chặn** (`REPORT_v6.md` mục 5).

**Câu hỏi giảng viên có thể hỏi**: vì sao không dùng quy tắc "chứa cal"? (đo 91 token chứa cal: calcium 330 sản phẩm, medical, decal...); vì sao danh sách theo cấu trúc không chỉ dựa vào từ điển chất? (từ điển luôn thiếu chất, hàng mới xuất hiện mỗi tuần).

**Ghi chú 29/11 (task code freeze)**: task đóng phạm vi chỉ sửa tài liệu, không có kiến thức kỹ thuật mới nên không thêm mục 5.22; điều cần nhớ khi bảo vệ là danh sách hạn chế đã biết ở `data_rules.md` và việc chọn "không thêm tính năng" để chốt một mốc số liệu duy nhất (13/12).

### 5.22 Loại hàng v7: lệch giá thì không cùng loại, tên hứa gì luật đòi nấy, cụm dài hơn thắng (06/12) — **đã viết, 448 test, `--sample 24` 34/34; số đo trên toàn Silver 06/12 bằng DuckDB; chưa nạp Gold đầy đủ; hai mẫu chờ chấm**

**Bài toán và vai trò**: Power BI (01/12) cho thấy "Đè lưỡi gỗ" lẫn đè lưỡi inox và B. Braun (8,68 triệu đ): luật chỉ đòi "đè lưỡi" nên trung vị chung (280 đ) vẫn đẹp nhưng biểu đồ theo hãng bị méo. Không vá riêng đè lưỡi mà sửa hai kiểu lỗi chung: (1) loại hàng gộp hai thứ khác giá; (2) tên loại hàng hứa một thuộc tính mà luật không đòi. Thêm hai lỗi nhỏ của mẫu v6 (Glycated Albumin bị gán Albumin; "trong máu, nước tiểu" bị gán `.NIEU`).

**Đầu vào → đầu ra**: Silver run `20261206_022532_261903` (1.037.255 dòng) + `config/loai_hang_*.csv` → loại hàng từng sản phẩm; `build_products` của `gold_load.py` gọi luật lệch giá sau khi gán theo tên; báo cáo `reports/loai_hang_v1/REPORT_v7.md`.

**Hàm chính**: `loai_hang_gia.find_mismatches` / `detect` (luật 1; hàm thuần + truy vấn DuckDB), `gold_load.drop_price_mismatches`, `gold_load.PRICE_OUTLIER_RATIO` (một hằng số cho cờ giá và luật lệch giá); `loai_hang_hua.check_config` (luật 2, dùng trong test); `Axis.match` (khớp cụm dài nhất), `Hay`/`acc:` trong `loai_hang.py` (khớp chữ có dấu).

**Cách làm**: (1) Với sản phẩm ≥ 3 dòng sạch, so trung vị giá của sản phẩm với trung vị của cặp (loại hàng, đơn vị gốc); lệch ≥ 10 lần hoặc ≤ 0,1 lần (đúng ngưỡng cờ `price_outlier`) thì không gán loại hàng; trung vị cặp tính một lượt trước khi loại, nếu không thì loại xong tính lại sẽ kéo thêm sản phẩm khác ra. (2) Tách tên loại hàng thành từ, bỏ từ đã được luật đòi (từ bắt buộc, mẫu giá trị trục, danh từ đầu) và từ chung (sinh theo tần suất: từ có ở ≥ 5 họ); từ còn lại là lời hứa mà luật không giữ, test fail. Sửa bằng đổi tên hoặc thêm điều kiện, chọn theo chênh giá có/không có từ ≥ 3 lần. (3) Hai giá trị cùng khớp mà cụm này nằm trọn trong cụm kia thì chọn cụm dài. (4) `acc:máu` khớp đúng chữ có dấu vì sau khi bỏ dấu máu, mẫu, màu giống hệt nhau.

**Ví dụ đời thường (tự tạo)**: một kệ ghi "Đè lưỡi gỗ" nhưng ai cầm cái đè lưỡi gì cũng bỏ vào; trên kệ có vài cái giá hàng triệu đồng trong khi cả kệ giá vài trăm đồng, nên người thủ kho kiểm giá và nhấc những cái giá quá khác ra. Cách kiểm thứ hai: đọc tấm biển trên kệ, mọi chữ trên biển phải có trong tiêu chuẩn nhận hàng; biển ghi "gỗ" thì tiêu chuẩn phải đòi "gỗ".

**Ví dụ số thật (đã chạy)**: v6 17,9777% → v7 17,8489% độ phủ (−0,1288 điểm); luật 1 loại 161 sản phẩm ở 41 loại hàng (không riêng đè lưỡi); luật 2 làm 14 từ vi phạm của config v6 về 0 và phát hiện hai lỗi thật (ATCC không được đòi; "Ống nghiệm Citrate" không khớp vì mẫu chỉ có "citrat": 60 sản phẩm / 386 dòng nay được gán). Q5 đè lưỡi: 288 dòng / 21 sản phẩm / B. Braun 3 dòng → 280 / 17 / 0, trung vị vẫn 280 đ.

**Bài học**: (1) **biểu đồ theo hãng là phép kiểm chất lượng phân loại**: trung vị chung che lỗi khi số dòng sai ít (8 trên 284 dòng); lỗi chỉ lộ khi cắt theo hãng hoặc nhóm nước. (2) **Ràng buộc nên nằm trong test của config, không chỉ trong báo cáo kiểm**: bản kiểm v4 chỉ liệt kê và bỏ sót "gỗ"; test fail khi thêm loại hàng mới hứa quá luật thì lỗi không lặp lại. (3) Khi so hai cách tính (trung vị theo dòng hay theo sản phẩm) mà không có nhãn đúng/sai để phân xử, chọn theo nguyên tắc (khớp với con số hiển thị) và ghi rõ rằng số đo không phân xử được.

**Hạn chế**: luật lệch giá có thể loại oan sản phẩm đắt thật vì đóng gói lớn (mẫu 20 sản phẩm chờ chấm); engine chỉ xét tên nên "Que đè lưỡi" (model ghi gỗ) mất loại hàng; từ chung ngưỡng 5 họ là quy ước và bỏ qua `inox`, `nhựa`; `acc:` không nhận tên viết "mau" không dấu.

**Câu hỏi giảng viên có thể hỏi**: vì sao dùng đúng ngưỡng của cờ `price_outlier`? (cùng một kiểu vấn đề, một cách xử lý; ngưỡng riêng cần đo và duyệt); vì sao trung vị cặp tính một lượt? (loại rồi tính lại nhiều vòng sẽ làm loại hàng co dần, kết quả phụ thuộc thứ tự); vì sao không dùng "mau" không dấu cho máu? (đo 7/9 tên có nước tiểu bị gán sai: "đo màu", "MAU = micro albumin urine").

### 5.23 Tên hiển thị v2: làm sạch tên hãng, model, tên sản phẩm bằng luật chung (07/12) — **đã viết, 498 test, `--sample 24` 42/42; số đo trên toàn Silver 06/12 bằng DuckDB; chưa nạp Gold đầy đủ; hai mẫu chờ chấm**

**Bài toán và vai trò**: Power BI hiện nguyên văn tên hãng kiểu "- Hãng sản xuất: Wipro G…", ô "1. A 2. B" như một hãng, model nhiều dòng, tên quá dài. Đây chỉ là lỗi hiển thị (giá tính theo mã sản phẩm), nhưng người dùng nhìn thấy và ô nhiều hãng tạo một "hãng" không có thật trong biểu đồ giá theo hãng.

**Đầu vào → đầu ra**: Silver run `20261206_022532_261903` (cách ghi gốc của hãng, model, tên) + `config/display_labels.csv`, `config/display_rules.csv` → ở Gold: `dim_hang.ten_hien_thi`, `la_nhieu_hang`, `hang_tim_kiem`; `dim_san_pham.ten_hien_thi`, `model_hien_thi`, `model_tim_kiem`, `ten_tim_kiem_gold`.

**Hàm chính**: `display_clean.manufacturer_table` / `parse_manufacturer` (hãng), `model_fields` (model), `product_display_names_v2` (tên), `error_kinds` (một hàm đo kiểu lỗi cho đo trước, đo sau và đối chiếu của `gold_load.py`), `search_text` (dạng tìm kiếm).

**Cách làm**: (1) Đo trước: đếm giá trị và dòng fact theo 6 kiểu lỗi, danh sách nhãn sinh theo tần suất cụm trước dấu ":" rồi duyệt. (2) Hãng: tách từng cách ghi gốc theo nhãn; lấy nhãn hãng sản xuất, chỉ khi không có mới lấy chủ sở hữu, bỏ nước và số giấy phép; rồi chọn đại diện đúng cách của luật cũ. (3) Model: bỏ nhãn; nhiều mã thì mã đầu + "(+n mã)" bằng đúng hàm đếm của cờ. (4) Tên: luật cũ + bỏ nhãn đầu tên + NFC + cắt ranh giới từ. (5) Mỗi trường có cột tìm kiếm chứa tên hiển thị, tên cũ, các cách ghi gốc và bản bỏ dấu. (6) Tên dùng để phân loại loại hàng giữ riêng, đúng đầu ra luật cũ.

**Ví dụ đời thường (tự tạo)**: bảng tên ở cửa kho ghi "Hãng sản xuất: Siemens - Nước sản xuất: Đức"; ta ghi lên bảng "Siemens" cho dễ nhìn, nhưng vẫn giữ nguyên tờ giấy gốc trong tủ và ghi cả hai cách viết vào sổ tìm, để ai tìm "siemens" hay "Hãng sản xuất" đều ra.

**Ví dụ số thật (đã chạy)**: hãng có ≥ 1 kiểu lỗi 3.771 → 955; model 67.717 → 57.119; tên 8.058 → 551; đổi tên không thuộc kiểu lỗi nào tối đa 0,47% (ngưỡng dừng 5%). Ô tìm "roche": ô Hãng tìm được 3.475 sản phẩm bằng cột cũ, 3.469 nếu chỉ đổi sang tên hiển thị mới, 3.736 bằng cột tìm kiếm mới.

**Bài học**: (1) **Đo trước khi tin mô tả của task**: task nói tên hãng lấy từ mã đã cắt; code cũ đã lấy từ biến thể gốc và chỉ 42 hãng còn tên cụt; lỗi lớn của hãng nằm ở nhãn và độ dài. (2) **Luật làm sạch cũng cần chạy đo trước/sau trên cả tập**: hai bản luật đầu của chính task này mắc ba lỗi (cắt tên hãng ở " - ", bỏ "+" cuối mã model, bỏ dấu inch) mà test ví dụ nhỏ không thấy, bước "đổi mà không thuộc kiểu lỗi nào" bắt được. (3) **Mỗi trường giữ ba dạng**: chỉ đổi sang tên hãng làm sạch thì ô tìm "roche" hụt 6 sản phẩm; cột tìm kiếm chứa biến thể gốc loại bỏ nguy cơ này. (4) **Đừng dùng chuỗi đã cắt để phân loại**: tên hiển thị cắt 100 ký tự làm 53 sản phẩm đổi loại hàng; tách tên phân loại khỏi tên hiển thị. (5) Chuẩn Unicode: 4.196 tên dạng tổ hợp (NFD) giống hệt về mắt nhưng khác chuỗi tìm kiếm; chuẩn NFC phải làm sau khi chọn đại diện để không đổi cách chọn.

**Sửa sau chấm 07/12**: chủ dự án chấm 120 mẫu (59 + 51 đúng/9 sai), 4 lỗi sửa bằng luật chung (tên nước, ngoặc hở, nhãn từng mục, ký tự thừa; số ở `docs/data_rules.md`); bài học: sửa một luật làm sạch phải đo lại "đổi nhưng không thuộc lỗi nào" (lần đầu bỏ đuôi tên nước làm đổi 403 hãng) và so khớp từ chung có dấu. Luật lệch giá (5.22) từ nay bỏ qua đơn vị bao bì: 161 → 123 sản phẩm bị loại.

**Hạn chế**: cắt 100 ký tự làm 707 tên mất token cuối; hàm đếm mã của cờ `model_nhieu_ma` tách cả dấu phẩy trong ngoặc; quy tắc viết hoa của task cho kết quả kém trên tiếng Việt nên không áp; nhãn lạ ngoài config còn lại như tên thật; 42 hãng còn tên cụt; chưa chuyển Power BI sang cột mới.

**Câu hỏi giảng viên có thể hỏi**: vì sao không lấy tên hãng làm sạch để phân loại? (tên cắt đổi loại hàng của 53 sản phẩm); vì sao giữ cách chọn đại diện của luật cũ? (bản gộp theo chữ thường đổi tên của hàng trăm hãng vốn ổn, không phải lỗi thuộc kiểu nào); "Nhiều hãng" xác định thế nào? (≥ 50% số dòng của key là danh sách đánh số hoặc có cờ; 4 key dưới ngưỡng không bị đánh dấu vì chúng là hãng thật có lẫn vài dòng nhiều hãng).

### 5.24 Chuẩn hóa NFC cho cột hiển thị và cột tìm kiếm (08/12) — **đã viết, 524 test, `--sample 24` đạt; Gold đã nạp ở lượt 13/12**

**Bài toán và vai trò**: một chữ có dấu có hai cách mã hóa Unicode (NFC: một ký tự dựng sẵn; NFD: chữ cái + dấu rời). Hai chuỗi trông giống nhau nhưng không bằng nhau, nên ô tìm Power BI bỏ sót. Gold 06/12 có 4.196 tên sản phẩm (11.410 dòng fact), 79 tên hãng, 19 đơn vị chưa NFC.

**Đầu vào → đầu ra**: giá trị hiển thị và tìm kiếm sinh từ `display_clean` → ép NFC ở bước cuối trong `gold_load.normalize_display_columns` (danh sách `NFC_COLUMNS`) → cột Gold. Cột gốc (`ten_thiet_bi`, `model_goc`, `ten_hang`) giữ nguyên để truy về nguồn.

**Hàm chính và quyết định**: `to_nfc`; `fold_plain` bỏ cả dấu rời thừa (hàm `fold` cũ làm 6 giá trị cột tìm không còn NFC). So chuỗi dùng NFC và `str.lower()` của Python (không dùng `lower()` ASCII). Thêm 2 điều kiện đối chiếu (DuckDB `unicodedata` và PostgreSQL `IS NFC NORMALIZED`). Cột tìm có ngưỡng 1.200 ký tự (`toi_da_ky_tu_tim_kiem`); biến thể gốc dài hơn thì cắt ở ranh giới từ, còn dưới 20 ký tự thì bỏ (chủ dự án chốt 08/12).

**Ví dụ số thật (đã chạy)**: toàn Silver còn 0 giá trị chưa NFC ở mọi cột Gold; 180 phép đo (60 truy vấn × 3 ô tìm) có 0 phép ra ít hơn, 96 phép ra nhiều hơn. Model: 694 sản phẩm có biến thể vượt ngưỡng (599 cắt, 95 bỏ). `reports/nfc_0812/`.

**Hạn chế**: phần bị cắt không tìm được qua ô tìm (`docs/data_rules.md` 5g (i)); bản bỏ dấu cộng ngoài ngưỡng nên cột có thể dài tới khoảng 2.400 ký tự; ô Tên của Power BI thừa 1 kết quả ở truy vấn `roc` (ghi ở `reports/powerbi_check/o_tim_hut.csv`).

**Câu hỏi giảng viên có thể hỏi**: vì sao hai chuỗi giống nhau lại không khớp? (NFC khác NFD); vì sao không ép NFC cả cột gốc? (mất dấu vết nguồn; 1.066 `ten_thiet_bi` NFD vẫn giữ); vì sao không nâng ngưỡng 1.200? (cột tìm phình, đã có cách cắt giữ phần đầu nên 0 phép đo hụt).

### 5.25 Tên Nhóm 1–9 theo Phụ lục 01 (12/12) — **đã viết, 533 test, `--sample 24` 55 điều kiện; Gold đã nạp ở lượt 13/12**

**Bài toán và vai trò**: `dim_nhom_hang.nhom_cap_2` của 9 nhóm Phụ lục 01 chỉ là mã N01–N09, báo cáo và Power BI hiện mã trần.

**Đầu vào → đầu ra**: `config/nhom_phu_luc_ten.csv` (tên chính thức đối chiếu từng chữ với PDF 14/VBHN-BYT bằng `reports/nhom_phu_luc/doi_chieu_pdf.py`, 9/9 khớp) → `gold_load.build_group_dimension` → `nhom_cap_2` = `Nhóm n: <tên>` (cắt 60 ký tự ở ranh giới từ, `gioi_han_nhom` trong `config/display_rules.csv`) và cột mới `ten_nhom_day_du` giữ tên đủ.

**Quyết định**: khóa nhóm (`group_key`) và gán nhóm từng dòng giữ theo cặp gốc của Silver, chỉ đổi tên hiển thị, nên nối dòng fact không đổi (kiểm bằng điều kiện đối chiếu số dòng mỗi nhóm khớp Silver). Giới hạn 60 là giá trị do trợ lý chọn, chỉnh bằng config.

**Ví dụ số thật (đã chạy)**: ba nhóm bị cắt (N03, N04, N09); khuyến nghị chủ dự án xem N03 và N09. Hạn chế: `reports/tong_quan/kiem_doc_lap.py` bản 28/11 vẫn so nhãn N03/N09 nên báo lệch (đã có bản `kiem_doc_lap_1312.py`).

**Câu hỏi giảng viên có thể hỏi**: vì sao không đổi cả khóa nhóm? (đổi khóa là đổi nối dòng fact, rủi ro không cần thiết); làm sao biết tên đúng? (đối chiếu từng chữ với PDF, dừng nếu lệch); vì sao tên bị cắt? (cột hiển thị chật; tên đủ ở `ten_nhom_day_du`).

### 5.26 Đánh giá ngoài mẫu, ablation và backtest (19/12) — **đã chạy trên toàn bộ dữ liệu đóng băng; nhãn chấm độc lập chưa có**

**Bài toán và vai trò**: giảng viên hỏi (1) bộ 20 mặt hàng kiểm thử có bị dùng để chỉnh luật không, (2) từng thành phần đóng góp gì, (3) khoảng P25–P75 có dự báo được giá sau đó không. Kết quả: `reports/danh_gia_1912/REPORT.md`.

**Luồng**: bộ đề 50 dòng (`vidu.xlsx`, trong mẫu; `50Bo_moi.xlsx`, ngoài mẫu) → loại hàng gán tự động bằng `src/loai_hang.py` → thống kê cách A (từ khóa) và cách B (hệ thống) → ablation (tắt từng thành phần bằng SQL/DuckDB, không sửa pipeline) → backtest 7 mốc T (tính lại cờ giá và P25–P75 chỉ từ dòng đăng trước T).

**Quyết định chính**: (a) `vidu.xlsx` là nguồn viết luật (`nguon=vidu`), nên chỉ báo là "trong mẫu", bộ ngoài mẫu mới đo khả năng tổng quát hóa; (b) cờ giá Tầng 3 tính lại theo T bằng đúng công thức SQL, kiểm bằng cách tái hiện 100% cờ Gold khi dùng mọi dòng; (c) không sửa luật theo bộ mới.

**Hạn chế**: luật lệch giá v7 không tính lại theo T; độ phủ ngoài mẫu thấp (22% tầng loại hàng) vì thiếu luật loại hàng chứ không vì thiếu dữ liệu giá.

**Ví dụ số thật (đã chạy)**: độ phủ 1a trong mẫu 90% / ngoài mẫu 22%; backtest 46,2% giá tương lai trong P25–P75 (kỳ vọng ≈ 50%).

**Ba câu tự kiểm tra**: vì sao kết quả trên `vidu.xlsx` không chứng minh hệ thống tổng quát hóa? Vì sao phải tính lại cờ giá theo T thay vì dùng cờ của Gold? Khi nào "46% trong khoảng P25–P75" là đủ tốt hay chưa đủ?

## Trạng thái xác minh của tài liệu này

- Cập nhật 31/10: mục 0, 2.1, 2.2, 2.3 chỉnh theo đợt áp quy tắc (số liệu run `20261031_112520_812384`, bảng số tổng hợp ở `docs/report_facts.md`). Cập nhật 26/10: mục 0, 1, 2.3, 3, 4 được chỉnh theo hiện trạng; số liệu định danh từ run `20261026_001547_109203`; quy tắc định danh viện dẫn `docs/data_rules.md`.
- Mục 1: mọi khẳng định kỹ thuật đọc trực tiếp từ `src/equipments_crawl.py`, `src/contracts_crawl.py`, `src/investors_crawl.py`, `config/payload_template.json`, checkpoint, log 18/10; số liệu 183 file kiểm tra bằng `find` 23/10; số liệu donGia: đo lại 26/10 bằng `reports/bronze_price_fields/` (khớp số chủ dự án 23/10); quan sát `nhanHieu`/`cauHinh`/mảng là **quan sát từ mẫu**.
- Mục 2.1/2.2: số liệu từ log Silver 18/10 22:11 (units không đổi ở run 26/10; origins cập nhật trong `docs/data_rules.md`); hành vi từ code + test; divergence đã đối chiếu 20/10 (`reports/origin_divergence/`).
- Mục 2.3: số liệu từ đo v1.5 (`reports/identity_profile/summary.json`) và run 26/10 (`reports/silver_identity_integration/reconcile.json`); hành vi từ `tests/test_identity_rules.py` và `tests/test_silver_identity.py`; toàn suite 82 test OK (26/10).
- Cập nhật 12/11 (mục 0, 2.3 số identified, 3): đối chiếu với `src/gold_load.py`, `sql/gold/01_schema.sql`, `config/reference/tinh_cu_moi.csv`, `reports/gold_load/`, `reports/gold_prep/summary.json`, `reports/key_fragmentation/`, `docs/gold_design.md`, `docs/gold_setup.md`, `docs/progress.md`. Đã chạy lại trong lượt này (chỉ đọc): toàn suite test (179 OK) và đếm số dòng chiều/mã tỉnh trên Silver đủ bằng `select_silver_files`, `make_silver_view`, `build_lookups` của `gold_load.py` (không ghi PostgreSQL). **Không** chạy lại: các lượt `--sample`, `measure_bridges.py`, `analyze.py` (số lấy từ file kết quả đã có). Phần "crawl tạm dừng vì trang nguồn yêu cầu đăng nhập" là lời chủ dự án, chưa kiểm.
- Mục 3 (cập nhật 15/11): đã nạp đầy đủ, xem 5.7; phần số dòng chiều ở mục 3 là số cũ từ Silver 12/11. Trước đó: đã viết code và chạy mẫu; ví dụ "đã chạy mẫu" đều ghi rõ nguồn là file `reconcile_*_sample.json`; ví dụ đời thường là minh họa, không phải dữ liệu.
- Mục 4: từ báo cáo 20/10 (`reports/contracts_progress/`).
- Mục 5.6 (15/11): số đo từ `reports/gold_key_uniqueness/` (chẩn đoán trên Silver run `20261115_175506_981847`; kiểm tra sau sửa trên run `20261115_184419_043679`); `gold_load.py --sample 24` mẫu mới 18/18; Gold đầy đủ trên Windows chưa chạy lại.
- Mục 5.9 (15/11): số từ `reports/gold_load/reconcile_20261115_221959.json` (lượt nạp đầy đủ), `reports/tang3/demo_tra_gia.md`, `reports/tang3/gold_sample24_output.txt`, `check_readonly_output.txt`; sandbox đọc lại `gold` chỉ đọc.
- Mục 5.8 (15/11): số quần thể và md5 từ `reports/accuracy_sample_identity_v2/draw_summary.json`, kết quả soát từ `sample_reviewed.csv`; ví dụ trong tóm tắt từ truy vấn chỉ đọc (`reports/key_fragmentation/for_supervisor_numbers_output.txt` và `for_supervisor_examples_1.py`, `for_supervisor_examples_2.py` và đầu ra `_output.txt` cạnh chúng); `dim_tinh` từ `reports/gold_key_uniqueness/dim_tinh_37_rows.csv`; chưa có kết quả soát.
- Mục 5.7 (15/11): số từ `reports/gold_load/reconcile_20261115_191641.json` (chủ dự án chạy trên Windows) và `reports/gold_key_uniqueness/verify_gold_readonly_output.txt` (sandbox, chỉ đọc); thời gian và RAM lấy từ file, không đo lại.
- Mục 5.4, 5.5 (15/11): số đo từ `reports/identity_fix_sim/v4b/APPLY_RESULT.md` và `reports/identity_fix_sim/v5_rep/` (`metrics_*.json`, `verify_label_only.txt`, `REPORT.md`), chạy thật trên Silver run `20261115_145502_505214`; test 225 OK; `gold_load.py --sample 24` 18/18. Ví dụ đời thường trong tự kiểm tra là minh họa. Chưa kiểm: nạp Gold đầy đủ, Windows, độ chính xác gộp hãng.
- Các ví dụ "tự tạo" được ghi rõ trong từng mục; ví dụ kẹp rốn KR/TNT là dữ liệu thật từ `sample_kr_tnt_66300.csv` (lần đo 23/10).
- Mục 5.15 (23/11): số từ `reports/rules_audit_v1/` (script trong `scripts/`, Silver run `20261123_125221_299319`, chỉ đọc); phân loại 4 loại là nhận định của trợ lý AI chưa được chủ dự án duyệt; không sửa code nên test vẫn 317 OK.
- Mục 5.16 (23/11): số từ `reports/loai_hang_v1/v3_metrics.json` (`evaluate_v3.py`), 339 test OK, `--sample 24` 42/42; chưa chạy Gold đầy đủ; nhãn AI chưa duyệt.
- Mục 5.17 (24/11): số từ `reports/rules_phase2/` (`compare_runs.json`, `attribution_predicted.json`, `recreate_check.json`), Silver run `20261123_231420_184449`, 356 test OK, `--sample 24` 42/42; nhãn M4/M5 là của AI, chủ dự án đã chốt dùng; chưa chạy Gold đầy đủ.
- Mục 5.22 (06/12): số từ `reports/loai_hang_v1/v7_metrics.json` (DuckDB trên toàn Silver run `20261206_022532_261903`, không phải Gold đầy đủ), `v7_q5_truoc_gold_0612.txt` (PostgreSQL chỉ đọc) và `reports/gold_load/reconcile_20261206_230430_sample.json`; nhãn đúng/sai là nhãn AI hoặc chưa có; 448 test OK.
- Mục 5.23 (07/12): số từ `reports/display_names_v2/` (`do_truoc.md`, `do_sau.md`, `tim_kiem.csv`, `token_mat.csv`, DuckDB trên toàn Silver run `20261206_022532_261903`, không phải Gold đầy đủ) và `reports/gold_load/reconcile_20261207_165233_sample.json`; nhãn kiểu lỗi và mẫu chấm là của AI hoặc chưa có; 498 test OK.
- Mục 5.24 (08/12): số từ `reports/nfc_0812/` (`do_nfc.py`, `do_nfc_silver.py`, `kiem_o_tim.md`), Gold 06/12 trước khi sửa, DuckDB trên toàn Silver; 524 test OK, `--sample 24` đạt.
- Mục 5.25 (12/12): số từ `config/nhom_phu_luc_ten.csv`, `reports/nhom_phu_luc/doi_chieu_pdf.py` (pypdf, 9/9 khớp) và `reports/gold_load/reconcile_20261213_023011.json`; 533 test OK, `--sample 24` 55 điều kiện.
