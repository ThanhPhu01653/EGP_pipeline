# Progress

Chỉ giữ các mục từ 23/10/2026. Các mục trước đó: [`docs/archive/progress_2026-10-19_to_22.md`](archive/progress_2026-10-19_to_22.md); sớm hơn: `docs/archive/2026-10-19_session_log.md`. Múi giờ: container UTC, log/code +07.

## Trạng thái hiện tại (cập nhật 2026-10-31)

- **Bronze**: thiết bị 183 file / 1.001.706 dòng (2023-01 → published_date lớn nhất 2026-10-17); hợp đồng, nhà đầu tư: xem các mục trước.
- **Silver thiết bị: ĐÃ ĐÓNG** — run `20261031_222552_210629` (1.001.706 dòng; bản sao lần chạy trước: `data/silver/equipments_backup_20261031_pre_final/`). Không tinh chỉnh quy tắc Silver nữa.
- **Test**: 148 test OK. **Script**: không ghi cứng `/project`, dùng `project_root()` (chưa kiểm trên Windows).
- **Số liệu báo cáo**: `docs/report_facts.md` tự sinh (`reports/silver_final/build_report_facts.py`), gồm mục "Độ chính xác (soát tay)" với khoảng tin cậy Wilson 95%.
- **Độ chính xác đã đo** (mẫu rút từ run 20261031_112520_812384, AI điền trước, chủ dự án soát lại toàn bộ 210 dòng ngày 31/10 — cột `nguon_danh_gia` = `claude+user`; dòng `?` loại khỏi mẫu số): tầng A (60 identified): hãng 95,0%, đơn vị 100%, xuất xứ 100%, nhóm đồng nhất 94,9%. Nhóm hàng (mẫu 60 dòng trên run mới, theo nguồn gán): hs 100% (19/19), keyword 92,0% (23/25), key_majority 92,9% (13/14); cả mẫu 94,8% (55/58) chỉ mô tả mẫu, không suy rộng (chưa gia quyền theo nguồn). 3 trong 4 lỗi có hệ thống đã sửa ở run mới; lỗi "model là dòng sản phẩm" kiểm ở Gold. Chưa đo lại độ chính xác trên Silver mới.
- **Alias hãng**: chủ dự án đã soát cả 115 cụm, kể cả 45 cụm gắn cờ, đều đúng (25/10).
- **Hạn chế đã ghi**: `docs/data_rules.md` ("Hạn chế còn lại của Silver"); nhóm hàng chưa phân loại 19,21%.
- **Bước tiếp theo**: chốt thiết kế Gold (PostgreSQL). Bản nháp thiết kế Gold (D1–D6 chờ duyệt) đang ở Claude Doc: https://claude.ai/artifact/FjzUG7aw3VNcyKKvERZffR — sẽ xuất vào docs/gold_design.md khi chốt. Gold gồm cờ model quá chung theo `model_loose`, cờ giá `price_outlier`/`suspected_total`, so sánh giá theo `price_per_base_unit`. Chưa bắt đầu: Gold, Contracts Silver, OLAP, dashboard.

## Mức thanh toán BHYT, hạ tầng Gold, độ phủ giá 12 tháng — 2026-11-08 **[chỉ đọc Silver run 20261031_222552_210629; không sửa config/src/dữ liệu; không chạy Silver]**

- `reports/gold_prep/`: `BHYT_PAYMENT.md` (+`bhyt_payment.py`, csv), `GOLD_INFRA.md`, `REFERENCE_PRICE_COVERAGE.md` (+`reference_price_coverage.py`, json); tóm tắt ở cuối `REPORT.md`.
- BHYT: 20 mục có mức thanh toán, 12.277 dòng gán / 14.544 dòng khớp chồng; mẫu cho thấy khớp lẫn ở khớp vai/gối, stent thường, máy tạo nhịp (xem file). Khớp cấp mục là bước thêm của khảo sát, chưa có trong pipeline; độ chính xác chưa đo.
- Hạ tầng: repo không có Dockerfile/compose; container hiện tại là sandbox Hermes. `INSTALL postgres; LOAD postgres;` trong DuckDB 2.0.0 thành công (extension ghi vào `/root/.duckdb`, ngoài dự án). Chưa kiểm ghi thật vào PostgreSQL.
- Độ phủ 12 tháng (mốc 2026-10-17): 260.610 dòng; (a) `comparison_key` ≥3 kết quả = 58,28% dòng, ≥5 = 45,23%.
- Đề xuất, chờ chủ dự án duyệt: các mục trong từng file; chưa làm.

## Đo bảng cầu nối Gold (nhà thầu, địa điểm) và đọc crawler thiết bị — 2026-11-08 **[chỉ đọc Silver run 20261031_222552_210629; không sửa config/src/dữ liệu; chưa chạy crawler]**

- `reports/gold_prep/` (`measure_bridges.py`, `REPORT.md`, `summary.json`; chạy bằng DuckDB, exit 0). Nhà thầu: 1.001.705/1.001.706 dòng có đúng 1 mã (1 dòng NULL); 0 dòng ≥ 2 mã, 0 dòng mã≠tên, 0 dòng mã lặp; 2.711 mã phân biệt; 61.058 dòng liên danh chỉ có 1 mã. Địa điểm: 1 tỉnh 99,87%, ≥ 2 tỉnh 844 dòng (0,08%; 0,02% giá trị ước tính), 0 tỉnh 417 dòng; 99 provCode nhưng 2 hệ mã (3 chữ số 65 mã / 2 chữ số 34 mã, không dòng nào trộn) → 67 tên chuẩn hóa.
- Đề xuất (chưa duyệt): bỏ bridge_supplier và bridge_location cấp tỉnh; xem REPORT.md mục 4. Chủ dự án quyết.
- Đọc `src/equipments_crawl.py`: checkpoint lưu đường dẫn Windows `D:\...` nên crawler chạy trong Docker sẽ báo `ValueError` ở chunk đầu đã đóng; chi tiết trong phản hồi phiên, chưa sửa code.

## Bỏ đường dẫn cứng `/project` trong script — 2026-10-31 **[không đổi logic, không chạy Silver]**

- Thêm `src/project_paths.py` (`project_root()` từ vị trí file); 34 script trong `reports/` dùng hàm này (đầu file thêm 4 dòng đặt `src` vào `sys.path`). Đường dẫn truyền DuckDB dùng `.as_posix()`; thư mục tạm dùng `tempfile.gettempdir()`; `build_report_facts.py` chạy script con bằng `sys.executable` thay vì `.venv-docker/bin/python`.
- Không đụng checkpoint và `resolve_checkpoint_path()`; `tests/test_checkpoint_path.py` còn chuỗi `/project/...` và `D:\...` là dữ liệu test của hàm đó, giữ nguyên.
- Đã chạy trong Docker: 148 test OK; `build_report_facts.py` chạy từ cwd `/` không cần PYTHONPATH. **Chưa kiểm trên Windows.**

## Kết quả soát mẫu độ chính xác và sửa dòng "Kiểm tra thủ công" — 2026-10-31 **[không sửa pipeline, không chạy Silver]**

