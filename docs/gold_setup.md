# Thiết lập PostgreSQL cho Gold (PostgreSQL 18.6 trên Windows)

Dự án chạy trên Windows; Docker chỉ dùng để cô lập Hermes (sandbox). Gold dùng **PostgreSQL 18.6 cài sẵn trên Windows** (cổng 5432, database `egp_gold`, user `egp`). Lập lịch dùng Windows Task Scheduler (làm sau). Phạm vi tài liệu này: tạo role/database, điền `.env`, kiểm tra kết nối, nối Power BI. **Gold đã nạp đầy đủ ngày 15/11/2026** (schema `gold` có 8 bảng chiều + `fact_trung_thau`, 1.001.706 dòng fact, từ Silver run `20261115_184419_043679`; kết quả ở mục "Kết quả nạp đầy đủ 15/11" bên dưới). Thiết kế: [`gold_design.md`](gold_design.md); quyết định: bảng "Quyết định đã chốt" trong `project_context.md`.

Hai nơi chạy script, cùng một `.env`:

| Nơi chạy | PGHOST | Lệnh |
| --- | --- | --- |
| Windows (PowerShell, `.venv`) | `localhost` (trong `.env`) | `.\.venv\Scripts\python.exe reports\gold_prep\check_pg_connection.py` |
| Sandbox Hermes (Docker) | `host.docker.internal` (ghi đè bằng biến môi trường, **không sửa `.env`**) | `PGHOST=host.docker.internal .venv-docker/bin/python reports/gold_prep/check_pg_connection.py` |

## 1. Tạo role và database (bỏ qua nếu đã có)

`psql` không nằm trong PATH nên gọi bằng đường dẫn đầy đủ (PowerShell cần dấu `&` trước đường dẫn có ngoặc kép). Chạy trong thư mục bất kỳ; hỏi mật khẩu của role `postgres` (mật khẩu bạn đặt lúc cài PostgreSQL):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost
```

Trong dấu nhắc `postgres=#`:

```sql
CREATE ROLE egp LOGIN;
\password egp
CREATE DATABASE egp_gold OWNER egp ENCODING 'UTF8' TEMPLATE template0;
ALTER DATABASE egp_gold SET timezone = 'Asia/Ho_Chi_Minh';
\du egp
\l egp_gold
\q
```

- `\password egp` hỏi mật khẩu hai lần và không hiện ra màn hình, nên mật khẩu không nằm trong lịch sử lệnh. Dùng mật khẩu riêng cho `egp`, khác mật khẩu `postgres`.
- Báo `role "egp" already exists` / `database "egp_gold" already exists` là bình thường nếu đã tạo; chỉ cần `\du egp` và `\l egp_gold` hiện ra, cột Encoding của `egp_gold` là `UTF8`.
- Lỗi kiểu `encoding "UTF8" does not match locale "...1258"` khi tạo database *(chưa gặp, chưa kiểm)*: báo lại để chọn locale/collation phù hợp, đừng bỏ `ENCODING 'UTF8'`.
- Tùy chọn, chỉ cho cửa sổ PowerShell hiện tại (không đổi PATH hệ thống): `$env:Path += ";C:\Program Files\PostgreSQL\18\bin"` rồi gõ `psql` ngắn gọn.

## 2. Điền `.env`

```powershell
Copy-Item .env.example .env
notepad .env
```

Điền `PGPASSWORD` là mật khẩu của role `egp`; giữ `PGHOST=localhost`, `PGPORT=5432`, `PGDATABASE=egp_gold`, `PGUSER=egp`. Tên biến theo chuẩn libpq nên `psql`, DuckDB, psycopg đều hiểu. `.env` bị `.gitignore` chặn (`git check-ignore -v .env` phải in một dòng); không commit, không dán mật khẩu vào chat hay tài liệu.

## 3. Chạy script kiểm tra

Script nạp extension `postgres` của DuckDB, `ATTACH`, in `SELECT version()`, kiểm tra múi giờ (+7h) và bảng mã database (`UTF8`), tạo schema tạm `gold_test`, ghi 5 dòng `DECIMAL(38,15)` (lớn nhất, nhỏ nhất, cỡ 1,7e21, 1e-15, NULL) kèm chữ tiếng Việt, đọc lại so khớp tuyệt đối, rồi xóa `gold_test`. Chỉ đụng `gold_test`; không in mật khẩu.

