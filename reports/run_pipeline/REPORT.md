# `run_pipeline.py` + Windows Task Scheduler (task 29/11 phần 2)

Thiết kế: `docs/gold_design.md` mục "Vận hành định kỳ" (D8, D9, đã duyệt 8/11). Làm đúng thiết kế, không thêm tính năng. Hướng dẫn lập lịch: `docs/gold_setup.md` mục 3c.
**Cập nhật 29/11 tối**: `run_pipeline.py` và `scripts/run_pipeline.ps1` **đã chạy thật trên Windows** hai lượt (mục "Hai lượt chạy thật" ngay dưới). Phần còn lại của báo cáo là bản viết lúc sandbox chưa chạy thật; các câu "chưa chạy" ở các mục sau đã được thay bằng mục cập nhật này. **Chưa có lượt nào do lịch tự kích hoạt.**

## Hai lượt chạy thật 29/11 (Windows, chủ dự án chạy; số lấy từ log và reconcile)

| | Lượt 1: `20261129_210512` (`--skip-crawl`) | Lượt 2: `20261129_212345` (crawl, silver, gold) |
| --- | --- | --- |
| Giờ | 21:05:12 → 21:14:52 | 21:23:45 → 21:42:06 |
| Crawl | không chạy | 494 s; "Tổng số dòng đã có" 1.031.433; ghi log 3 chunk chạy lại (cảnh báo checkpoint 6.389 ≠ 6.784 dòng ở chunk 09–16/11; lookback 17–24/11 và 25–28/11) |
| Silver | 283 s; run `20261129_210515_709792`; 187 file, 1.030.452 dòng | 307 s; run `20261129_213201_453812`; 188 file, 1.031.433 dòng |
| Gold | 295 s; reconcile `20261129_210958` `passed_swapped`, 34/34; RAM đỉnh 1.354,0 MB | 298 s; reconcile `20261129_213709` `passed_swapped`, 34/34; RAM đỉnh 1.360,8 MB |
| Cờ giá (none / outlier / suspected_total / no_group / not_evaluated) | 472.356 / 754 / 70 / 195.163 / 362.109 | 472.164 / 756 / 70 / 196.126 / 362.317 |
| `etl.etl_run_log` | `success`, `crawl_rows` rỗng, `silver_rows` = `gold_fact_rows` = 1.030.452, `latest_data_date` 22/11 | `success`, cả ba cột số dòng = 1.031.433, `latest_data_date` 28/11 |
| `compare_silver.py` | KHỚP HẾT so với run mốc `20261123_231420_184449` (chủ dự án báo; kết quả không lưu trong repo) | không chạy (Bronze đã đổi) |

Số dòng thêm sau crawl: Silver 1.030.452 → 1.031.433 (**+981 dòng** giữa hai lượt). Đo crawl thật 494 s (≈ 8,2 phút) so với ước tính tối thiểu 6,7 phút ở mục 0.1. Gold vẫn dựng lại toàn bộ mỗi lượt (≈ 5 phút).

## Việc 0: kiểm tra trước

### 0.1 Crawler (`src/equipments_crawl.py`): có đi lại mọi chunk không?

Đọc code và `config/equipments_checkpoint.json` (không chạy crawler).