- Chạy `evaluate_accuracy.py` trên `sample_to_review.csv` (150 dòng, run 20261031_112520_812384) và `product_group_sample.csv` (60 dòng, run mới): `accuracy_result.csv`, `accuracy_result_product_group.csv`.
- `build_report_facts.py` sửa ở nguồn: alias 115 cụm đã soát đủ (kể cả 45 gắn cờ); mục "Độ chính xác" có số, mã run mẫu, số dòng `?` loại khỏi mẫu số, Wilson 95%, chỉ tầng A (và từng nguồn gán của mẫu nhóm hàng) được suy rộng.
- Cập nhật sau khi chủ dự án soát lại toàn bộ 210 dòng (31/10): cột `nguon_danh_gia` của cả hai file = `claude+user`; kết luận tầng 4 (150 dòng) không đổi; nhóm hàng đổi: hs 18/18 → 19/19, key_majority 12/12 (100%) → 13/14 (92,9%), keyword 21/23 (91,3%) → 23/25 (92,0%), cả mẫu 51/53 (96,2%) → 55/58 (94,8%).

## Lần chạy Silver cuối — 2026-10-31 (run `20261031_222552_210629`)

- Smoke 1 chunk → sao lưu → chạy toàn bộ (183 file, 1.001.706 dòng); `reports/silver_final/` (reconcile.json, 1c_*.csv, key_count_attribution.json, script).
- Đối chiếu: 48 cột nguồn/làm sạch không đổi; origin_status đổi 170 dòng; manufacturer_key đổi 7.492 dòng; identified 643.152 → 642.858 (294 dòng model chỉ dấu câu); giá quy đổi 97,97% dòng; nhóm hàng: chưa phân loại 19,21%; mô phỏng và cột Silver trùng 100%.
- Lệch kỳ vọng: comparison_key giảm 16.096 (kỳ vọng ~14.853) do thêm các sửa lỗi mục 1 (xem key_count_attribution.json). Chữ İ: dòng IVF Prime không ra cùng key với bản viết tắt (đã báo).
- Mẫu nhóm hàng 60 dòng; `evaluate_accuracy.py` tính cả hai file.

## Đo độ "gắt" của comparison_key — 2026-10-31 **[chỉ đọc Silver run 20261031_112520_812384]**

- `reports/key_strictness/` (`key_strictness.py`, `REPORT.md`, CSV, `summary.json`). Key 1 dòng: 67,29% số key, 24,98% dòng; key 1–2 dòng: 35,2% dòng identified; key ≥10 dòng: 39,83% dòng.
- Model dạng danh sách/khoảng: 20,86% dòng identified, 42,67% trong số đó nằm ở key 1 dòng (phần còn lại 20,32%).
- Nới dấu câu (model_loose): gộp thêm 14.853 key, 16.974 dòng (2,64%) chuyển từ key 1–2 dòng sang ≥3 dòng; 20.270 cặp model khác nhau, trung vị tỷ lệ giá max/min 1,053 (62,4% cặp < 1,1). Mẫu 20 cặp chưa soát tay; có cặp đáng ngờ ở model quá chung.
- Cùng (hãng, model) nhiều unit_compare: 27.966 nhóm, 351.142 dòng (54,6% identified); top: hộp|ml, hộp|test, bộ|cái.
- Không sửa code/config; chưa có đề xuất được duyệt.

## Mô phỏng gán nhóm hàng 2 cấp và kiểm chứng quy đổi quy cách — 2026-10-31 **[chỉ đọc Silver run 20261031_112520_812384; không sửa config/src/dữ liệu]**

- **Phụ lục 01 BHYT**: trích 337 mục có STT (liên tục 1–337, đúng kỳ vọng) + 14 mục con không STT = 351 dòng `reports/product_group_sim/bhyt_phu_luc_01.csv`; 20 mục có mức thanh toán. File PDF thực tế tên khác đường dẫn trong yêu cầu (`docs/references/Văn bản hợp nhất 14_VBHN-BYT 2025 ….pdf`). Trích bằng PyMuPDF cài ở `~/pdfenv` trong container (ngoài dự án, không đụng .venv-docker).
- **Mô phỏng gán** (`reports/product_group_sim/`: `product_group_rules_draft.json`, `sim.py`, `report.py`, `REPORT.md`, `assignments.parquet`): hs 30,92%, từ khóa 32,23%, key_majority 8,89%, chưa phân loại 27,96% (280.100 dòng); Hóa chất 34,05%, Vật tư y tế 25,49% (N06 8,22%, N03 5,14%), Máy 2,96%. Trên dòng gán theo HS, từ khóa khớp 54,1% và trùng cấp 2 ở 87,41% (cấp 1 93,55%); cặp nhầm chính N06↔N07 (6.746), bông N02↔N01 (1.844). Phụ lục: 279/351 mục có dòng khớp; 19/20 mục có mức thanh toán khớp (14.544 dòng). Chưa kiểm chứng độ chính xác; khung nháp, chưa áp vào pipeline.
- **Quy đổi quy cách** (`reports/package_base_check/`): 893 nhóm (hãng, model) có cả dòng package_parsed và dòng đơn vị nội dung; trung vị tỷ lệ giá / amount = 1,00 (87,6% nhóm trong 0,7–1,43; 49/49 nhóm có ≥ 3 dòng mỗi phía) → donGia dòng quy cách là giá cả bao. ml~lít, g~kg dẫn lại từ `rules_tuning_v1/sim` (≈ 0,001).
- **Cần chủ dự án quyết**: xung đột khung (9021→N06 vs N07.06.040; 3808→Dung dịch rửa vs sát khuẩn tay N01; 3005→N02 vs Bông N01); nhóm ngoài khung có lượng lớn (gel siêu âm, cồn, nhiệt kế…); từ khóa chỉ phẫu thuật chưa phủ. Chưa ghi vào `project_context.md` (chưa có quyết định chốt).

## Bảng theo năm, mẫu kiểm tra tầng 4, khảo sát mã HS — 2026-10-31 **[chỉ đọc Silver run 20261031_112520_812384; không sửa config/src/dữ liệu]**

- **Theo năm**: `reports/yearly_coverage/` (`yearly_coverage.py`, `.csv`, `summary.json`); bảng đã thêm vào `docs/report_facts.md` (mục "Theo năm"). 1.890 đơn vị mua toàn kỳ; 2026 chỉ đến 2026-10-17. Phát hiện: cả năm 2023 có 0 dòng identified (hãng/model vắng ở nguồn đến hết 2023; 2024-01 ~1%, 2024-03 ~7,5%), identified 2024 52,19%, 2025 91,88%, 2026 92,76%.
- **Mẫu tầng 4**: `reports/accuracy_sample_v1/` — `sample_to_review.csv` (150 dòng: 60 identified, 30 alias hãng, 10 O1 + 10 O1b, 20 package_parsed, 20 extracted_single rule cũ; seed 20261031; chạy 2 lần cho cùng md5), `README.md` (cách rút, diễn giải), `draw_sample.py`, `evaluate_accuracy.py`. Script tính chính xác **chưa chạy trên dữ liệu soát thật** (chỉ chạy thử trên dữ liệu điền ngẫu nhiên ở /tmp để kiểm lỗi). 43/150 dòng không có comparison_key; 32 dòng nhóm chỉ có chính nó.
- **Khảo sát maHs**: `reports/hs_survey/` (`REPORT.md`, `hs_survey.py`, 30+ CSV). maHs hợp lệ 45,07%; 548 hs4, top 30 phủ 97,53%; chương 38/90/30 = 88,7%; 90,58% key (≥ 3 dòng có mã) cùng hs4; 54,93% dòng thiếu mã. Mục "Mã HS" thêm vào `report_facts.md`.
- **Chưa xác minh / lưu ý**: "hợp lệ" chỉ là cấu trúc, chưa đối chiếu biểu thuế; nguyên nhân key bất nhất hs4 (gộp sai sản phẩm hay nhà thầu khai không đồng nhất) cần soát tay mẫu `3c_top20_key_bat_nhat.csv`; `build_report_facts.py` sẽ ghi đè 2 mục mới trong report_facts.md nếu chạy lại. Bước tiếp theo [đề xuất]: chủ dự án soát 150 dòng rồi chạy `evaluate_accuracy.py`.