**Trên Windows** (thư mục gốc repo, môi trường `.venv` đã cài `requirements.txt`, gồm `duckdb==2.0.0`; lần đầu `INSTALL postgres` cần Internet):

```powershell
.venv\Scripts\python.exe reports\gold_prep\check_pg_connection.py
```

**Trong sandbox Hermes:**

```bash
cd /project && PGHOST=host.docker.internal .venv-docker/bin/python reports/gold_prep/check_pg_connection.py
```

Đạt khi dòng cuối là `KẾT QUẢ: THÀNH CÔNG` (mã thoát 0). Múi giờ chỉ cần lệch UTC +7h: Windows có thể ghi tên `Asia/Bangkok` (cùng độ lệch) thay vì `Asia/Ho_Chi_Minh`; nếu muốn tên Việt Nam thì chạy lại lệnh `ALTER DATABASE` ở mục 1 rồi mở kết nối mới. Mỗi dòng `[LỖI]` nêu bước hỏng; xem mục 5.

## 3b. Dựng bảng chiều và fact Gold (`src/gold_load.py`)

Đọc Silver (`data/silver/equipments/`, **mọi** file phải chỉ có đúng run `--silver-run`; không truyền `--silver-run` thì tự lấy run duy nhất trong Silver — hiện là `20261115_184419_043679` — và dừng nếu có nhiều hơn một run; truyền `--silver-run ID` thì Silver phải chỉ có đúng run đó, sai thì dừng), dựng 8 bảng chiều + `fact_trung_thau` trong schema `gold_staging` (DDL: `sql/gold/01_schema.sql`), đối chiếu, rồi **chỉ khi đạt hết** mới xóa `gold` cũ và đổi tên `gold_staging` thành `gold` trong một giao dịch. Không đạt thì dừng, `gold` cũ giữ nguyên và `gold_staging` được giữ lại để xem. Dùng đúng `.env` ở mục 2. Không chạy crawler hay Silver. Cột `price_flag` để NULL (Tầng 3 làm sau).

### Lệnh chạy đầy đủ (chủ dự án, trên Windows)

**Lượt đầy đủ đang TẠM HOÃN** (từ 11/11): sau buổi báo cáo, giảng viên nhận xét sản phẩm so sánh được có quá ít lần trùng, nên `comparison_key` có thể phải chỉnh trước khi nạp Gold thật. Chờ kết quả chẩn đoán `reports/key_fragmentation/REPORT.md`; trong thời gian này chỉ chạy `--sample N` (chỉ dựng `gold_staging`). Khi nào chạy đầy đủ:

Trước khi chạy: **tắt Docker Desktop và Power BI** (máy 14 GB RAM; PostgreSQL vẫn chạy). Bảng ánh xạ tỉnh hiện không còn mã để trống (mã `411` đã ghi đè có duyệt, xem "Bảng ánh xạ tỉnh" bên dưới).

```powershell
cd <thư mục gốc repo>
.\.venv\Scripts\python.exe src\gold_load.py --memory-limit 4GB --threads 4
```

Mặc định của script là cấu hình an toàn cho sandbox (`1GB`, 2 luồng, lô fact 20 file Parquet), nên lượt đầy đủ trên Windows cần nêu `--memory-limit 4GB --threads 4` như trên. Có thể đặt bằng biến môi trường thay cho tham số (tham số thắng nếu cả hai cùng có):

```powershell
# chỉ cho cửa sổ PowerShell hiện tại
$env:GOLD_MEMORY_LIMIT = "4GB"; $env:GOLD_THREADS = "4"; $env:GOLD_BATCH_FILES = "20"
.\.venv\Scripts\python.exe src\gold_load.py
```

