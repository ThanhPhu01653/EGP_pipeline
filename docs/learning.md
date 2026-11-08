# Ghi chú học tập — docs/learning.md

Tài liệu này viết bằng tiếng Việt để sinh viên MIS (MIS, HUST) học Python và dữ liệu hiểu luồng xử lý thực tế trong dự án. Giữ nguyên tên hàm, biến, file, số liệu và bằng chứng từ code/repo.

Cấu trúc: mục 0 là bản đồ tổng quan; mục 1 Bronze; mục 2 Silver (gồm các tầng chuẩn hóa); mục 3 Gold (kế hoạch); mục 4 mở rộng hợp đồng. Mỗi mục có: bài toán, ví dụ đời thường, đầu vào → xử lý → đầu ra, quyết định quan trọng, hạn chế, câu hỏi hội đồng có thể gặp, và câu hỏi tự kiểm tra (gợi ý đáp án để riêng cuối mục).

---

## Mục 0 — Bản đồ tổng quan

### Luồng dữ liệu (sơ đồ chữ)

```
EGP API (muasamcong.mof.gov.vn, POST search_prc)
   |  crawler chia chunk ngày, checkpoint
   v
Bronze  data/bronze/<nguồn>/...  (JSONL thô, giữ nguyên payload)
   |  equipments_silver.py: FIELD_MAP, chuẩn hóa text/ ngày/ số
   v
Silver  data/silver/equipments/  (Parquet theo chunk + CSV preview)
   |  chuẩn hóa: units.py, origins.py, identity.py (đã tích hợp 26/10: identity_tier, comparison_key)
   |  (kế hoạch) star schema
   v
Gold  (KẾ HOẠCH: PostgreSQL đã chốt; DuckDB để khảo sát)
   |
   v
Phân tích / dashboard (KẾ HOẠCH: Power BI đã chốt; Airflow chỉ thêm nếu còn thời gian)
```

Ví dụ đời thường cho cả luồng: kho hàng siêu thị. Xe tải chở hàng về còn nguyên kiện, tem lộn xộn (Bronze = nhập kho thô, giữ nguyên như nhận được). Nhân viên kho mở kiện, phân loại, dán nhãn chuẩn, xếp lên kệ theo mã (Silver = làm sạch, chuẩn hóa, gắn trạng thái). Sau đó sắp theo gian hàng theo nhu cầu bán (Gold = mô hình phân tích). Cuối cùng màn hình bán hàng đọc từ gian hàng (dashboard). Không có khâu nhập kho thô trung thực thì mọi khâu sau đều nghi ngờ; không có khâu dán nhãn chuẩn thì tìm hàng trong kho như mò kim đáy bể.

### Bảng trạng thái từng phần

| Phần | Trạng thái | Mục chi tiết | Bằng chứng |
|---|---|---|---|
| Crawl Bronze thiết bị | Đã làm (18/10) | Mục 1 | `logs/equipments_crawl_20261018_122623.log` ("Tổng số dòng đã có: 1001706"), `src/equipments_crawl.py` |
| Bronze hợp đồng / nhà đầu tư | Đã làm (script + snapshot) | Mục 1 | `src/contracts_crawl.py`, `src/investors_crawl.py`, `docs/progress.md` (20/10) |
| Silver thiết bị | **Đã xong, đã đóng** (run `20261031_222552_210629`, 1.001.706 dòng) | Mục 2 | `reports/silver/equipment_run_20261031_222552_210629.json`, `logs/equipments_silver_20261031_112520_812384.log`; số dùng cho báo cáo: `docs/report_facts.md` |
| Chuẩn hóa đơn vị (units) | Đã làm, đã chạy Silver (đợt tối ưu 31/10: quy cách, alias) | Mục 2.1 | `docs/data_rules.md`, `reports/silver_rules_tuning_v2/reconcile.json` |
| Chuẩn hóa xuất xứ (origins) | Đã làm, đã chạy Silver (đợt tối ưu 31/10: quy tắc nhãn, lãnh thổ) | Mục 2.2 | `docs/data_rules.md`, `reports/silver_rules_tuning_v2/reconcile.json`, `reports/origin_divergence/` |
| Định danh bước 1 (identity) | Đã làm, **đã tích hợp và chạy Silver** (26/10; thêm cụm tham chiếu 31/10) | Mục 2.3 | `reports/identity_profile/`, `tests/test_identity_rules.py`, `tests/test_silver_identity.py` |
| Tầng 2 comparison_key (identity_tier) | **Đã làm** (chạy toàn bộ 26/10; dùng `unit_compare` từ 31/10) | Mục 2.3 | `reports/silver_identity_integration/reconcile.json`, `reports/silver_rules_tuning_v2/reconcile.json` |
| Tầng 3 kiểm tra nhóm (cờ model quá chung) | Đo được 5.898 model theo tiêu chí >= 3 key; cờ chính thức tính ở Gold — kế hoạch | Mục 2.3 | `reports/identity_profile/generic_models.csv` |
| Nhóm hàng 2 cấp | Đã làm, đã chạy Silver (31/10) | Mục 2.4 | `config/product_group_rules.json`, `docs/report_facts.md` |
| Tầng 4 độ chính xác | Đã đo trên mẫu 150 dòng + 60 dòng nhóm hàng (AI điền trước, chủ dự án soát) | Mục 2.3 | `reports/accuracy_sample_v1/` | Mục 2.3 | — |
| Phân tích hợp đồng (khám phá chỉ đọc) | Đã làm | Mục 4 | `reports/contracts_progress/`, `reports/contracts_equipment_coverage/` |
| Contracts Silver, Gold (PostgreSQL), OLAP, dashboard (Power BI) | Kế hoạch; hạn nộp cuối 12/2026 | Mục 3 | `docs/project_context.md` |