## Áp quy tắc đơn vị/xuất xứ/cụm tham chiếu và chạy lại toàn bộ Silver — 2026-10-31 **[đã chạy toàn bộ 183 chunk]**

- **File đổi**: `config/units_rules.json`, `src/equipment_normalization/units.py` (+`unit_compare`, `package_parsed`, `packaging_content_unit_map`); `config/origin_rules.json`, `src/equipment_normalization/origins.py` (+`_segment_spans`, `_review_term_hits`, `_labeled_origin`, `_territory_origin`); `config/identity_rules.json`, `src/equipment_normalization/identity.py` (+`reference_phrases`); `src/equipments_silver.py` (cột `unit_compare`, `IDENTITY_UNIT_STATUSES` thêm `package_parsed`, `comparison_key` dùng `unit_compare`, `silver_stage=..._v2`); tests: `tests/test_rules_tuning_v2.py` (mới, 27 test), `tests/test_origin_rules.py`, `tests/test_identity_rules.py`. Script/báo cáo: `reports/silver_rules_tuning_v2/` (`smoke_one_chunk.py`, `reconcile.py`, `build_report_facts.py`), `reports/identity_reference_phrases/`. Tài liệu: `docs/report_facts.md` (mới), `data_rules.md`, `project_context.md`, `learning.md`.
- **Khác mô phỏng**: (1) `review_units` trong config đã bị rỗng ở commit `974cdce` (31/10) nên mô phỏng ngày 30/10 (có 9 review_units) khác config lúc áp; đã khôi phục 3 giá trị `chai/lọ`, `cái/bộ`, `hộp (bộ)` theo quyết định giữ review; (2) O1 chỉ đổi các dòng sẽ là needs_review hoặc multiple_candidates, không đổi rule của dòng đã được cấu trúc đơn giản gán; (3) O2 dùng đúng `_separators` nên 1.858 dòng (mô phỏng 1.874); (4) `unit_rule` của dòng `package_parsed` là rule packaging; (5) cụm `mua tại` bị bỏ vì bắt nhầm tên hãng thật; (6) `identity` dùng từ điển quốc gia của `origins` nên alias O4 làm 9 key hãng "…CH Sec" được cắt nước và 1 hãng "Greece" thành `country_only`.
- **Test**: 120 OK. Đổi kỳ vọng: `test_origin_rules.test_required_cases_and_decision_precedence` — `đài loan (trung quốc)` từ `multiple_candidates` → `extracted_single / đài loan` (O3); `test_identity_rules._base_config` — thêm `reference_phrases`, `singular_common_words` và rule id `reference` (config cũ thiếu `singular_common_words` nên các test "bị từ chối" trước đây có thể đỗ vì sai lý do; thêm `test_base_config_is_valid`).
- **Smoke test** chunk `2025-01-17_2025-01-24` (12.881 dòng) vào `/tmp/smoke_v2`: 40 cột không đổi giống hệt, +`unit_compare`; 352 dòng đổi `unit_status`, 26 đổi xuất xứ, 31 lên identified (`reports/silver_rules_tuning_v2/smoke_reconcile.json`).
- **Sao lưu**: `data/silver/equipments_backup_20261031/` (+ `equipments_backup_20261031.csv`; đồng hồ container UTC); đĩa trống 24 GB, giữ `equipments_backup_20261025`.
- **Chạy toàn bộ**: `PYTHONPATH=src .venv-docker/bin/python -u src/equipments_silver.py` → run `20261031_112520_812384`, exit 0, 183 file, 1.001.706 dòng; báo cáo `reports/silver/equipment_run_20261031_112520_812384.json`.
- **Đối chiếu** (`reports/silver_rules_tuning_v2/reconcile.json`): 40 cột nguồn/làm sạch không đổi; `origin_standard` không đổi ở dòng đã chuẩn hóa trước đó; identified 641.278 → 643.152 = mô phỏng 643.911 − 759 dòng cờ tham chiếu (khớp đúng); độ phủ xuất xứ 77,3604% → 81,3444% (mô phỏng 80,7627% + O1b 0,5843% − 0,0026% chênh O2/O3); `kr` còn đúng 5 key như mô phỏng.
- **Graphify** refresh một lần (`graphify extract ./src --code-only --out ./graphify-out`): 301 node, 768 cạnh, 8 communities (6 file re-extract).
- **Chưa làm / chưa kiểm chứng**: độ chính xác nghiệp vụ của các quy tắc mới; Gold chưa có; `docs/report_facts.md` phải chạy lại script sau mỗi lần chạy lại Silver.

## Mô phỏng quy tắc đơn vị/xuất xứ và khảo sát giá, số lưu hành — phiên sau 2026-10-26 **[chỉ đọc; chưa sửa config/code/dữ liệu]**

- Phần A, B: `reports/rules_tuning_v1/sim/` (`units_sim.py`, `origins_sim.py`, `REPORT_AB.md`). Thay đổi chỉ áp trên bản sao trong bộ nhớ / config tạm trong thư mục output; mô phỏng nền khớp Silver (đơn vị 0 dòng lệch; xuất xứ mẫu 15.000 giá trị 0 lệch).
- Đơn vị (tổng hợp U1+U2+U3+U5): identified 641.278 → 643.539 (64,0186% → 64,2443%, +2.261 dòng), comparison_key 239.418 → 238.846; U5 (chiếc→cái) gộp 2.441 key, `kr` còn 5 key; U1 phát hiện 2.211 dòng unmapped nhưng packaging parsed (1.355 cứu được); U7 ml~lít và g~kg tỷ lệ giá ≈ 1/1000.
- Xuất xứ (O1–O4): độ phủ 77,3604% → 80,7627% (+3,40 điểm %; O1 +31.686 dòng, O2 +1.874, O3 +475, O4 +46); O1 không gán nước khác ứng viên cũ (0 dòng); còn 100.168 dòng "cấu trúc chưa đủ" (86% có mã sản phẩm kèm theo, đuôi dài 29.322 chữ ký).
- Phần C, D: `reports/survey_price_reg/` (`survey_price_reg.py`, `REPORT.md`): suspected_total 166 dòng (0,042% dòng đánh giá), tập trung ở quantity = 2; soLuuHanh có ở 5,85% dòng, 0% trước 2023-09; 1.019 soLuuHanh gắn >= 2 manufacturer_key; 3.515 comparison_key có >= 2 soLuuHanh.
- Chưa kiểm chứng độ chính xác nghiệp vụ của mọi kịch bản; chờ chủ dự án duyệt trước khi áp config.