- `memory_limit` chỉ giới hạn DuckDB; PostgreSQL có RAM riêng. Vượt giới hạn thì DuckDB tràn ra đĩa (thư mục tạm, tự xóa khi xong) nên chậm hơn chứ không hết bộ nhớ. Nếu máy vẫn bị nghẽn: `--memory-limit 2GB --threads 2 --batch-files 10`.
- Silver **không** được nạp vào RAM Python: bảng chiều dựng bằng truy vấn gộp trực tiếp trên Parquet; fact nạp theo từng lô `--batch-files` file Parquet (khoảng 110.000 dòng/lô với mặc định 20).
- Cuối mỗi bước script in thời gian và **RAM đỉnh** của tiến trình (MB); cả hai được lưu trong file reconcile. Trên Windows, RAM đỉnh lấy từ `PeakWorkingSetSize`; đã chạy thật trên Windows 29/11 và cho số (1.354,0 MB và 1.360,8 MB, `peak_rss_mb` trong `reconcile_20261129_210958.json`, `reconcile_20261129_213709.json`); không đo được thì in `?`.
- **Thời gian đo thật trên Windows (29/11, `--memory-limit 4GB --threads 4`, 1.030.452 và 1.031.433 dòng, có Tầng 3 và loại hàng)**: bước `gold` của `run_pipeline.py` mất 295 s và 298 s (log `logs\pipeline_20261129_210512.log`, `pipeline_20261129_212345.log`); dựng 8 bảng chiều trong DuckDB khoảng 82 s (`timings` trong file reconcile). Số cũ "2–5 phút" ở đây là ngoại suy trước khi có Tầng 3, nay thay bằng số đo.

### Cách đọc file đối chiếu

Mỗi lượt ghi `reports/gold_load/reconcile_<yyyymmdd_hhmmss>.json` (giờ Việt Nam; bản chạy thử có hậu tố `_sample`). Exit code `0` = đạt, `1` = không đạt hoặc lỗi. Các khóa chính:

| Khóa | Ý nghĩa |
| --- | --- |
| `status` | `passed_swapped` (đạt, đã thay `gold`); `reconcile_failed` (có điều kiện không đạt, `gold` cũ giữ nguyên); `reconcile_passed_not_swapped` (đạt nhưng chạy `--no-swap`); `stopped`/`error` (dừng vì lỗi, xem `error`); `sample_reconcile_passed`/`sample_reconcile_failed` (chạy thử) |
| `swapped` | `true` chỉ khi `gold` đã được thay |
| `checks[]` | từng điều kiện: `name`, `expected`, `actual`, `ok` (`false` là điều kiện hỏng); `failed_checks` liệt kê tên các điều kiện hỏng |
| `info.rows_per_dimension` | số dòng mỗi bảng chiều (đã tính dòng khóa -1) |
| `info.fact_rows_with_key_minus_one` | số dòng fact trỏ tới khóa -1 theo từng chiều (dòng chưa định danh, thiếu địa điểm…) |
| `info.locations` | mã tỉnh chưa ánh xạ (`unmapped_codes_rows`), số dòng thiếu địa điểm, số dòng `nhieu_tinh` |
| `timings[]` | thời gian (giây) và RAM đỉnh tích lũy của từng bước; `batch_log` số dòng từng lô fact; `peak_rss_mb` RAM đỉnh cả lượt |
| `silver_rows`, `silver_files_read`, `mode` | Silver đã đọc (`full` hoặc `sample_N_files`) |

Điều kiện đối chiếu (chế độ đầy đủ): số dòng fact = số dòng Silver (và = 1.001.706 của run đã đóng); mỗi `source_id` đúng một lần; tổng `so_luong`, `don_gia` khớp Silver chính xác (so bằng Decimal); không có khóa ngoại NULL; `dim_san_pham` = số `comparison_key` identified (206.205 ở run `20261115_184419_043679`); `dim_don_vi_mua`, `dim_hang`, `dim_nha_thau` khớp số khóa phân biệt trong Silver; mọi mã tỉnh trong Silver ánh xạ được (dòng thiếu địa điểm → khóa -1); số dòng `nhieu_tinh` và `gia_tri_uoc_tinh` khớp tính từ Silver. **Tầng 3 (từ 15/11, chạy trước đối chiếu)**: không còn `price_flag` NULL; tổng các loại cờ = số dòng fact; số dòng từng cờ khớp tính độc lập trong DuckDB từ Silver; `v_tra_cuu_gia` một dòng mỗi sản phẩm; `is_generic_model` khớp tính lại. Chế độ mẫu hiện có 22 điều kiện (đạt 22/22 trên `--sample 24`); cờ giá trong mẫu chỉ tính trên các file đã đọc nên nhóm nhỏ, nhiều `no_group`.

**Tầng 3 và demo**: `sql/gold/02_tang3.sql` (trung vị, `price_flag`: none, price_outlier, suspected_total, no_group, not_evaluated; view `v_tra_cuu_gia`) do `gold_load.py` chạy. Sau lượt nạp đầy đủ trên Windows chạy `.\\.venv\\Scripts\\python.exe reports\\tang3\\demo_tra_gia.py` (chỉ đọc; tùy chọn `--schema`, `--out`) để in và ghi `reports/tang3/demo_tra_gia.md` (đã chạy trên `gold` 15/11). `nhom_phan_tan` chưa làm.