- **Mỗi lần chạy, crawler hỏi lại API cho MỌI chunk, không chỉ chunk mới và 2 chunk cuối.** `crawl_chunk` lặp qua toàn bộ `date_partition(CRAWL_START = 2023-01-01, hôm qua)`; với mỗi chunk nó gọi `request_page(...)` một lần (dòng 256, lấy `docCount`) TRƯỚC khi xét checkpoint (dòng 259-271). Chunk đã đóng, đủ dòng, không phải 2 chunk cuối thì chỉ tốn request đó rồi `continue` (không tải lại dữ liệu). Chỉ 2 chunk cuối (`LOOKBACK_CHUNK = 2`), chunk chưa đóng (`closed: false`) hoặc lệch số dòng mới tải lại.
- Checkpoint hiện có 187 chunk (186 đóng), 1.030.452 dòng, chunk cuối `2026-11-17_2026-11-24` chưa đóng (`coverage.end` = 2026-11-22). Với ngày 29/11, `date_partition` cho 188 chunk (thêm `2026-11-25_2026-11-28`).
- **Số request mỗi lượt (ước tính từ code, chưa đo trên mạng)**: 1 (tổng, chỉ để ghi log) + 188 (dò `docCount` từng chunk) + tải lại 2 chunk cuối (mỗi chunk khoảng 1 dò + 1 lần `crawl_recursive` đọc trang 0 + 3 đến 4 trang dữ liệu ≈ 5 request) ≈ **200 request**. `request_page` luôn `sleep(2)` trước mỗi request, nên **tối thiểu 200 × 2 s ≈ 6,7 phút**, thực tế 7 đến 10 phút kể cả độ trễ mạng.
- **Cách nhỏ nhất để chỉ chạy chunk mới + 2 chunk cuối** (ĐỀ XUẤT, CHƯA SỬA, chờ chủ dự án duyệt): trong `crawl_chunk`, đưa điều kiện bỏ qua lên TRƯỚC dòng 256: nếu chunk đã đóng, file đã có, đường dẫn khớp và không phải `force_refresh` thì `continue` mà không gọi API. Khoảng 6 dòng. Khi đó: 1 + 2 dò + 2 × 4 + chunk mới × 4 ≈ **12 đến 16 request ≈ 30 đến 40 giây**.
  Đánh đổi: mất phép kiểm "số dòng chunk cũ = `docCount` hiện tại" của các chunk ngoài lookback (kết quả đăng muộn quá 2 chunk, tức khoảng 16 ngày, sẽ không bị phát hiện). Thiết kế đã chấp nhận điều này (lookback 2 chunk). Nếu cần giữ phép kiểm đầy đủ, thêm một cờ (vd `--verify-all`) cho lượt kiểm kỹ hằng tháng.
- `run_pipeline.py` gọi crawler đúng như hiện tại (không tham số).
- Rủi ro liên quan: checkpoint lưu đường dẫn Windows tuyệt đối (`D:\1 TaiLieuHocTap\ĐỒ ÁN 2\EGP_pipeline\...`). Với chunk đã đóng, crawler so `saved["path"]` với `str(writing_path)` và `raise ValueError` nếu khác (dòng 268-269). Chạy ở đúng thư mục cũ thì không sao; chuyển repo sang chỗ khác thì crawl dừng (Silver thì có `resolve_checkpoint_path` nên không bị).

### 0.2 Silver chưa từng chạy trên Windows: đã soát