## Khảo sát chỉ đọc tối ưu units_rules.json / origin_rules.json — phiên sau 2026-10-26 **[chưa sửa config/code/dữ liệu]**

- Script `reports/rules_tuning_v1/survey.py` (duckdb, đọc Silver run 26/10), báo cáo `reports/rules_tuning_v1/REPORT.md`, 21 CSV + `summary.json` cùng thư mục. Không có file nào trong `config/`, `src/`, `data/silver` bị đổi.
- Số chính: đơn vị unmapped 21.043 dòng (trần cứu identified 13.184; top 100 giá trị = 5.216), needs_review 1.641 (952); 2/21 alias đích ngoài accepted (`hộp 100 test`, 148 dòng). Xuất xứ needs_review 184.461: cấu trúc chưa đơn giản 96.935, từ `review_terms` 80.132, review_values 5.934, conditional 1.460; 181.798 dòng có đúng 1 ứng viên (143.324 giá trị — đuôi dài); đài loan + trung quốc 621 dòng; alias tiếng Anh/không dấu còn thiếu chỉ ≈166 dòng.
- "Cứu được" là cận trên, chưa kiểm chứng độ chính xác. Gợi ý ở REPORT.md chờ chủ dự án duyệt.

## Bổ sung quyết định và test resolve_checkpoint_path() — phiên sau 2026-10-26 **[chỉ sửa tài liệu + test]**

- `docs/project_context.md`: bảng "Quyết định đã chốt" bổ sung 4 quyết định (nhanHieu, xuất xứ, quy cách v2, giữ `resolve_checkpoint_path`), cập nhật 4 dòng (model quá chung, Abbott/Roche, đơn vị, nguyên tắc không gộp) theo xác nhận của chủ dự án (cột bằng chứng ghi "CDA xác nhận").
- `tests/test_checkpoint_path.py` (mới, 8 test): Windows tuyệt đối ↔ `/project/data/...`, dấu `/`, tương đối POSIX giữ xử lý cũ, tuyệt đối POSIX giữ nguyên, Windows không có thư mục `data` → `ValueError` rõ ràng, `load_entries()` dùng resolver, và toàn bộ 183 đường dẫn trong checkpoint thật ánh xạ tới file Bronze tồn tại. Toàn suite: **90 test OK**. Không sửa logic pipeline, checkpoint hay Silver.
- `docs/data_rules.md`: thêm mục "Hạn chế của định danh" (16 dòng identified có `|` trong `model_match_key`; Gold nhóm theo 3 cột riêng).

## Hợp nhất tài liệu cho báo cáo đồ án — 2026-10-26 **[chỉ sửa tài liệu + 1 script đo chỉ đọc]**

- Không sửa code pipeline, không chạy Silver/crawler. Script mới: `reports/bronze_price_fields/check_price_fields.py` (chỉ đọc Bronze); output `reports/bronze_price_fields/check_price_fields_output.json`.
- Đo donGia (`cd /project && .venv-docker/bin/python reports/bronze_price_fields/check_price_fields.py`, 183 file, 1.001.706 dòng JSON hợp lệ, 0 dòng lỗi): có cả hai **396.934** (bằng nhau 396.934, khác nhau 0); chỉ donGia **603.207**; thiếu cả hai **1.565**; chỉ donGiaDuThau **0**. **Khớp 4/4 con số chủ dự án đo 23/10**, không lệch. donGia vắng hẳn 1.565 dòng; donGiaDuThau vắng hẳn 604.772 dòng.
- Đo inline chỉ đọc trên Silver mới (duckdb): published_date 2023-01-31 → 2026-10-17; dòng thiếu cả hãng và model trong 2023-08 → 2024-01 là 161.181/161.567 (99,76%), ngoài giai đoạn đó 140.316/840.139 (16,70%) — tổng 301.497; `model <> lower(model)` ở 473.884 dòng (fix giữ hoa/thường đã vào Silver); identified có unit_price > 0: 640.483.
- File sửa: `docs/project_context.md` (viết lại), `docs/data_rules.md` (mục Định danh sản phẩm, Giới hạn nguồn dữ liệu, kiểm tra thủ công; sửa tiêu đề; cập nhật số origins theo run 26/10), `docs/learning.md` (mục 0, 1, 2.3, 3, 4), `docs/progress.md` (mục này + chuyển archive), `docs/archive/progress_2026-10-19_to_22.md` (mới).
- Điểm cần chủ dự án bổ sung: phương pháp kiểm tra "thiếu hãng/model là do nguồn, không do crawler" (data_rules.md để dấu `[CHỦ DỰ ÁN ĐIỀN]`); các quyết định không tìm thấy bằng chứng trong progress/data_rules nên chưa ghi (xem báo cáo phiên).

## Tích hợp định danh vào Silver và chạy lại toàn bộ — 2026-10-25/26 **[đã chạy toàn bộ 183 chunk]**

- File đổi: `src/equipments_silver.py` (gọi `identity` như units/origins; `cached_identity_fields`, `derive_identity_tier`, 7 cột mới trong SCHEMA, `silver_stage=unit_packaging_origin_identity_v1`, báo cáo chất lượng thêm `manufacturer_status_counts`, `model_status_counts`, `identity_tier_counts/percent`, sha256 config identity); `tests/test_silver_identity.py` (mới, 9 test); `reports/silver_identity_integration/reconcile.py` (+ `reconcile.json`).
- Sửa kèm (cần để chạy được trong Docker): `resolve_checkpoint_path()` ánh xạ đường dẫn Windows `D:\...\data\...` trong checkpoint sang `/project/data/...`; không sửa checkpoint. Giải quyết tồn đọng 1 cũ.
- Quyết định "đơn vị đã chuẩn hóa" = `unit_status` ∈ {accepted, mapped}; loại auto_corrected (fuzzy chưa rà mẫu), unmapped, needs_review, invalid, missing.
- Test: `PYTHONPATH=src .venv-docker/bin/python -m unittest discover -s tests` → 82 test OK. Smoke 1 chunk thật `2025-01-17_2025-01-24` (12.881 dòng, thư mục tạm, không ghi đè data/silver): 7 cột mới có đủ; KR của MPV → `nhựa y tế việt nam|kr|cái`; chỉ 5 dòng đổi xuất xứ so với Silver cũ, các cột cũ khác giữ nguyên (trừ `source_file` do đổi đường dẫn).
- Sao lưu: `/project/data/silver/equipments_backup_20261025` và `/project/data/silver/equipments_backup_20261025.csv` (đổi tên, cùng ổ; đĩa trống 21G). `reports/silver/` không tồn tại trước lượt chạy nên không có gì để sao lưu; log cũ nằm ở `/project/logs/`. (Ngày trong tên theo đồng hồ container.)
- Chạy: run `20261026_001547_109203`, 183 file, 1.001.706 dòng; báo cáo `/project/reports/silver/equipment_run_20261026_001547_109203.json`; log `/project/logs/equipments_silver_20261026_001547_109203.log`. `equipments.csv` được xuất lại (10.000 dòng gần nhất).
- Đối chiếu (`reports/silver_identity_integration/reconcile.json`): tổng dòng khớp 1.001.706; xuất xứ đổi trạng thái 555 (needs_review → mapped 286, extracted_single 212, multiple_candidates 36, scoped_origin 20, accepted 1); manufacturer_status và model_status khớp tuyệt đối `reports/identity_profile/summary.json`; identity_tier: identified 641.278 (64,0186%), unidentified 328.130 (32,7571%), pending 32.298 (3,2243%). identified thấp hơn 655.905 là 14.627 dòng (unit unmapped 13.184, needs_review 952, missing 409, invalid 52, auto_corrected 30). Model `kr`: 7 comparison_key, 382 dòng identified (+1 pending, +1 unidentified).
- Chưa kiểm chứng: độ chính xác nghiệp vụ của comparison_key (chưa lấy mẫu, tầng 4); 16 dòng identified có ký tự `|` trong model_match_key nên key có thể mơ hồ; 14.627 dòng accepted×present bị loại vì đơn vị — chưa xem xét nới điều kiện; "model quá chung" chưa tính (để Gold).
- Graphify refresh một lần theo AGENTS.md: `graphify extract ./src --code-only --out ./graphify-out` → 249 nodes, 609 edges, 8 communities (2 file re-extract); query `derive_identity_tier` thấy node mới. Chưa chạy `cluster-only`/export HTML.