**Loại hàng, tên hiển thị, nhóm nước sản xuất (23/11)**: `gold_load.py` đọc thêm `config/loai_hang_rules.csv`, `loai_hang_truc.csv`, `loai_hang_phu_kien.csv`, `origin_regions.csv`, `manufacturer_display_overrides.csv` và chạy `sql/gold/03_loai_hang.sql` sau Tầng 3. Thiếu một `origin_standard` trong `origin_regions.csv` (đổi 23/11, v3) KHÔNG còn dừng lượt nạp: nhóm `Chưa phân nhóm`, ghi `reports/gold_load/origin_regions_missing.csv` (`--sample`: `origin_regions_missing_sample.csv`) và cảnh báo trong `reconcile.warnings` (số giá trị, số dòng); thêm dòng vào config rồi nạp lại để có vùng đúng. Reconcile có thêm 11 điều kiện (mỗi sản phẩm một loại hàng, mỗi dòng thống kê một đơn vị gốc, `nhom_nuoc_sx` không NULL...). Dựng tên hiển thị thêm một truy vấn gộp trên Silver; ước lượng thêm vài phút ở lượt đầy đủ.

**View cho Power BI (29/11)**: `gold_load.py` chạy thêm `sql/gold/05_powerbi.sql` sau loại hàng (view `v_fact_trung_thau_pbi`, năm cột `numeric(38,15)` → `double precision`); reconcile có thêm khóa `powerbi.dong_v_fact_trung_thau_pbi`. `v_tra_cuu_gia.gia_min_sach/gia_max_sach` cũng là `double precision`.

**Bảng ánh xạ tỉnh**: `config/reference/tinh_cu_moi.csv` do `reports/gold_prep/build_tinh_cu_moi.py` sinh (căn cứ NQ 202/2025/QH15 và danh sách ghi đè có duyệt `DUYET_GHI_DE`; hiện có một ghi đè: mã `411` -> "Thành phố Huế", NQ 175/2024/QH15, chủ dự án duyệt 9/11). Không còn mã để trống. Đừng sửa tay file CSV (sinh lại sẽ mất): quyết định mới thêm vào `DUYET_GHI_DE` rồi chạy lại script. Mã nào để trống thì điều kiện "mọi mã tỉnh ánh xạ được" không đạt và lượt đầy đủ không đổi tên sang `gold`; danh sách mã trống nằm ở `reports/gold_prep/tinh_chua_xac_dinh.md`.

### Chạy thử trong sandbox Hermes (chỉ một phần dữ liệu)

```bash
cd /project && PGHOST=host.docker.internal .venv-docker/bin/python src/gold_load.py --sample 5
```

`--sample N` (đổi 15/11) chỉ đọc N file Parquet **trải đều theo thời gian**, gồm file đầu và file gần nhất (N = 1: file gần nhất; thứ tự chunk đọc từ ngày trong tên file, không theo tên thư mục), in danh sách file được chọn và số dòng `identified` trong mẫu (cảnh báo nếu bằng 0), đối chiếu với đúng phần đã đọc, **chỉ dựng `gold_staging`, không bao giờ đổi tên sang `gold`**. Lý do đổi: N file đầu (đến 2023-06-30) không có dòng `identified` nào vì nguồn chỉ có hãng từ 2024-10, nên `--sample 24` cũ không bắt được lỗi `base_unit` 15/11. `--sample 24` mới: 80.287 dòng identified trong 117.100 dòng. **Kiểm tra bất biến Silver luôn chạy trên TOÀN BỘ file, kể cả `--sample`** (truy vấn gộp: mỗi `comparison_key` đúng 1 hãng/`model_loose`/`unit_compare`/`base_unit`; `comparison_key` = hãng|model|đơn vị; dòng không identified không có key; identified có `base_unit` và `base_factor` > 0; `source_id` không trùng), sai thì dừng trước khi dựng bảng. Mỗi lượt `--sample` xóa và dựng lại `gold_staging`. Không chạy chế độ đầy đủ trong sandbox.

### Kết quả nạp đầy đủ 15/11

