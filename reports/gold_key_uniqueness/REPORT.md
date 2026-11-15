# Sự cố gold_load đầy đủ: `comparison_key` có `base_unit` không duy nhất (15/11/2026)

Silver run hiện hành `20261115_175506_981847` (chạy trên Windows). Chẩn đoán chỉ đọc, DuckDB 1GB, 1 luồng; không sửa src/config/dữ liệu. Mã: `diagnose.py`, `diagnose2.py`, `diagnose3.py`; đầu ra: `diagnose_1_output.txt`, `diagnose_2_output.txt`, `diagnose_3_output.txt`.

## Kết luận chẩn đoán
Giả thuyết của chủ dự án đúng, và đúng 100%.

| số đo | giá trị |
|---|---|
| key (identified) | 206.205 |
| key vi phạm (hơn 1 `base_unit`) | **1.754** (51.427 dòng) |
| key có hơn 1 `manufacturer_key` / `model_loose` / `unit_compare` | 0 / 0 / 0 |
| key có hơn 1 `base_unit` (và `unit_standard`) | 1.754 (và 1.754) |
| key có hơn 1 `base_factor` | 0 |
| dòng identified bị bước A đổi `unit_compare` (so với Silver trước A, bản sao 31/10) | 10.500 |
| key vi phạm có ≥1 dòng bị A đổi | 1.754 / 1.754 |
| key có dòng bị A đổi nhưng không vi phạm | 0 |
| **vi phạm KHÔNG liên quan A** | **0** |
| dòng bị A đổi mà `base_unit` ≠ `unit_compare` trước A | 0 (cả 10.500 dòng mang đơn vị cũ) |
| dòng bị A đổi thuộc `package_parsed` | 0 (đều `accepted` 10.384 hoặc `mapped` 116; `base_factor` = 1; `diagnose_4_output.txt`) |
| dòng đổi `unit_standard`/`base_unit`/`base_factor`/`identity_tier` so với trước A | 0 |

Ví dụ thật: `3m|1294|ống` có 36 dòng `ống`/`ống` và 2 dòng `unit_compare` = `ống` nhưng `base_unit` = `cái`; `abbott|1267305|cái` có 47 dòng `cái` và 11 dòng `base_unit` = `bộ`.

## `base_unit` tính ở đâu
- Ở **Silver**: `equipments_silver.transform_equipment` (dòng ~457) gọi `units.base_unit_fields(unit_standard, unit_status, package_content_amount, package_content_unit)`. Dòng đơn: `base_unit = unit_standard`, `base_factor = 1`. Đóng gói: `base_unit` = đơn vị chứa, hệ số = số lượng chứa. D7 trong code: `lít` → `ml`, `kg` → `g` (nhân 1000); tài liệu (`docs/data_rules.md` mục Giá quy đổi) đã ghi đúng chiều này; không đụng đến.
- Hàm chạy từng dòng, trước `apply_unit_equivalence` (hậu xử lý sau khi ghi mọi chunk, chỉ ghi lại `unit_compare` và `comparison_key`).
- `gold_load.py` **không tính lại**: `build_products` lấy `any_value(base_unit)` và kiểm `count(distinct coalesce(base_unit,''))` = 1 cho mỗi `comparison_key`.
- `unit_standard` cũng giữ đơn vị cũ nhưng `gold_load.py` không đọc cột này nên không làm Gold dừng.

## Vì sao `--sample 24` không bắt được
24 file đầu (`2023-01-01` → `2023-06-30`) có **0 dòng identified** (nguồn chỉ có hãng từ 2024-10), nên `dim_san_pham` rỗng và kiểm tra duy nhất không có dữ liệu để kiểm. Kiểm tra trên 24 file đầu: 0 key vi phạm; trên toàn Silver: 1.754.

## Tái lập Windows = sandbox
Run Windows `20261115_175506_981847`: 1.001.706 dòng, identified 642.858, 206.205 key, 46,08% dòng ở key ≥10 (296.235 dòng; 11.199 key), 289 key ≥100, `manufacturer_key` accepted 19.756, 30.624 dòng identified có `model_mo_ta` (`metrics_windows_run.json`) — khớp từng số với run sandbox `20261115_145502_505214`. So với bản sao Silver sandbox trước đổi đại diện: đúng 27 cặp nhãn hãng đổi, 22.078 dòng (khớp `reports/identity_fix_sim/v5_rep/silver_label_changes.csv`), 0 dòng khác `unit_compare`/`model_loose`/`identity_tier`. Giới hạn: run sandbox `145502` đã bị ghi đè nên không so từng dòng với nó.

## Vì sao dừng, chưa sửa
Cách sửa đúng nằm ở Silver (`apply_unit_equivalence`) và cần chạy lại Silver; theo yêu cầu thì dừng và báo phương án.