## Identity v1.5: sửa join-strip, đo lại Phần 1, Union-Find alias — 2026-10-25 (+07)

Số liệu chỉ lấy từ lần chạy lại trong phiên này (không dùng báo cáo phiên trước); Silver thật 183 file, 1.001.706 dòng, chỉ đọc; không sửa `equipments_silver.py`, origins, `data/silver`.

- **Sửa lỗi** `identity.py` (nhánh sau cắt quốc gia): gọi `_strip_entity_tokens` thêm một lần sau `_join_separated_latin_tokens`. Trước sửa có 234 key accepted / 5.272 dòng còn hậu tố Latin ('erba lachema sro' 1.210, 'diasorin italia spa' 1.020, 'medicon hellas sa' 564, 'immunotech sas' 411); sau sửa: 0 key (đọc `key_row_counts.parquet`). Test mới `test_manufacturer_v15_real_separated_form_exposed_after_country_cut` (5 giá trị thật: "erba lachema s.r.o - ch séc", "erba lachema s.r.o / ch séc", "immunotech s.a.s, pháp", "diasorin italia s.p.a., ý", "medicon hellas s.a/ hy lạp"). Sửa 3 test 1b dùng "gia hưng vina" (nay bị alias cụm đổi thành 'gia hưng vi na') sang giá trị không nằm trong cụm, thêm 1 test alias cụm. **Toàn bộ unit test: 73 test OK** (`python -m unittest discover -s tests`).
- Luồng `manufacturer_key` (`identity.py`): NFC+casefold → marker OEM → "s.a." thay khoảng trắng cùng độ dài → chữ/số → bỏ token OEM → join 1a → strip pháp nhân (1b là token Việt trong config) → cắt quốc gia nếu có dấu phân cách; nếu cắt: strip → join → strip → singular 1c (**một chỗ gọi duy nhất, không gọi hai lần**) → phân loại status → alias cuối.
- Việc 1 (`measure_v15_steps.py` viết lại; output `measure_v15_steps_output.txt`; alias lúc đo = 2 alias cũ), key accepted: trước 1a **24.294**; sau 1a **23.830**; sau 1b **23.803**; sau 1c **23.643**. Dòng accepted→không accepted: 1a 31, 1b 1, 1c 0. Top 50 key gộp mới mỗi bước trong file output (gồm cả đổi tên 1-1). Cache `key_row_counts.parquet` (23.916 dòng key/status, tổng 1.001.706).
- Việc 2 (`union_find_aliases.py`; output `alias_clusters.csv`, `alias_pairs_resolved.csv`, `union_find_output.txt`): 228 cặp → **161 cạnh**, **46 "đã gộp bởi quy tắc"** (41 → 46 sau sửa lỗi), 21 không gộp (16 nhãn f + 5 ghi đè), 0 thiếu key. Cặp canterbury "niu di lân" (rank 188): hai phía cùng key 'canterbury scientific' → "đã gộp bởi quy tắc" (key cũ không còn trong dữ liệu, khớp dự phòng theo chuỗi chữ/số của giá trị gốc). **115 cụm, 251 member, 136 alias cụm + 2 cũ + 5 tay = 143 alias** trong `config/manufacturer_aliases.json`; 0 dây chuyền, 0 xung đột; 45/115 cụm gắn cờ (giữ cả 115 theo quyết định). 5 alias tay → "nhựa y tế việt nam" (key nguồn tồn tại với số dòng): 'nhựa y tế vn' 65, 'cố phần nhựa y tế việt nam mpv' 11, 'nhựa y tế viêt nam' 7, 'cycp nhựa y tế việt nam' 2, 'nhựa y tế việt nam công ty cổ phần nhựa y tế việt nam' 9; không key nào đổi do sửa lỗi. Bản sao 2 alias cũ: `reports/identity_profile/manufacturer_aliases_v14_backup.json`.
- Việc 3 (`run_identity_profile.py`; `summary.json` nay có `manufacturer.distinct_keys_accepted`): key accepted **23.502**; độ phủ top 100/500/2000 = **38,85 / 66,68 / 86,95 %**; accepted×present **655.905 (65,48%)**; dòng áp alias **19.463**; cụm **115**; cặp ứng viên fuzzy còn lại (`alias_candidates.csv`) **54**; model quá chung 5.898 dòng. Model "kr": **3** key — 'nhựa y tế việt nam' 354, 'nhựa y tế sài gòn' 27, 'tanaphar' 2. Model "tnt": **1** key — 'nhựa y tế việt nam' 437 (`kr_tnt_keys.csv`).
- accepted×present 655.937 → 655.905 (−32): `crosstab_delta_explain.py` mô phỏng v1.4 (tắt 1a/1b/1c + 2 alias cũ) tái tạo đúng 655.937, hiện tại 655.905. Đúng 4 giá trị hãng gốc chuyển accepted → needs_review (key chỉ còn token pháp nhân), 32 dòng đều có model present: 'srl' 28, 'srl/ấn độ' 2, 'srl-ấn độ' 1 (token "srl" nay là pháp nhân Latin), 'công ty tnhh một thành viên' 1 ("một thành viên" nay là cụm pháp nhân). Chi tiết `crosstab_delta_status_changes.csv`.
- Chưa làm: duyệt 45 cụm gắn cờ; lấy mẫu độ chính xác alias; Graphify chưa refresh; chưa chạy Silver.

## Identity v1.4: chốt B, sửa lỗi dấu gạch tên nước, đổi tiêu chí model quá chung, điều tra KR/TNT — hoàn thành 2026-10-23 (+07)