Chủ dự án chạy `gold_load.py --memory-limit 4GB --threads 4` trên Windows (không truyền `--silver-run`; tự lấy run `20261115_184419_043679`): `reports/gold_load/reconcile_20261115_191641.json` status `passed_swapped`, **18/18 điều kiện đạt**, bất biến Silver 9/9, 83 giây, RAM đỉnh 1.028,6 MB (DuckDB lúc cuối 79,8 MB). Số dòng: `fact_trung_thau` 1.001.706; `dim_san_pham` 206.206; `dim_hang` 19.757; `dim_nha_thau` 2.712; `dim_don_vi_mua` 1.891; `dim_thoi_gian` 1.357; `dim_tinh` 37; `dim_xuat_xu` 78; `dim_nhom_hang` 21. Sandbox kiểm lại chỉ đọc (ATTACH READ_ONLY): schema `gold` tồn tại, `gold_staging` không còn, số dòng và tổng khớp Silver (`reports/gold_key_uniqueness/verify_gold_readonly_output.txt`). `price_flag` còn NULL (Tầng 3 chưa làm). Lần chạy đầu 19:16:29 báo `OutOfMemoryException` sau 2 giây (nguyên nhân chưa xác định); chạy lại đạt. Không có trạng thái "tạm hoãn" nào còn hiệu lực.

**Lượt nạp đầy đủ thứ hai (15/11, 22:19, có Tầng 3; thay bản `gold` của lượt 19:16)**: `reports/gold_load/reconcile_20261115_221959.json` `passed_swapped`, **22/22 điều kiện** (có 5 điều kiện cờ giá), 152,6 s (Tầng 3 68,3 s), RAM đỉnh 1.015,3 MB. Số dòng các bảng chiều và fact không đổi so với lượt đầu (fact 1.001.706; `dim_san_pham` 206.206; `v_tra_cuu_gia` 206.205). Cờ giá: none 450.805, price_outlier 765, suspected_total 70, no_group 190.424, not_evaluated 359.642.


### Test

`PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_gold_load -v` (Windows: `$env:PYTHONPATH = "src"` rồi `.\.venv\Scripts\python.exe -m unittest tests.test_gold_load -v`). Toàn bộ test: `... -m unittest discover -s tests`.

## 3c. Chạy định kỳ: `run_pipeline.py` + Windows Task Scheduler (D8, D9; viết 29/11, **đã chạy thật trên Windows 29/11**: hai lượt do chủ dự án chạy; **chưa có lượt nào do lịch tự kích hoạt**)

Thiết kế đã duyệt 8/11 ở `docs/gold_design.md` mục "Vận hành định kỳ". Hermes không tạo task trên Windows; chủ dự án tự chạy các lệnh dưới đây.

**Chuỗi**: `src/run_pipeline.py` chạy lần lượt crawl (`equipments_crawl.py`) → Silver dựng lại toàn bộ (`equipments_silver.py`) → Gold (`gold_load.py`: nạp `gold_staging`, đối chiếu, đổi tên trong một giao dịch) → ghi `etl.etl_run_log`. Mỗi bước là một tiến trình riêng cùng trình thông dịch; bước nào trả mã khác 0 thì dừng ngay, các bước sau không chạy, Gold cũ vẫn phục vụ. Power BI làm mới bằng tay (D10).

```powershell
.\scripts\run_pipeline.ps1 [--skip-crawl] [--only crawl|silver|gold] [--dry-run] [--memory-limit 4GB] [--threads 4]
```

- `--dry-run` chỉ in các lệnh sẽ chạy (không khóa, không log, không kết nối PostgreSQL).
- `--memory-limit`, `--threads` chỉ truyền cho `gold_load.py`.
- **Mã thoát**: 0 = thành công; bước lỗi = mã thoát của bước đó (log ghi tên bước); 3 = có lượt khác đang chạy; 2 = tham số sai. Task Scheduler hiện giá trị này ở cột "Last Run Result".
- **Log**: `logs\pipeline_<yyyymmdd_hhmmss>.log` (UTF-8; ghi cả đầu ra của từng bước). Tiến trình con chạy với `PYTHONUTF8=1` vì khi chuyển hướng ra file Windows mặc định dùng cp1252 và sẽ lỗi với tiếng Việt.
- **Khóa**: `data\pipeline.lock` (PID và giờ bắt đầu). Còn hạn (dưới 12 giờ): lượt mới bị từ chối, mã 3. Cũ hơn 12 giờ: log ghi `KHÓA CHẾT ...` rồi gỡ khóa và chạy tiếp. Máy tắt đột ngột giữa lượt thì khóa còn lại; chắc chắn không có lượt nào đang chạy thì xóa tay file này.
- **Nhật ký**: `etl.etl_run_log` (schema `etl` riêng, không nằm trong `gold` vì `gold` bị thay mỗi lượt; DDL `sql/gold/04_etl_run_log.sql`, tự tạo). Cột: `run_id`, `started_at`, `finished_at`, `status` (`running` | `success` | `failed`), `failed_step`, `crawl_rows`, `silver_rows`, `gold_fact_rows`, `latest_data_date`. Dòng `running` mà không có tiến trình nào chạy = lượt bị ngắt. Không ghi được nhật ký (PostgreSQL tắt) chỉ cảnh báo trong file log, không đổi mã thoát.