### Chưa có bằng chứng / biết là hạn chế

- Đường dẫn checkpoint vẫn lưu kiểu Windows (`D:\...`); từ 26/10 `resolve_checkpoint_path()` ánh xạ sang `/project/data/...` nên Silver chạy được trong Docker (đã chạy toàn bộ). Chủ dự án đã duyệt giữ hàm này; có `tests/test_checkpoint_path.py` (23/10 từng hoàn tác một resolver khác chưa duyệt).
- Độ bao phủ (coverage) ≠ độ chính xác: `extracted_single`/`auto_corrected` của origins và units (quy tắc nhãn O1 mới chỉ xem 20 dòng mẫu), và độ chính xác của `comparison_key` chỉ mới đo trên mẫu 150 dòng (xem `docs/report_facts.md`); cả 115 cụm alias (kể cả 45 cụm gắn cờ) đã được chủ dự án soát và xác nhận đúng; kết quả đo identity là deterministic chứ chưa kiểm chứng nghiệp vụ.
- Chưa làm (hướng phát triển): quy đổi ml/lít, g/kg; ~100.000 dòng xuất xứ cấu trúc dài; ghép `soLuuHanh` với dữ liệu Bộ Y tế; cờ giá ở Gold.
- Nguyên nhân thiếu hãng/model ở ~30% dòng (tập trung 8/2023–1/2024): chủ dự án xác định do nguồn chứ không do crawler, nhưng phương pháp kiểm tra chưa ghi trong repo (xem `docs/data_rules.md`, "Giới hạn nguồn dữ liệu").
- Quy tắc "đơn vị đã chuẩn hóa" (accepted/mapped/package_parsed, loại auto_corrected) cho `identity_tier` đã được chủ dự án xác nhận.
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