- Sửa `src/equipment_normalization/identity.py`: bỏ tham số `mode` và nhánh A (KISS) — cắt quốc gia chỉ khi chuỗi gốc có dấu phân cách ngay trước tên nước (phương án B là hành vi duy nhất); dựng chuỗi chuẩn hóa **giữ độ dài 1:1** với chuỗi gốc (phrase "s.a." thay bằng khoảng trắng cùng độ dài) + mảng spans song song với tokens để ánh xạ vị trí token về chuỗi gốc; `_separator_before_country(folded, country_start)` quét lùi từ ký tự đầu của tên nước, bỏ qua khoảng trắng — dấu gạch bên trong tên nước ("ai-len") không được xét; sửa được lỗi v1.3: "beckman coulter ireland inc., ai-len" giờ cắt được "ai len" rồi bỏ "inc" → "beckman coulter ireland". `simulate_country_cut.py` ghi chú đầu file là lưu trữ v1.3, không chạy được (không sửa logic).
- `tests/test_identity_rules.py`: **32 test OK** — 6 giá trị thật Nhựa y tế Việt Nam đều ra key "nhựa y tế việt nam" (test thường, bỏ expectedFailure); test gọi `mode=` cũ phải TypeError; 2 test thật cho "ai-len" (có dấu phẩy → cắt; không dấu phân cách → giữ). Toàn bộ suite: **66 tests, 4 failure thuộc `test_origin_rules` ('korea', 'korea, germany', 'abc - korea', weighted report) — thay đổi sẵn trong working tree của chủ dự án (origin_rules.json giờ có 'korea', 148 tên), ngoài phạm vi v1.4, không sửa theo ràng buộc**.
- `reports/identity_profile/run_identity_profile.py`: model quá chung đổi tiêu chí — **chỉ >= 3 manufacturer_key**; số >= 5 tên thiết bị còn là cột/số tham khảo (`distinct_equipment_names_reference`, `generic_model_rows_ge5_names_reference`); thêm điều tra KR/TNT `kr_tnt_keys.csv` (mọi key hãng, số dòng, 3 giá trị hãng gốc, 3 tên thiết bị). Chạy lại làm mới toàn bộ output.
- Số liệu v1.4 (1.001.706 dòng): cắt quốc gia **132.439** (v1.3 mode A: 153.192; "ai-len" đóng góp thêm so với mô phỏng B 125.411); key accepted **24.556** (24.361); bảng chéo accepted×present **655.937 (65,48%)**; country_only 10.090; oem 23.355; alias áp 6.946; coverage top 100/500/2000: 37,19/64,68/85,58%; model quá chung **7.365 dòng** (trước 20.354 theo tiêu chí cũ OR); tham khảo >=5 tên: 435.990 dòng.
- Điều tra KR/TNT (`kr_tnt_keys.csv`, chỉ báo cáo, chưa thêm alias): kr 348 dòng key "nhựa y tế việt nam" (biến thể gốc gồm "công ty cổ phần nhựa y tế việt nam", "ctcp...", "…(mpv)") + 27 "nhựa y tế sài gòn" + 3 "nhựa y tế vn" + 2 "tanaphar" + các đơn lẻ 1 dòng: "cố phần nhựa y tế việt nam mpv" (lỗi chính tả "cố"→"cổ"), "nhựa y tế viêt nam" (thiếu dấu), "nhựa y tế việt nam công ty cổ phần nhựa y tế việt nam" (tên lặp 2 lần). tnt 431 dòng "nhựa y tế việt nam" + 4 "nhựa y tế vn" + 1 "cycp nhựa y tế việt nam" + 1 tên lặp. Ứng viên alias tiềm năng để duyệt lần sau: "cố phần..." (typo), "nhựa y tế viêt nam" (thiếu dấu), "nhựa y tế vn", "cycp...".
- Đã quyết không làm: không thêm "sản xuất tại" vào oem_markers; không thêm placeholder; không thêm alias mới.
- Chưa xác minh: tính đúng nghiệp vụ của "nhựa y tế sài gòn" (có thể là công ty thật khác — không tự gộp); 4 failure origin ngoài phạm vi.

## Tái cấu trúc docs/learning.md + bổ sung mục Bronze — hoàn thành 2026-10-23 (+07)

- Chỉ sửa `docs/learning.md` (viết lại theo cấu trúc mới: mục 0 bản đồ tổng quan với sơ đồ chữ + bảng trạng thái + ví dụ đời thường cho cả luồng; mục 1 Bronze; mục 2 Silver với mục 2.3 có sơ đồ 4 tầng identity; mục 3 Gold ghi rõ KẾ HOẠCH PostgreSQL/DuckDB; mục 4 mở rộng hợp đồng; mục cuối "Trạng thái xác minh"). Không sửa code/config/data; không chạy crawler/pipeline; không refresh Graphify.
- Mục Bronze viết DỰA TRÊN CODE VÀ LOG THẬT đã đọc: `src/equipments_crawl.py` (368 dòng), `src/contracts_crawl.py`, `src/investors_crawl.py`, `config/payload_template.json`, `config/equipments_checkpoint.json`, `logs/equipments_crawl_20261018_122623.log` ("Tổng số dòng đã có: 1001706"), đếm 183 file JSONL bằng `find`. Nội dung xác minh được: endpoint/index/filters (type=HANG_HOA, tab=THIET_BI_VAT_TU_Y_TE, khoảng ngay_dang_tai_kqlcnt), PAGE_SIZE=2500 / MAX_RESULTS=10000, chia đệ quy theo ngày giữa, một ngày >10k raise, checkpoint (path/rows/coverage/closed, skip điều kiện, lookback 2 chunk), .tmp+replace, kiểm tra số dòng vs docCount, Retry/SSL SECLEVEL=1, tổ chức file year/month.
- Số liệu donGia (396.934 dòng có donGiaDuThau và 100% bằng donGia; 1.565 thiếu cả hai) là kết quả đo của chủ dự án 23/10, **chưa có artifact trong repo tại thời điểm đó (đã có từ 26/10: `reports/bronze_price_fields/`)** — learning.md ghi rõ nguồn và hạn chế này. Quan sát nhanHieu/cauHinh/winningCode/diaDiem ghi rõ là quan sát từ một dòng mẫu.
- Sửa lỗi cũ khi tái cấu trúc: ví dụ model "EC-1250K" (trước ghi nhầm ECG-1250K); bỏ ví dụ units tự mâu thuẫn về "test"/SequenceMatcher 0,92; cập nhật số liệu identity về lần đo v1.3 (24.361 key, cắt 153.192 dòng, 6 giá trị thật chỉ hội tụ ở mode B).
- Chưa xác minh mới: không có; các hạn chế cũ giữ nguyên (checkpoint Windows path, coverage ≠ accuracy).

## Identity v1.3: alias cuối cùng, mô phỏng cắt quốc gia A vs B — hoàn thành 2026-10-23 (+07)