```sql
SELECT run_id, started_at, finished_at, status, failed_step, silver_rows, gold_fact_rows, latest_data_date
FROM etl.etl_run_log ORDER BY started_at DESC LIMIT 10;
```

### Đăng ký lịch hằng tuần (Chủ nhật 02:17)

Dùng **`Register-ScheduledTask`**, không dùng `schtasks` (quyết định 29/11). Lý do: Windows PowerShell 5.1 làm rơi dấu nháy kép khi truyền tham số cho chương trình ngoài, nên đường dẫn repo có dấu cách bị cắt; `schtasks /Create /TR` báo lỗi `Invalid argument/option - 'TaiLieuHocTap\Đ...'`. Chạy trong **PowerShell**, tại gốc repo (khối lệnh chủ dự án đã chạy thành công 29/11):

```powershell
$repo = (Get-Location).Path
$ps1  = Join-Path $repo 'scripts\run_pipeline.ps1'
$action   = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -ExecutionPolicy Bypass -File "{0}" --memory-limit 4GB --threads 4' -f $ps1) -WorkingDirectory $repo
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 2:17am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)
Register-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline' -Action $action -Trigger $trigger -Settings $settings -Force
```

- `-StartWhenAvailable`: lỡ lịch (máy tắt lúc 02:17) thì chạy bù khi máy bật lại. `-MultipleInstances IgnoreNew`: đang chạy thì bỏ lượt mới. `-ExecutionTimeLimit 3h`: một lượt đầy đủ đo được khoảng 18 phút (21:23:45 → 21:42:06 ngày 29/11), nên 3 giờ là dư.
- **Hạn chế**: task chỉ chạy khi người dùng đang đăng nhập (không đặt `-Principal`/mật khẩu, nên là chế độ "Run only when user is logged on"). Đăng xuất hoặc tắt máy thì không chạy. Lúc 02:17 mà máy tắt, task chạy bù khi bật máy (và đăng nhập). Chưa kiểm hành vi khi khóa màn hình hay ngủ máy.
- Điều kiện để lượt chạy được: máy bật, dịch vụ PostgreSQL chạy (cổng 5432), `.env` đủ `PG*`, có mạng (crawl; DuckDB tải extension `postgres` lần đầu). Docker Desktop và Power BI không cần, nên tắt để đỡ RAM.
- Đường dẫn trong `config\equipments_checkpoint.json` là đường dẫn gốc repo trên Windows; crawler so đường dẫn này với đường dẫn thật và dừng nếu repo bị chuyển chỗ.

### Xem lịch sử, chạy thử, tắt

```powershell
Get-ScheduledTaskInfo -TaskPath '\EGP\' -TaskName 'run_pipeline'      # LastRunTime, LastTaskResult, NextRunTime
Start-ScheduledTask   -TaskPath '\EGP\' -TaskName 'run_pipeline'      # chạy thử ngay (lần này có crawl, khoảng 18 phút)
Disable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'      # tắt lịch (bật lại: Enable-ScheduledTask)
Unregister-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline' -Confirm:$false   # xóa task
```

`LastTaskResult`: 0 = đạt; 3 = có lượt khác đang chạy; số khác = mã thoát của bước lỗi (xem log); 267009 (0x41301) = đang chạy; 267011 (0x41303) = chưa từng chạy. Hai mã sau là mã chuẩn của Task Scheduler, tôi ghi theo hiểu biết, chưa gặp trong dự án. Task Scheduler (giao diện) → chọn task → tab **History** (bật bằng "Enable All Tasks History" ở khung Actions). Chi tiết từng lượt: `logs\pipeline_*.log` và `etl.etl_run_log`.

### Đóng băng dữ liệu (19/12/2026): tắt lịch