## Phương án và đánh đổi
1. **(Khuyến nghị) Sửa bước hậu xử lý A của Silver rồi chạy lại Silver.** `apply_unit_equivalence` ghi thêm `base_unit` = `unit_compare` mới cho đúng các dòng nó đổi. An toàn vì A chỉ chạm dòng đơn vị đếm `accepted`/`mapped` có `base_factor` = 1; thêm assert (dòng bị đổi phải có `base_factor` = 1 và `base_unit` = `unit_compare` cũ, không thì dừng). Không đụng D7 (`lít`→`ml`, `kg`→`g`, hộp→đơn vị chứa) và không đổi `price_per_base_unit`. Số key, % dòng ở key ≥10, key ≥100 không đổi (206.205 / 46,08% / 289). Dự đoán `base_key` phân biệt 206.149 → **204.284**; key vi phạm 1.754 → 0 (dự đoán, `diagnose_3_output.txt`). Đánh đổi: phải chạy lại Silver (~7,5 phút trong sandbox, chạy lại cả ở Windows), run id mới, cập nhật mọi tài liệu ghi run id; `unit_standard` vẫn là đơn vị gốc của nguồn (có thể bảo lưu là đơn vị chuẩn nguồn, ghi rõ).
2. **Sửa trong `gold_load.py`, không chạy lại Silver**: suy ngược các dòng A (đơn vị đếm khác `base_unit`, `base_factor` = 1, không `package_parsed`) rồi đặt `base_unit` = `unit_compare`. Đánh đổi: Silver vẫn sai cho mọi nơi đọc Silver khác (báo cáo, Power BI nếu đọc Silver), logic A bị lặp ở hai nơi, nếu A đổi luật thì suy ngược lệch âm thầm. Không khuyến nghị.
3. **Vá trực tiếp Parquet Silver một lần + sửa mã như phương án 1**: nhanh (vài phút, không cần đọc Bronze), nhưng `transform_run_id` giữ nguyên trong khi nội dung đã đổi nên mất truy vết, và phải sửa dữ liệu Silver đã đóng. Không khuyến nghị.
4. **Nới kiểm tra, bỏ `base_unit` khỏi điều kiện duy nhất**: Gold nạp được ngay nhưng `any_value(base_unit)` chọn tùy ý trong 1.754 key, `base_key` sai, so giá theo đơn vị gốc có thể lệch. Không nên.

## Việc chưa làm (chờ chọn phương án)
- Kiểm tra tính duy nhất luôn chạy trên toàn Silver kể cả `--sample` (cùng các kiểm tra gộp rẻ: `comparison_key` = `manufacturer_key|model_loose|unit_compare`, `base_unit` không rỗng ở dòng identified, mỗi `comparison_key` một `base_unit`) và test cho nó. Kiểm tra này độc lập với phương án sửa; trên Silver hiện tại nó sẽ dừng với 1.754 key, đúng như mong muốn.
- Chạy `gold_load.py --sample 24`, toàn bộ test, báo key vi phạm trước/sau và số `base_key` thật.

## Kết quả áp dụng phương án 1 (Phú Thanh chọn, 15/11)

Mã: `apply_unit_equivalence` ghi `base_unit` = `unit_compare` mới qua `identity_fixes.rebase_unit_after_equivalence` (dừng nếu `base_factor` ≠ 1 hoặc `base_unit` ≠ đơn vị cũ). Silver chạy lại trong sandbox: run `20261115_184419_043679` (465,5 s, RAM đỉnh 1.217 MB). Đối chiếu với bản sao Silver Windows trước sửa (`data/silver_backup_20261115_175506_981847_pre_base_unit/`), `verify_after_fix_output.txt`:

| bất biến | kỳ vọng | thực tế |
|---|---|---|
| dòng Silver | 1.001.706 | 1.001.706 |
| identified | 642.858 | 642.858 |
| `comparison_key` | 206.205 | 206.205 |
| % dòng identified ở key ≥10 | 46,08% | 46,08% |
| key ≥100 | 289 | 289 |
| key vi phạm (hơn 1 `base_unit`...) | 0 | **0** (trước: 1.754) |
| `base_key` phân biệt | 204.284 (dự đoán) | **204.284** (trước: 206.149) |
| dòng đổi `base_unit` | 10.500 | 10.500 (cùng dòng bị A đổi `unit_compare`) |
| dòng đổi cột khác (`comparison_key`, `unit_compare`, `unit_standard`, `base_factor`, `price_per_base_unit`, `manufacturer_key`, nhóm hàng, `model_mo_ta`) | 0 | 0 |

Hai chốt chặn thêm trong `gold_load.py`: `--sample N` lấy N file trải đều theo thời gian (gồm file đầu và file gần nhất; `--sample 24` mới: 117.100 dòng, 80.287 identified); `silver_invariant_checks` luôn chạy trên toàn bộ Silver kể cả `--sample` (9/9 đạt). `--sample 24` 18/18; 237 test OK.

## Kết quả nạp Gold đầy đủ trên Windows (15/11)

Chủ dự án chạy `gold_load.py --memory-limit 4GB --threads 4` trên Silver run `20261115_184419_043679`: `reconcile_20261115_191641.json` status `passed_swapped`, 18/18 điều kiện, bất biến Silver 9/9, 1.001.706 dòng fact, `dim_san_pham` 206.206, 83 s, RAM đỉnh 1.028,6 MB. Sandbox kiểm lại chỉ đọc (`verify_gold_readonly_output.txt`): 0 `comparison_key` có hai `base_unit`, 204.284 `base_key`. Lần chạy đầu 19:16:29 báo OutOfMemory sau 2 giây (`reconcile_20261115_191629.json`), chạy lại đạt; nguyên nhân chưa rõ.