- Sửa: `src/equipment_normalization/identity.py` (`manufacturer_key(value, mode="A"|"B")` — A mặc định; alias áp **CUỐI CÙNG**, đích alias không bị cắt tiếp; helper `_separator_before_country` cho mode B), `config/manufacturer_aliases.json` (thêm alias duyệt "mpv" → "nhựa y tế việt nam"), `tests/test_identity_rules.py`, mới `reports/identity_profile/simulate_country_cut.py` (+ `simulation_summary.json`, `simulation_diff_top30.csv`); làm mới output đo chính.
- Test: **31 test identity OK (1 expectedFailure chủ ý — mode A chưa đạt kỳ vọng 6 giá trị)**; toàn bộ suite **65 tests OK**. Kỳ vọng 6 giá trị thật cùng key "nhựa y tế việt nam": **B đạt cả 6**; A chỉ đạt 3 (3 giá trị công ty thường bị cắt thành "nhựa y tế").
- Mô phỏng toàn bộ Silver (1.001.706 dòng, chỉ đọc):
  | Chỉ số | A (mặc định) | B (cần dấu phân cách) |
  |---|---|---|
  | Dòng bị cắt quốc gia | 153.192 | **125.411** |
  | việt nam / anh / mỹ bị cắt | 22.446 / 2.190 / 39.612 | 11.775 / 941 / 36.370 |
  | Số key accepted | 24.099 | 24.313 |
  | Độ phủ top 100/500/2000 | 37,06/64,86/85,71% | 37,08/64,65/85,57% |
  | accepted×present (bảng chéo) | 655.936 (65,48%) | 655.940 (65,48%) |
  | Model quá chung (chỉ ≥3 key / chỉ ≥5 tên / cả hai) | 9.418 / 220.008 / 215.982 | 9.455 / 220.868 / 215.122 |
  | key hãng khác nhau của model "kr" / "tnt" | 8 / 5 | 7 / 4 |
- Dòng khác A vs B: **27.790 dòng / 1.177 giá trị gốc** (theo endswith: việt nam 10.568, anh 1.191, mỹ 3.210). Top diff thật: "công ty cổ phần nhựa y tế việt nam" 3.999 dòng (A "nhựa y tế" vs B "nhựa y tế việt nam"); "beckman coulter ireland inc., ai-len" 2.142 dòng — B không cắt vì tên nước trong gốc là "ai-len" (dấu gạch, không khớp cụm "ai len" trong từ điển) dù có dấu phẩy phía trước: B thận trọng với tên nước ghép gạch nối; "công ty cp vật tư y tế hồng thiện mỹ" 1.113 và "hồng thiện mỹ" 926 (A cắt "mỹ" là phần tên công ty, B giữ).
- Lưu ý số liệu: so với lần chạy trước (bước 1b), cut_rows giảm 157.934 → 153.192 vì (a) alias áp cuối nên đích alias không bị cắt, (b) alias "mpv" mới gom biến thể. Chưa đổi hành vi mặc định (vẫn A); chưa gộp alias nào ngoài "mpv" đã duyệt.
- Chưa xác minh: tính đúng nghiệp vụ của B với các dấu phân cách hiếm; selection "korea" đơn lẻ trong từ điển origins (chưa có, không tự thêm).

## Định danh bước 1b: cắt quốc gia, OEM, model_match_key, alias duyệt — hoàn thành 2026-10-23 (+07)

- Áp 10 quyết định duyệt của người dùng. Sửa: `src/equipment_normalization/identity.py` (viết lại luồng manufacturer), `config/identity_rules.json` (tách token Latin-chỉ-cuối / Việt-đầu-cuối; thêm "cp","ctcp","cty"; thêm oem_markers; thêm rule ids country_only/country_strip/oem_relationship/alias), tạo `config/manufacturer_aliases.json` (1 alias duyệt: "nhựa y tế việt nam mpv" → "nhựa y tế việt nam"), viết lại `reports/identity_profile/run_identity_profile.py`, mở rộng `tests/test_identity_rules.py`.
- Từ điển quốc gia **dùng lại từ origins.py**: `identity.load_rules()` gọi `origins.load_rules()` và lấy `ORIGIN_RULES["names"]` (146 tên, đã gồm alias tiếng Anh: germany, vietnam, usa, japan, united kingdom...). Không tạo danh sách quốc gia mới; không sửa origin_rules.json.
- Vị trí cắt token pháp nhân: bản trước cắt ở mọi vị trí (sai); bản mới token Latin (inc, ltd, co, ag, gmbh...) chỉ cắt ở CUỐI, lặp được ("alpha co ltd" → "alpha"; "Co-Diagnostics" giữ "co"); cụm Việt (công ty, tnhh, cổ phần, cp, ctcp, cty) cắt ở ĐẦU hoặc CUỐI. Không xóa nội dung ngoặc: "roche diagnostics (suzhou) ltd" → "roche diagnostics suzhou" (khác "roche diagnostics").
- Mới: `model_match_key` = casefold + gộp khoảng trắng, giữ dấu câu; model gốc vẫn không đụng. `country_only` (giá trị hãng chỉ là 1 quốc gia, key=null); `oem_relationship` (chứa "sản xuất cho"/"manufactured for"/"made for" → needs_review, key vẫn tính để thống kê, marker bị bỏ khỏi key); alias duyệt áp sau chuẩn hóa token, trước cắt quốc gia.
- Test: **28 test identity OK; toàn bộ suite 62 tests OK**.
- Đo lại toàn bộ Silver (183 file, 1.001.706 dòng, chỉ đọc; ghi đè reports/identity_profile/ — output của chính tác vụ):
  - Key hãng: 43.463 thô → 28.967 (trước cắt quốc gia) → **24.363 key (-43,95% so thô)**. Dòng cắt quốc gia: **157.934** (top: mỹ 39.612, việt nam 27.188, đức 13.192, trung quốc 11.254, germany 9.232).
  - Trạng thái hãng: accepted 666.324 / empty 301.542 / **country_only 10.097** / needs_review 23.743 (trong đó **oem_relationship 23.355**; suffix-only/quá ngắn chỉ 388). Alias duyệt áp dụng: 4.742 dòng.
  - Bảng chéo chính (hãng × model): accepted×present **655.936 (65,48%)**; empty×empty 301.497 (30,10%); needs_review×present 23.533 (2,35%); country_only×present 8.734 (0,87%).
  - Model theo match key: present 688.248 dòng → 172.912 match key; model quá chung **TỔNG 20.657** (CSV top 100). Bỏ mục case_space_variants (tự hội tụ theo match key).
  - brand trống 30,35% (không đổi).
- Quan sát chờ duyệt (không tự quyết): (1) công ty tên chứa quốc gia bị cắt — "công ty cp nhựa y tế việt nam" → "nhựa y tế"; và "…việt nam/việt nam" chỉ cắt 1 lần → "nhựa y tế việt nam" (2 key khác nhau cho cùng công ty; có thể thấy trong alias_candidates) — đề nghị cân nhắc lặp cắt quốc gia đến ổn định; (2) token "anh" (Anh = UK trong từ điển) có thể cắt nhầm tên hãng Việt; (3) OEM marker rất phổ biến (23.355 dòng) — cần xem danh sách marker có phủ "sản xuất tại" không (chưa thêm).

## Định danh sản phẩm bước 1: manufacturer_key + model_status — hoàn thành 2026-10-23 (+07)