Từ 19/12/2026 dữ liệu không cập nhật nữa; bản kê và mã băm ở [`docs/dong_bang_1912.md`](dong_bang_1912.md). Lịch tuần phải tắt, nếu không lượt Chủ nhật 02:17 sẽ crawl và nạp lại Gold:

```powershell
Disable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'
Get-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline' | Select-Object TaskName, State   # phải là Disabled
```

Bật lại (chỉ khi cố ý mở đóng băng, sau đó dựng lại bản kê): `Enable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'`. Tắt lịch không xóa task; `Get-ScheduledTaskInfo` vẫn cho `LastRunTime` 13/12/2026 02:17.

### Hai lượt chạy thật 29/11 (Windows, chủ dự án chạy)

| Lượt | Lệnh | Thời gian | Kết quả |
| --- | --- | --- | --- |
| `20261129_210512` | `--skip-crawl` | 21:05:12 → 21:14:52; silver 283 s, gold 295 s | Silver 187 file, 1.030.452 dòng; reconcile `20261129_210958` `passed_swapped` 34/34; `compare_silver.py` với run mốc `20261123_231420_184449`: KHỚP HẾT (chủ dự án báo; không có file kết quả lưu trong repo) |
| `20261129_212345` | đủ crawl, silver, gold | 21:23:45 → 21:42:06; crawl 494 s, silver 307 s, gold 298 s | Crawl: tổng 1.031.433 dòng, dữ liệu đến 28/11; Silver 188 file, 1.031.433 dòng; reconcile `20261129_213709` `passed_swapped` 34/34 |

`etl.etl_run_log` có đủ hai dòng, `status = success` (đọc lại bằng SQL 29/11): `silver_rows` và `gold_fact_rows` khớp reconcile (1.030.452; 1.031.433), `latest_data_date` 22/11 và 28/11, `crawl_rows` rỗng ở lượt `--skip-crawl` (đúng thiết kế) và 1.031.433 ở lượt đủ.

### Còn lại cho chủ dự án

1. Giữ bản sao Silver mốc trước khi chạy `--skip-crawl` lần nữa nếu muốn so lại (`data\silver_ref_20261123_231420_184449`). Mỗi bản sao 325 MB.
2. Sáng thứ Hai 30/11 nạp lại Gold để có view Power BI: `.\scripts\run_pipeline.ps1 --only gold --memory-limit 4GB --threads 4`.
3. Chủ nhật 6/12 02:17 là lượt đầu do lịch tự chạy; sau đó kiểm `Get-ScheduledTaskInfo` và dòng mới của `etl.etl_run_log`.

## 4. Kết nối Power BI Desktop

1. **Home → Get data → More… → Database → PostgreSQL database → Connect**.
2. **Server**: `localhost:5432`. **Database**: `egp_gold`. **Data Connectivity mode**: Import (D10: làm mới bằng tay).
3. Tab **Database** (không phải Windows/Microsoft account): nhập user `egp` và mật khẩu → **Connect**.
4. Nếu hiện hộp thoại về mã hóa (không kết nối được bằng SSL): chọn **OK** để kết nối không mã hóa. Power BI và PostgreSQL cùng một máy nên lưu lượng không rời máy.
5. Chưa có bảng nào trong Navigator nếu Gold chưa nạp; đăng nhập được là đạt (cổng kiểm tra tuần 10).
6. **Nạp `gold.v_fact_trung_thau_pbi`, không nạp `gold.fact_trung_thau`** (29/11): bảng gốc có 3 dòng `gia_tri_uoc_tinh` vượt System.Decimal của Npgsql 4.0.17 trong Power BI Desktop (`reports/powerbi_check/REPORT.md`). View do `sql/gold/05_powerbi.sql` tạo trong `gold_staging` mỗi lượt nạp. Các bảng và cột cần dùng, quan hệ, DAX: `docs/powerbi_guide.md`.

## 5. Xử lý lỗi