- Checkpoint vẫn lưu đường dẫn Windows; Silver đọc được nhờ `resolve_checkpoint_path()` (26/10), còn crawler chưa được kiểm tra chạy lại trong Docker.
- Một ngày > 10.000 dòng làm crawler dừng (chưa có phân vùng phụ theo trường khác).
- Chưa có audit độc lập toàn tập (trùng dòng giữa 2 lần lookback, ngày khuyết).
- Nguồn thiếu trường hãng/model: ~30,10% toàn tập (301.497 dòng) không có hãng và model; trong giai đoạn 8/2023–1/2024 tỷ lệ này là 99,76% (161.181/161.567 dòng theo `published_date`), ngoài giai đoạn đó 16,70%. Chủ dự án xác định đây là hạn chế của nguồn (không phải lỗi crawler); phương pháp kiểm tra chưa ghi trong repo (`docs/data_rules.md`, "Giới hạn nguồn dữ liệu").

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
Tầng 3: kiểm tra nhóm nghi lẫn (model quá chung, alias cần duyệt)        [ĐO ĐƯỢC 5.898 model; cờ chính thức tính ở Gold — CHƯA LÀM]
Tầng 4: đánh giá (độ phủ; độ chính xác qua lấy mẫu)                      [độ phủ đã đo (identified 64,21%); độ chính xác CHƯA]
```

**Case study xuyên suốt (dữ liệu thật)**: dòng kẹp rốn trẻ sơ sinh — `hangSanXuat` "công ty cổ phần nhựa y tế việt nam" (và biến thể "công ty cp...", "ctcp...", "…việt nam/việt nam"), `kyMaHieu` "KR"; "TNT" là túi nước tiểu cùng hãng; "66300" là model Bio-Rad do OEM sản xuất. Qua các tầng:
- Tầng 1: token pháp nhân ("công ty", "cp", "ctcp", "cổ phần") cắt đúng vị trí; "việt nam" trong tên công ty không bị cắt vì không có dấu phân cách (phương án B đã chốt); alias duyệt "mpv" → "nhựa y tế việt nam"; `model_status("KR") = present`.
- Tầng 3: model "KR" có 76 cách ghi hãng thô (`manufacturer_raw`), ra **7 key hãng** ở v1.4 (trước gộp alias; `simulation_summary.json`) và còn **3 key hãng = 3 công ty** sau alias v1.5: `nhựa y tế việt nam` 354 dòng, `nhựa y tế sài gòn` 27 (có thể là công ty khác — không tự gộp), `tanaphar` 2 (`kr_tnt_keys.csv`). Cờ "model quá chung" (>= 3 key) sẽ được tính ở Gold.
- Tầng 4: độ phủ đã đo (bảng chéo accepted×present 655.141 dòng = 65,40%; identified 643.152 = 64,21%); độ chính xác chưa lấy mẫu.
- Tầng 2 đã làm: dòng KR hội tụ về **5 `comparison_key`** (run 31/10): `nhựa y tế việt nam|kr|cái` 350, `nhựa y tế sài gòn|kr|cái` 27, `tanaphar|kr|cái` 2, `nhựa y tế việt nam|kr|bộ` 2, `nhựa y tế việt nam|kr|cây` 1. Trước 31/10 là 7 key vì `chiếc` bị coi khác `cái` (23 + 1 dòng); alias `chiếc`→`cái` đã gộp. Diễn biến KR: 76 cách ghi hãng thô → 7 key hãng (v1.4) → 3 key hãng (v1.5) → 5 comparison_key (31/10). `bộ` và `cây` giữ riêng vì khác đơn vị đếm (chưa chắc thì không gộp).

**manufacturer_key và model_status (tầng 1)** — quy tắc đầy đủ (luồng từng bước, token pháp nhân, trạng thái, placeholder) ở `docs/data_rules.md`, mục "Định danh sản phẩm". Ý chính để giải thích: chuẩn hóa **xác định** (không fuzzy) → cắt pháp nhân đúng vị trí → chỉ cắt quốc gia khi có dấu phân cách → alias do người duyệt áp cuối cùng; giá trị gốc không bao giờ bị sửa. Chi tiết quyết định: `docs/progress.md` (v1.3–v1.5) và bảng "Quyết định đã chốt" trong `docs/project_context.md`.

**Số liệu thật** (đo v1.5 trên run 26/10, `reports/identity_profile/summary.json`; số run 31/10 ở `docs/report_facts.md`): 43.463 giá trị hãng thô → 28.493 key trước cắt quốc gia → 23.760 key sau cắt → **23.502 key accepted** (giảm 45,33% so với giá trị thô); cắt quốc gia 132.771 dòng (mỹ 36.370, đức 13.022, việt nam 11.775...); country_only 10.090; OEM 23.355; alias áp 19.463 dòng. Model: present 688.248 (68,71%) → 172.912 match key; placeholder 10.146 (1,01%). Độ phủ top 100/500/2000 key: 38,85/66,68/86,95%. Model quá chung: 5.898 `model_match_key` (tiêu chí >= 3 key; đây là số model, không phải số dòng).

**Câu tham chiếu hồ sơ (31/10)**: một số ô hãng/model không ghi tên mà ghi "Tham chiếu bảng chào giá", "Chi tiết tại bảng phạm vi cung cấp". Trước đây chúng thành `manufacturer_key` giả và vẫn vào nhóm `identified`. Nay danh sách cụm trong `identity_rules.json` (`reference_phrases`) đánh dấu hãng là `needs_review` (699 dòng) và model là `placeholder` (724 dòng); dòng hãng-tham-chiếu nhưng có model thật rơi vào `pending`. Cụm "mua tại" bị bỏ vì bắt nhầm tên hãng thật ("Harris/ Mua tại Việt Nam"). Đây là ví dụ cho nguyên tắc "chỉ dùng danh sách cụm đã duyệt, không suy rộng; cụm nào bắt nhầm thì bỏ".

**Ví dụ đời thường**: (1) danh bạ — bỏ "công ty/corp" để gom "Minh", nhưng không tự đoán hai "Minh" là một người (không fuzzy, alias phải duyệt); (2) tên đăng nhập — "An.Nguyen" và "an nguyen" là một người, "an-nguyen" là người khác (model_match_key giữ dấu câu); (3) phong bì — "Nguyễn Văn A, Hà Nội" (Hà Nội là địa chỉ, cắt được) vs "Công ty Sữa Hà Nội" (Hà Nội là tên, không cắt) — hành vi v1.4 chỉ cắt quốc gia khi có dấu phân cách ngay trước tên nước.

**Hạn chế**: deterministic ≠ đúng nghiệp vụ; tên quốc gia ngắn ("anh") đứng sau dấu phân cách vẫn bị cắt (941 dòng ở mô phỏng mode B); `comparison_key` chưa gồm quy cách đóng gói; độ chính xác tầng 4 đã lấy mẫu (xem `docs/report_facts.md`); script `simulate_country_cut.py` là lưu trữ v1.3, không chạy được.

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
- Quyết định: đơn vị auto_corrected KHÔNG tính là chuẩn hóa (fuzzy chưa rà mẫu) → 29 dòng bị loại; tổng 11.989 dòng accepted×present không đạt điều kiện đơn vị. Kết quả (run 31/10): identified 643.152 (64,21%), pending 32.338 (3,23%), unidentified 326.216 (32,57%). So với run 26/10 (641.278): +2.633 dòng nhờ quy cách và alias đơn vị, −759 dòng do câu tham chiếu hồ sơ.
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

## Mục 3 — Gold: kho dữ liệu phân tích (KẾ HOẠCH — chưa triển khai)

**Trạng thái**: chưa có schema DIM–FACT, chưa có code join/aggregation trong repo. Đây là mục **kế hoạch**, không viết như đã làm.

**Định hướng đã thống nhất (plan)**:
- Công nghệ đã chốt: Gold trên **PostgreSQL**; dashboard **Power BI**; Airflow chỉ thêm nếu còn thời gian; công cụ khảo sát phân tích: **DuckDB** (đã cài ngày 23/10, `duckdb==2.0.0` trong `requirements.txt`; hiện dùng để đọc Parquet Silver, chưa có pipeline).
- Kiến trúc dự định: decoupled Star Schema + bridge table để tránh join many-to-many giữa thiết bị và hợp đồng (lý do: một thông báo có nhiều nhà thầu và nhiều hạng mục, join thẳng thiết bị với hợp đồng sẽ nhân bản dòng và làm sai tổng).
- Khóa join ứng cử: thiết bị `maTbmt` ↔ hợp đồng `notifyNo` (cấp thông báo); `soQuyetDinh` **không** phải khóa join đã chứng minh; danh sách nhà cung cấp trúng thầu cần explode với kiểm tra cardinality — tất cả là **đề xuất**, chưa xác minh.
- Trước khi tổng hợp: kiểm tra cardinality join (ràng buộc của chủ dự án).
- Cờ "model quá chung" (>= 3 `manufacturer_key` cho một `model_match_key`) sẽ tính ở Gold bằng SQL trên `comparison_key`; Silver không tính cờ này.

Ví dụ đời thường: gian hàng bán (mục 0) chưa dựng — đang ở giai đoạn chọn kệ nào, hàng nào xếp cạnh nhau; quy tắc là "đếm số kiện trên mỗi kệ trước" (cardinality) để không tính trùng hàng khi một kiện nằm nhiều gian.

Câu hỏi hội đồng: (1) "Vì sao PostgreSQL cho Gold mà DuckDB chỉ để khảo sát?" — Gold cần kho bền, nhiều người truy vấn; DuckDB nhúng/in-process phù hợp phân tích cá nhân. (2) "Vì sao cần bridge table?" — một thông báo có nhiều nhà thầu trúng nhiều hạng mục; join thẳng sẽ nhân bản dòng (fan-out) làm sai tổng. (3) "Grain nào cho bảng giá?" — đề xuất cấp thông báo + dòng hàng hóa; chưa chốt.

---

## Mục 4 — Phần mở rộng: hợp đồng / tiến độ (mở rộng, không phải luồng chính thiết bị)

`learning.md` chưa có mục học chi tiết cho hợp đồng; nội dung đã làm nằm ở:

- `src/contracts_progress.py` — phân tích khám phá chỉ đọc 113 file/77.226 dòng Bronze hợp đồng: chọn bản ghi mới nhất theo contractCode (fallback idNo/id/vị trí nguồn), phân loại tiến độ theo hiệu ngày lịch Việt Nam, xuất CSV chi tiết. **Không phải Contracts Silver.** Bằng chứng: `reports/contracts_progress/README.md`, `docs/progress.md` (20/10).
- `src/contracts_equipment_coverage.py` — phủ nhà đầu tư thiết bị trong hợp đồng: 735/1.890 mã `maCdt` có ít nhất một hợp đồng (38,8889%); khớp chặt kèm TBMT 345/1.890 (18,2540%). Khớp chỉ chứng minh cùng nhà đầu tư/TBMT, không chứng minh join hợp đồng duy nhất. Bằng chứng: `reports/contracts_equipment_coverage/README.md`.
- Điểm chưa xác minh: ý nghĩa mã `contractStatus`/`contractQualityPer` chưa đối chiếu tài liệu chính thức; 197 nhóm contractCode có nhiều `idNo`.

Câu hỏi hội đồng: (1) "98,48% đúng hạn có ý nghĩa gì?" — đó là tỷ lệ "đúng hạn hoặc sớm" trên mẫu số 76.204 cặp ngày hợp lệ của bản ghi chọn mới nhất; vẫn còn 1.155 hợp đồng trễ (bản ghi chọn; 1.165 theo toàn bộ dòng), trung bình 40,5 ngày. **Cảnh báo**: có 444 bản ghi có ngày thực tế trước ngày ký và 371 bản ghi có ngày kế hoạch trước ngày ký; các bản ghi này vẫn nằm trong tổng. Tỷ lệ này tính **theo dữ liệu công bố**, chưa phải kết luận về chất lượng nhà cung cấp (nghĩa mã trạng thái chưa xác minh, hợp đồng có thể có nhiều `idNo`). (2) "Vì sao không coi một dòng = một hợp đồng?" — có version/updatedDate; phải chọn bản ghi mới nhất trước khi đếm. (3) "38,89% khớp nghĩa là 61% không có hợp đồng?" — không; chỉ nghĩa là không tìm thấy trong dataset hiện tại.

---

## Trạng thái xác minh của tài liệu này

- Cập nhật 31/10: mục 0, 2.1, 2.2, 2.3 chỉnh theo đợt áp quy tắc (số liệu run `20261031_112520_812384`, bảng số tổng hợp ở `docs/report_facts.md`). Cập nhật 26/10: mục 0, 1, 2.3, 3, 4 được chỉnh theo hiện trạng; số liệu định danh từ run `20261026_001547_109203`; quy tắc định danh viện dẫn `docs/data_rules.md`.
- Mục 1: mọi khẳng định kỹ thuật đọc trực tiếp từ `src/equipments_crawl.py`, `src/contracts_crawl.py`, `src/investors_crawl.py`, `config/payload_template.json`, checkpoint, log 18/10; số liệu 183 file kiểm tra bằng `find` 23/10; số liệu donGia: đo lại 26/10 bằng `reports/bronze_price_fields/` (khớp số chủ dự án 23/10); quan sát `nhanHieu`/`cauHinh`/mảng là **quan sát từ mẫu**.
- Mục 2.1/2.2: số liệu từ log Silver 18/10 22:11 (units không đổi ở run 26/10; origins cập nhật trong `docs/data_rules.md`); hành vi từ code + test; divergence đã đối chiếu 20/10 (`reports/origin_divergence/`).
- Mục 2.3: số liệu từ đo v1.5 (`reports/identity_profile/summary.json`) và run 26/10 (`reports/silver_identity_integration/reconcile.json`); hành vi từ `tests/test_identity_rules.py` và `tests/test_silver_identity.py`; toàn suite 82 test OK (26/10).
- Mục 3: chỉ kế hoạch, không có code.
- Mục 4: từ báo cáo 20/10 (`reports/contracts_progress/`).
- Các ví dụ "tự tạo" được ghi rõ trong từng mục; ví dụ kẹp rốn KR/TNT là dữ liệu thật từ `sample_kr_tnt_66300.csv` (lần đo 23/10).