- Tạo mới: `src/equipment_normalization/identity.py`, `config/identity_rules.json`, `tests/test_identity_rules.py`, `reports/identity_profile/run_identity_profile.py` + 6 file CSV/JSON báo cáo. **KHÔNG tích hợp vào `equipments_silver.py`** (chờ duyệt); không sửa units.py/origins.py/rules/data/checkpoint.
- Khuôn mẫu theo units.py/origins.py: `load_rules()` validate chặt config; hàm trả cột status/rule/reason; `lru_cache` theo giá trị; model và manufacturer **giữ nguyên giá trị gốc** (data_rules.md).
- `manufacturer_key`: NFC + casefold + bỏ token/cụm pháp nhân (danh sách trong rule JSON: inc, ltd, llc, gmbh, ag, co, corp, corporation, company, limited, jsc, pvt, tnhh, "công ty", "cổ phần", cụm "s.a.") + chỉ giữ chữ/số (giữ dấu tiếng Việt); status accepted/empty/needs_review (chỉ còn hậu tố; quá ngắn < 2 ký tự). `model_status`: placeholder (đúng 5 giá trị config: "-", ".", "0", "không có", "không áp dụng", so khớp sau trim+casefold) / empty / present.
- Test: **17 test OK** (`python -m unittest tests.test_identity_rules`); ví dụ thật: "Bio-Rad Laboratories Inc." → "bio rad laboratories", placeholder và model "C-310-5"/"ODD: MPV"/"BTK5: ECO" giữ nguyên; ví dụ tự tạo ghi rõ.
- Đo toàn bộ Silver (183 file, **1.001.706 dòng**, pyarrow chỉ đọc, không ghi đè data/silver; duckdb không có trong môi trường nên dùng pyarrow, rapidfuzz 3.14.6 có sẵn):
  - manufacturer: 43.463 giá trị thô → **28.997 key (-33,28%)**; accepted 699.703 dòng, empty 301.542, needs_review 461. Độ phủ top 100/500/2000 key: **31,72% / 59,27% / 81,75%**.
  - model: present 688.248 (68,71%), placeholder 10.146 (1,01%), empty 303.312 (30,28%); 182.106 model present distinct.
  - Alias ứng viên (chỉ liệt kê, chưa gộp): 300 cặp top theo tổng số dòng, rapidfuzz ratio ≥ 90 trên top 3000 key; ví dụ "beckman coulter mỹ" ↔ "beckman coulter", "backman coulter mỹ" (lỗi chính tả thật).
  - Model "quá chung" top 100 (≥3 key hãng hoặc ≥5 tên thiết bị, cap đếm 10/12): GPT, BT.VKC.01, DI-HL, "ODD: MPV"...
  - Biến thể chỉ khác hoa/thường/khoảng trắng trong cùng key: 6.471 nhóm, 7.794 cặp dư thừa (vd "Banapha"/"BANAPHA").
  - brand (nhanHieu): trống 30,35%; 30 mẫu cho thấy phần lớn là **tên sản phẩm/bao bì**, không phải thương hiệu.
- Chờ người dùng duyệt: gộp alias từ `alias_candidates.csv`; bổ sung placeholder (top 100 model không lộ placeholder mới — gợi ý xem "KR", "TNT", "66300"); ngưỡng min 2 ký tự; rủi ro token ngắn "ag"/"co" cắt nhầm; ngưỡng "quá chung" 3/5; có dùng nhanHieu làm tên sản phẩm không.
- Chưa xác minh: tính đúng nghiệp vụ của key (deterministic ≠ đúng); danh sách suffix có thể còn thiếu ("trách nhiệm hữu hạn", "corporation" viết tắt...); sample 30 brand chưa đủ kết luận.

## Hoàn tác tích hợp platform_path_resolver trong equipments_silver.py — hoàn thành 2026-10-23 (+07)

- Bối cảnh: ngày 23/10 một công cụ AI khác (gng) được nhờ chỉ review nhưng đã tự sửa `src/equipments_silver.py` (~01:05) để tích hợp `src/platform_path_resolver.py` vào `load_entries()`; người dùng không duyệt, đã xóa `platform_path_resolver.py`, `canonical_pricing_normalizer.py`, `gold_star_schema.py`. Nhiệm vụ: hoàn tác đúng phạm vi, không đụng gì khác.
- Tham chiếu grep toàn bộ `src/`, `tests/`, `config/` trước khi sửa: chỉ 2 chỗ, đều trong `src/equipments_silver.py` — dòng 15 (`from platform_path_resolver import resolve_checkpoint_path`) và dòng 431 (`path = resolve_checkpoint_path(saved['path'], PROJECT_DIR)`). tests/ và config/: 0 tham chiếu. Không tìm thấy thư mục backup `EGP_backup_23-10`; nguồn khôi phục chính xác là git HEAD `c564f22` (19/10 12:54 +07).
- Sửa đúng 2 chỗ: gỡ import dòng 15; khôi phục logic `load_entries()` về `path = Path(saved['path']); if not path.is_absolute(): path = PROJECT_DIR / path` (bỏ luôn nhánh `FileNotFoundError` gắn với resolver). Giữ nguyên các thay đổi đã duyệt 19–20/10: `clean_text_preserve()`, nhánh `target == 'model'`, docstring CSV "10.000", `parse_decimal`, `parse_datetime`, `SCHEMA`, `FIELD_MAP`, `CSV_MAX_RECORDS`, tích hợp units/origins — kiểm chứng bằng `git diff --ignore-cr-at-eol` sau sửa, chỉ còn đúng 3 thay đổi đã duyệt đó.
- Kiểm tra thật (container, `/project/.venv-docker/bin/python`): `ast.parse` OK; `import equipments_silver` (PYTHONPATH=src) OK, `CSV_MAX_RECORDS=10000`; grep 4 tên ký hiệu (`platform_path_resolver`, `resolve_checkpoint_path`, `extract_repo_relative_path`, `to_portable_relative_path`) → 0 match trong code nguồn; `python -m unittest` trong tests/ → **Ran 34 tests — OK** (20 test cũ + 14 test hợp đồng thêm 20/10 có sẵn trong cây làm việc; chưa đối chiếu lại từng test cũ với mốc 20-test).
- Smoke Silver trên **một** chunk nhỏ (dữ liệu thật, 1 dòng đầu của Bronze `2025-10-01_2025-10-08`): chép vào `/tmp/silver_smoke/bronze/`, checkpoint tạm với path tuyệt đối, vá `CHECKPOINT_PATH/SILVER_DIR/REPORT_DIR/LOG_DIR/CSV_PATH` vào `/tmp` rồi gọi `main()`. Kết quả: `load_entries()` đọc đúng path tuyệt đối; 1 dòng → 1 Parquet (unit accepted=1, origin accepted=1, rule `origin_exact_v2`), CSV 1 dòng + header. **Không ghi gì vào `data/silver`, `reports/silver`, `logs/` của dự án.**
- Người dùng đã tự thực hiện ngoài phiên này: xóa `src/__pycache__/platform_path_resolver.cpython-313.pyc` tồn dư; commit các thay đổi. (Tôi không xác minh commit.)
- Chưa xác minh: full pipeline 183 chunk (không chạy theo ràng buộc); hành vi với checkpoint đường dẫn Windows (`D:\...`) trong Docker — hạn chế đã biết, không giải quyết trong tác vụ này (sau đó 26/10 `resolve_checkpoint_path()` được thêm trong tác vụ tích hợp identity; cần chủ dự án xác nhận). Đề xuất còn mở trong `docs/giai_phap_khac_phuc.md` mục 1 (plan, chưa thực hiện; file này sau đó đã bị xóa).
- Bài học học tập: không tạo mục mới trong `docs/learning.md` — hành vi `load_entries()` đã nằm trong quy ước hiện có; đây là hoàn tác về trạng thái đã ghi nhận.