Dòng *(chưa kiểm)* là điều chưa thử trên máy dự án.

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
| --- | --- | --- |
| `password authentication failed for user "egp"` | `PGPASSWORD` trong `.env` khác mật khẩu role | Đặt lại: psql đăng nhập `postgres`, chạy `\password egp`, rồi sửa `.env` cho khớp. Script không tự thử mật khẩu khác |
| `database "egp_gold" does not exist` | Chưa tạo database / sai `PGDATABASE` | Mục 1; kiểm `.env` |
| Power BI: yêu cầu kết nối không mã hóa / lỗi SSL | Server không bật SSL (thường là mặc định) *(chưa kiểm)* | Chấp nhận kết nối không mã hóa (mục 4, bước 4) |
| Power BI: "This connector requires one or more additional components to be installed" (Npgsql) | Thiếu thư viện Npgsql *(chưa kiểm)* | Cập nhật Power BI Desktop; nếu vẫn báo thì cài Npgsql 4.0.x (.msi) từ trang phát hành của dự án Npgsql, chọn **Npgsql GAC Installation**, khởi động lại Power BI |
| Power BI/script: connection refused, timeout | Dịch vụ PostgreSQL chưa chạy; cổng khác 5432 | PowerShell: `Get-Service *postgres*` (tên dịch vụ thường là `postgresql-x64-18`) rồi `Start-Service`; kiểm `port` trong `postgresql.conf`. Thử `127.0.0.1:5432` thay `localhost` (tránh IPv6) *(chưa kiểm)* |
| Console Windows hiện chữ vỡ | Bảng mã console | Script đã ép UTF-8; dùng Windows Terminal hoặc chạy `chcp 65001` trước |
| Sandbox không kết nối được | Xem mục 5.1 | — |

### 5.1. Sandbox Hermes không kết nối được tới PostgreSQL trên Windows

Chỉ làm khi script trong sandbox báo lỗi. **Đã kiểm 08/11: sandbox kết nối được ngay vào PostgreSQL 18.6 trên máy dự án mà không phải sửa `pg_hba.conf`**, nên thường bỏ qua mục này. Nguyên tắc: **chỉ mở cho dải mạng của Docker, đúng database và user này; không dùng `0.0.0.0/0`, không dùng `all`.**

**Trường hợp A — thông báo có `no pg_hba.conf entry for host "x.x.x.x", user "egp", database "egp_gold"`**: PostgreSQL thấy kết nối nhưng chưa có luật cho địa chỉ đó. `x.x.x.x` là địa chỉ nguồn thật mà PostgreSQL nhìn thấy.

1. Mở bằng quyền Administrator: `notepad "C:\Program Files\PostgreSQL\18\data\pg_hba.conf"`.
2. Thêm **một** dòng ở cuối, thay `x.x.x` bằng ba số đầu của địa chỉ trong thông báo lỗi (ví dụ lỗi báo `192.168.65.3` thì dải là `192.168.65.0/24`):

   ```
   # Sandbox Hermes (Docker Desktop) -> database Gold, chỉ user egp
   host    egp_gold    egp    x.x.x.0/24    scram-sha-256
   ```

3. Nạp lại cấu hình (không cần khởi động lại): trong psql đăng nhập `postgres` chạy `SELECT pg_reload_conf();`.
4. Chạy lại script trong sandbox. Địa chỉ nguồn có thể đổi sau khi Docker Desktop khởi động lại; nếu lại gặp lỗi tương tự với dải mới thì thêm dải đó, không mở rộng thành dải lớn.

**Trường hợp B — không có thông báo `pg_hba`, chỉ `Connection refused`/timeout** *(chưa kiểm)*: hai nguyên nhân khác nhau.

- `listen_addresses` trong `C:\Program Files\PostgreSQL\18\data\postgresql.conf` chỉ là `localhost` nên PostgreSQL không nhận kết nối từ ngoài máy. Đổi thành `listen_addresses = '*'` (nghe mọi giao diện) **chỉ khi** kèm hai lớp chặn: luật `pg_hba.conf` hẹp ở trên và luật tường lửa dưới đây; sau đó khởi động lại dịch vụ (`Restart-Service` với tên dịch vụ ở bảng trên; thay đổi `listen_addresses` cần khởi động lại, không chỉ reload).
- Tường lửa Windows chặn cổng 5432 từ Docker. Tạo luật chỉ cho dải Docker (PowerShell chạy bằng Administrator; thay dải theo địa chỉ nguồn quan sát được):

  ```powershell
  New-NetFirewallRule -DisplayName "PostgreSQL 5432 (Docker, egp_gold)" -Direction Inbound -Protocol TCP -LocalPort 5432 -RemoteAddress 192.168.65.0/24 -Action Allow
  ```

  Không tạo luật cho mọi địa chỉ.

Nếu vẫn không được, gửi nguyên văn thông báo lỗi (script đã che mật khẩu) để chọn cách khác.