| Hạng mục | Kết quả (đọc code, grep) |
| --- | --- |
| Đường dẫn: `resolve_checkpoint_path`, `data/`, dấu `\` | `resolve_checkpoint_path` (dòng 435-447) đọc `PureWindowsPath(...).parts`, lấy từ thành phần `data` đầu tiên trở đi; chạy đúng với đường dẫn thật của checkpoint. Giới hạn đã biết, không sửa: lấy `data` đầu tiên và so phân biệt hoa thường, nên repo nằm dưới một thư mục tên `data` sẽ ánh xạ sai. Đường dẫn Silver/báo cáo dựng bằng `Path /`, không ghi cứng dấu `/` hay `\` |
| Encoding | Mọi `open`/`.open`/`read_text` trong Silver, các module chuẩn hóa, `display_names.py`, `gold_load.py` có `encoding` tường minh (`utf-8`/`utf-8-sig`); CSV ghi `newline=''` (không sinh `\r\r\n`); `FileHandler` của Silver `encoding='utf-8'`; config đọc bằng `read_bytes().decode('utf-8-sig')` nên không phụ thuộc CRLF/LF |
| **Tiến trình con chuyển hướng ra file** | **Chỗ phải sửa**: khi stdout/stderr bị chuyển hướng (Task Scheduler, `run_pipeline`), Windows dùng cp1252; `StreamHandler` của Silver và crawler ghi chữ có dấu sẽ lỗi logging (mất dòng trên console, không mất ở file log). `gold_load.py` đã tự `reconfigure(encoding="utf-8")` (dòng 55-59). Đã sửa tối thiểu ở `run_pipeline.py`: tiến trình con chạy với `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8` (có test: con in `utf8_mode = 1` và chữ có dấu, log đọc lại đúng) |
| Lệnh chỉ có trên Linux | `src/` không gọi `subprocess`, `os.system`, `fcntl`, `chmod`, `/tmp`, `/project`. `import resource` (Linux) đã bọc `try/except ImportError` ở `equipments_silver.py` (dòng 857-861) và `gold_load.py` (có nhánh Windows `PeakWorkingSetSize`; đã chạy trên Windows 29/11, `peak_rss_mb` 1.354,0 và 1.360,8) |
| Thay file | Silver ghi `*.tmp` rồi `Path.replace`; mọi `ParquetFile` đều mở trong `with` và đóng trước khi thay. Windows không cho thay file đang mở: code không vi phạm, nhưng phần mềm diệt virus giữ file vẫn có thể gây `PermissionError` (không kiểm chứng được) |
| `requirements.txt` | UTF-8 không BOM, LF. Có `pyarrow==26.0.0`, `duckdb==2.0.0`, `requests`, `urllib3`, `pandas`, `numpy`, `tzdata`. Mọi import ngoài thư viện chuẩn của `src/` đều có trong đó (`rapidfuzz` không được `src/` import). Chưa cài thử trên Windows nên chưa xác minh có wheel `cp313` cho Windows của các phiên bản ghim |
| Băm cấu hình | `hashlib.sha256(read_bytes())` của file config: hash khác nhau giữa checkout CRLF và LF. Chỉ ghi vào báo cáo; không ảnh hưởng dữ liệu. Chỉ cần nhớ khi so hash giữa hai máy |
| Đường dẫn không ASCII | `ĐỒ ÁN 2` nằm trong đường dẫn repo: Python 3.13 xử lý được; DuckDB đọc Parquet qua `read_parquet('<glob>')` với đường dẫn UTF-8 (cần xác nhận khi chạy thật) |
| Đổi `source_file` | Cột `source_file` khác trên mọi dòng (đường dẫn Windows): đã loại khỏi script đối chiếu |

Không sửa `src/equipments_silver.py` (mọi điểm cần sửa nằm ở lớp chạy `run_pipeline.py`).

### 0.3 `gold_load.py`

- **Tự lấy run Silver**: lấy run DUY NHẤT trong mọi file (`resolve_silver_run`, `gold_load.py` dòng 479-495), KHÔNG phải "run mới nhất". Không có run hoặc có từ 2 run trở lên thì dừng. Với pipeline này đúng ý: Silver dựng lại mọi chunk nên sau một lượt hoàn chỉnh chỉ còn một run; Silver chết giữa chừng (lẫn hai run) thì pipeline đã dừng ở bước Silver, không tới Gold.
- **Mã thoát**: `main()` trả `1` khi đối chiếu không đạt (`reconcile_failed`, dòng 1118-1119), `1` khi `SystemExit` hoặc lỗi bất kỳ (dòng 1139, 1144), `0` khi đạt; `sys.exit(main())` ở cuối file. Khi đối chiếu không đạt nó không đổi tên schema (Gold cũ giữ nguyên). Đây là xác nhận bằng đọc code, không có test nào chạy `main()` với đối chiếu hỏng.

## Việc đã làm

| File | Nội dung |
| --- | --- |
| `src/run_pipeline.py` | Điều phối. Tham số `--skip-crawl`, `--only {crawl,silver,gold}`, `--dry-run`, `--memory-limit`, `--threads` (hai tham số cuối chỉ truyền cho `gold_load.py`). Mỗi bước là `subprocess` cùng `sys.executable`; log từng bước ở `logs/pipeline_<run_id>.log`; khóa `data/pipeline.lock`; dừng ngay khi một bước lỗi, mã thoát = mã của bước đó |
| `sql/gold/04_etl_run_log.sql` | DDL `etl.etl_run_log` trong schema `etl` riêng (không nằm trong `gold`, vì `gold` bị thay mỗi lượt mà nhật ký phải giữ cả lượt lỗi). Cột: `run_id`, `started_at`, `finished_at`, `status`, `failed_step`, `crawl_rows`, `silver_rows`, `gold_fact_rows`, `latest_data_date` |
| `scripts/run_pipeline.ps1` | cd về gốc repo, gọi `.venv\Scripts\python.exe src\run_pipeline.py` với mọi tham số, trả đúng mã thoát. Chỉ ASCII (PowerShell 5.1 đọc `.ps1` không BOM theo ANSI) |
| `docs/gold_setup.md` mục 3c | (bản đầu: `schtasks /Create`; **thay 29/11 bằng `Register-ScheduledTask`**, Chủ nhật 02:17, `StartWhenAvailable`; xem lịch sử, chạy thử, tắt lịch bằng cmdlet) |
| `reports/run_pipeline/compare_silver.py` | Script chỉ đọc so Silver Windows với run mốc (mục dưới) |
| `reports/run_pipeline/pg_etl_syntax_check.py` | Kiểm DDL, INSERT, UPDATE của `etl.etl_run_log` trên PostgreSQL thật trong `BEGIN ... ROLLBACK` |
| `tests/test_run_pipeline.py` | 22 test |

Cách nhận số cho `etl_run_log`: `crawl_rows` = tổng dòng trong checkpoint; `silver_rows` = `total_parquet_rows` của `reports/silver/equipment_run_*.json` mới nhất (chỉ khi `status = completed`); `gold_fact_rows` = `gold_fact_rows_after_swap` của `reconcile_*.json` không `_sample` mới nhất (chỉ khi `passed_swapped`); `latest_data_date` = `coverage.end` lớn nhất trong checkpoint. Bước không chạy hoặc lỗi cho NULL. Không ghi được nhật ký (PostgreSQL tắt) thì chỉ cảnh báo trong log, mã thoát giữ theo các bước.

Khóa: file tạo nguyên tử (`O_EXCL`) chứa PID và giờ bắt đầu; còn hạn (≤ 12 giờ) thì lượt mới bị từ chối (mã 3); cũ hơn 12 giờ thì log ghi `KHÓA CHẾT ... Gỡ khóa.` rồi mới gỡ. Gỡ khóa khi lượt kết thúc (kể cả lỗi), và chỉ gỡ khóa của chính PID mình. Khóa là kiểu theo tuổi như thiết kế; không kiểm tiến trình còn sống.

## Kiểm tra

- `python -m unittest discover -s tests` → **403 OK** (381 trước đó + 22 test mới).
- `tests/test_run_pipeline.py` (lệnh giả `python -c`, thư mục tạm): thứ tự và tham số các bước (kể cả file đích tồn tại); `--skip-crawl`, `--only`, loại trừ nhau; dừng ở bước lỗi (bước sau không chạy, mã thoát = mã bước, log ghi tên bước, nhật ký `failed`); lệnh không khởi động được là lỗi; khóa còn hạn chặn lượt thứ hai (mã 3, khóa người khác còn nguyên); khóa chết > 12 giờ được báo trước khi chạy rồi gỡ; ranh giới 11,9 giờ; khóa hỏng; khóa chỉ gỡ khi đúng PID; `--dry-run` không tạo thư mục `data`/`logs`; tiến trình con ở chế độ UTF-8; nhật ký DB hỏng không chặn lượt chạy; số dòng và ngày dữ liệu vào nhật ký.
- DDL `etl_run_log` chạy trên DuckDB qua đúng lớp `EtlRunLog` (idempotent, ràng buộc `status`, `run_id` duy nhất, lượt lỗi vẫn được giữ), và trên **PostgreSQL thật** (`pg_etl_syntax_check.py`): DDL, INSERT, UPDATE trong `BEGIN ... ROLLBACK`, schema `etl` không tồn tại trước và sau (không để lại gì).
- `--dry-run` trong sandbox:
  ```
  PYTHONPATH=src .venv-docker/bin/python src/run_pipeline.py --skip-crawl --memory-limit 4GB --threads 4 --dry-run
    1. [silver] /project/.venv-docker/bin/python /project/src/equipments_silver.py
    2. [gold] /project/.venv-docker/bin/python /project/src/gold_load.py --memory-limit 4GB --threads 4
  ```
- `compare_silver.py` trong sandbox (1GB, 1 luồng, 48 giây): Silver hiện tại với chính bản sao mốc `data/silver_ref_20261123_231420_184449`: 1.030.452 dòng, identified 64,9383%, 211.876 `comparison_key`, một run, 73 cột so, **0 khác biệt**, mã thoát 0. Đối chứng âm: so với run cũ `20261123_125221_299319` thì báo khác biệt (983 `manufacturer_key`, 327 `model_status`, 313 `identity_tier`...: đúng số của pha 2 trong progress), mã thoát 1. Tức là script phát hiện được khác biệt; ba số kỳ vọng (1.030.452; 64,9383%; 211.876) đã kiểm đúng trên run mốc.

## Chưa làm, chưa kiểm chứng

- (Đã chạy thật 29/11, xem đầu báo cáo.) Còn chưa có: lượt do Task Scheduler tự kích hoạt (Chủ nhật 6/12 02:17).
- Chưa sửa crawler (chờ duyệt, mục 0.1).
- `PgEtl` (kết nối PostgreSQL thật qua `.env`) chưa chạy end-to-end; đã kiểm câu lệnh SQL trên PostgreSQL, và `EtlRunLog` qua DuckDB.
- (Đã đo 29/11: crawl 494 s.)

## Chủ dự án chạy trên Windows (theo thứ tự) — bản cũ, bước 1 và 2 đã làm 29/11; bước 3 dùng `Register-ScheduledTask` ở `docs/gold_setup.md` mục 3c

1. Giữ bản sao Silver mốc (đã có `data\silver_ref_20261123_231420_184449`, 325 MB; Silver sắp dựng lại sẽ ghi đè `data\silver\equipments`). Rồi:
   ```powershell
   .\scripts\run_pipeline.ps1 --skip-crawl --memory-limit 4GB --threads 4
   ```
   Lượt này là lần đầu chạy Silver trên Windows và nạp Gold có loại hàng v5 (và hai cột mới của `v_tra_cuu_loai_hang`). Ổ D: còn khoảng 8 GB trống (29/11). Đạt khi mã thoát 0 và dòng cuối log là `PIPELINE THÀNH CÔNG`.
2. Đối chiếu Silver Windows với run mốc (cùng Bronze, phải giống hệt: 1.030.452 dòng, identified 64,9383%, 211.876 `comparison_key`):
   ```powershell
   .\.venv\Scripts\python.exe reports\run_pipeline\compare_silver.py --ref data\silver_ref_20261123_231420_184449
   ```
   Mã thoát 0 và `KẾT QUẢ: KHỚP HẾT` là đạt. Chỉ ba số tổng quát: bỏ `--ref`.
3. Đăng ký Task Scheduler bằng các lệnh ở `docs/gold_setup.md` mục 3c, rồi `schtasks /Run /TN "EGP\run_pipeline"` một lần để thử (lượt này có crawl; xem mục 0.1 về thời gian).
