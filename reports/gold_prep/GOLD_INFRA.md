# Hạ tầng cho Gold: PostgreSQL, nạp từ DuckDB, cron hằng tuần

> **Đã lỗi thời một phần (08/11, cùng ngày)**: chủ dự án đổi hướng — PostgreSQL 18.6 cài sẵn trên Windows, lập lịch bằng Windows Task Scheduler, không dùng compose. Các mục b (đề xuất compose) và d (cron trong container) không còn áp dụng; mục a (mô tả sandbox) và c (kết quả `INSTALL postgres`) vẫn đúng. Hướng hiện hành: `docs/gold_setup.md`.

Chỉ đọc và đề xuất (2026-11-08). Không sửa Dockerfile/compose (repo không có file nào), không cài gì vào `.venv-docker`. Phân biệt: **[đã kiểm]** = chạy/đọc trong container này; **[đề xuất]** = chưa làm; **[chưa kiểm]** = kiến thức chung hoặc không kiểm được từ trong container.

## a. Container hiện tại được định nghĩa thế nào

**[đã kiểm]**
- Repo **không có** `Dockerfile`, `docker-compose*`, `compose*.y*ml`, `.dockerignore` (tìm từ `/` sâu 3 cấp và trong `/project` sâu 3 cấp, bỏ `.venv-docker`).
- Trong container: Debian 13 (trixie), user `root`, hostname `8864d0dc950f`, tồn tại `/.dockerenv`; PID 1 = `/sbin/docker-init -- sleep infinity` (khởi động 13:44 UTC ngày 08/11); 12 CPU, 6,8 GB RAM; `/tmp` là tmpfs 512 MB `noexec`.
- `/project` là bind mount kiểu **9p/drvfs** từ `D:\1 TaiLieuHocTap\ĐỒ ÁN 2\EGP_pipeline` (rw, `uid=0`), của Docker Desktop trên WSL2 (`/proc/self/mountinfo`: `9p D:\134 ... aname=drvfs;path=D:\`).
- Không có `docker`, `cron`/`crond`, `psql`, `pg_dump`, `supercronic` trong container; có `/opt/graphify`. Biến môi trường không có cấu hình PG. `host.docker.internal` phân giải được (192.168.65.254).
- Python dự án nằm trong bind mount: `/project/.venv-docker` (Python 3.13.16). `psycopg`, `psycopg2`, `sqlalchemy`, `adbc_driver_postgresql` **chưa cài**; `pandas`, `pyarrow` có.

**Suy luận từ bằng chứng trên [chưa kiểm trực tiếp]**: đây là sandbox của *Hermes docker terminal backend* (Hermes chạy trên Windows và `docker run -d --init ... sleep infinity`; tài liệu Hermes nêu đúng mẫu lệnh này và các khóa cấu hình `terminal.docker_image`, `docker_volumes`, `docker_extra_args`, `container_persistent`). Nghĩa là: container do Hermes tạo và xóa, định nghĩa (image, volume `D:\...:/project`) nằm trong cấu hình Hermes trên máy Windows, **không** nằm trong repo. Không đọc được cấu hình đó từ trong container nên chưa biết tên image chính xác. Hệ quả: vòng đời container gắn với tiến trình Hermes (có thể bị dọn khi idle hoặc khi đổi image), không phù hợp để chứa PostgreSQL hoặc cron.

## b. Đề xuất thêm PostgreSQL **[đề xuất]**

Tạo (khi chủ dự án duyệt) `docker-compose.yml` + `Dockerfile` trong repo, tách khỏi sandbox của Hermes, gồm hai service:

1. `postgres`
   - image ghim phiên bản chính (vd `postgres:17`; chủ dự án chọn, chưa kiểm phiên bản nào khả dụng);
   - dữ liệu ở **named volume** (`egp_pgdata:/var/lib/postgresql/data`), **không** đặt trong `/project`: `/project` là 9p/drvfs, quyền sở hữu file và fsync của PostgreSQL trên hệ này thường gây lỗi/chậm [chưa kiểm];
   - cổng: `127.0.0.1:5432:5432` — Power BI Desktop trên Windows kết nối `localhost:5432`; gắn vào 127.0.0.1 để không mở ra mạng LAN [chưa kiểm từ Windows];
   - `env_file: .env` (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`); `healthcheck: pg_isready`; `restart: unless-stopped`.
2. `pipeline` (chạy crawl → Silver → Gold → kiểm tra, và cron)
   - build từ `Dockerfile` riêng (vd `python:3.13-slim` + `pip install -r requirements.txt` + driver PG nếu cần), **không** dùng lại `/project/.venv-docker` (venv gắn với đường dẫn/Python của sandbox hiện tại);
   - mount `./:/project`; `env_file: .env`; `PGHOST=postgres`; `depends_on: postgres (service_healthy)`;
   - cài sẵn extension DuckDB lúc build (xem mục c) để chạy offline.

Mật khẩu: chỉ trong `.env` (đã ignore: `git check-ignore` trả về dòng `*.env` của `.gitignore`), commit `.env.example` không có giá trị thật (`.env.example` **không** bị ignore). Không viết mật khẩu vào compose, script hay tài liệu.

**Kết nối từ container hiện tại bằng tên service — không chạy được như cách nghĩ ban đầu [suy luận]**: tên service (`postgres`) chỉ phân giải trong mạng compose. Sandbox Hermes được `docker run` riêng, nằm ở mạng bridge mặc định, nên không thấy `postgres`. Hai cách:
- (i) dùng `host.docker.internal:5432` (cổng đã publish) — `host.docker.internal` đã phân giải trong container này [đã kiểm]; kết nối thật chưa thử vì chưa có server;
- (ii) cấu hình Hermes `terminal.docker_extra_args: ["--network", "<mạng compose>"]` — có báo lỗi công khai rằng `docker_extra_args`/`docker_volumes` bị bỏ qua ở một số bản Hermes (issue #101368) [chưa kiểm bản đang dùng].
Dịch vụ `pipeline` trong compose dùng tên `postgres` bình thường. Nên chạy pipeline thật trong `pipeline`, còn sandbox Hermes chỉ để phát triển/đọc, dùng cách (i).

Nạp Gold (theo bối cảnh đã chốt, DuckDB 2.0.0): `ATTACH 'dbname=... host=... user=... password=...' AS pg (TYPE postgres)` rồi `CREATE TABLE pg.<schema>.<bảng> AS SELECT ...`; lấy mật khẩu từ biến môi trường/`CREATE SECRET`, không viết vào script. Để Power BI không thấy Gold nửa chừng khi dựng lại, nên dựng trong schema tạm rồi đổi tên schema trong một giao dịch [đề xuất, chưa thử]. Nếu extension lỗi lúc ghi thật thì dùng `psycopg` + `COPY` (phải cài `psycopg[binary]` vào môi trường của image `pipeline`; chủ dự án duyệt).

## c. Thử DuckDB 2.0.0 hiện có **[đã kiểm]**

Lệnh: `/project/.venv-docker/bin/python`, `duckdb.__version__ = 2.0.0`, kết nối trong bộ nhớ.

```
INSTALL postgres;   -> thành công (2,7 giây; extension tải về từ kho DuckDB, cần Internet lúc cài)
LOAD postgres;      -> thành công
```

Sau đó `duckdb_extensions()` báo: `extension_name = postgres_scanner`, `aliases = ['postgres']`, `installed = True`, `extension_version = c0f5a3c0c4`, `install_path = /root/.duckdb/extensions/v2.0.0/linux_amd64/postgres_scanner.duckdb_extension` (ghi vào `$HOME` của container, ngoài `/project` và ngoài `.venv-docker`; mất nếu container bị tạo lại).

Thử `ATTACH 'host=127.0.0.1 port=5432 dbname=x user=x connect_timeout=3' AS pg (TYPE postgres)` khi chưa có server — lỗi đúng như dự kiến, nguyên văn:

```
IO Error: Unable to connect to Postgres at "host=127.0.0.1 port=5432 dbname=x user=x connect_timeout=3": connection to server at "127.0.0.1", port 5432 failed: Connection refused
	Is the server running on that host and accepting TCP/IP connections?
```

Kết luận: extension cài/nạp được và đi tới bước nối libpq. **Chưa kiểm**: ghi dữ liệu thật vào PostgreSQL (chưa có server), tốc độ ghi ~1 triệu dòng, ánh xạ kiểu `DECIMAL(38,15)`.

## d. Cron: đặt ở đâu, máy tắt thì sao

**[đề xuất]** Đặt cron trong service `pipeline` của compose (không đặt trong sandbox Hermes):
- Lý do: sandbox Hermes không có `cron`, PID 1 là `sleep infinity`, vòng đời do Hermes quyết định [đã kiểm/suy luận ở mục a].
- Cần container luôn chạy nếu dùng cron trong container (`restart: unless-stopped`, PID 1 là `supercronic` hoặc `cron -f`). Cách không cần container luôn chạy: Windows Task Scheduler gọi `docker compose run --rm pipeline` mỗi tuần; cách này cần Docker Desktop đang chạy [chưa kiểm].
- Đặt múi giờ (`TZ=Asia/Ho_Chi_Minh`) hoặc lên lịch theo UTC: container hiện ở UTC, log/code dùng +07. `equipments_crawl.py` tính `CRAWL_END = date.today() - 1` theo giờ container, nên lịch trước 07:00 giờ VN dễ lệch một ngày (hành vi đọc từ code).
- Chống chạy chồng: `flock` trên một file khóa; ghi trạng thái (`logs/pipeline_last_run.json`: bắt đầu, kết thúc, từng bước ok/lỗi) và ghi một dòng vào bảng trạng thái trong Gold để Power BI hiển thị "dữ liệu cập nhật đến…".

**Máy tắt đúng lúc đến lịch [kiến thức chung, chưa kiểm trên máy này]**:
- Cron/supercronic **không bù lịch**: nếu máy tắt/ngủ hoặc Docker Desktop chưa chạy đúng giờ, lượt đó bị bỏ qua, không báo lỗi; lượt kế tiếp là tuần sau. Power BI làm mới tay vẫn chạy được nhưng thấy dữ liệu cũ.
- Container `restart: unless-stopped` chỉ tự lên lại khi Docker Desktop khởi động (phụ thuộc Docker Desktop tự chạy lúc đăng nhập Windows).
- Bù lịch cần chủ động: (1) wrapper `run_if_due` chạy lúc container khởi động, so `last_success` với 7 ngày rồi chạy nếu quá hạn; hoặc (2) Task Scheduler với tùy chọn "chạy ngay khi có thể sau khi lỡ lịch". Chưa thử.
- Một lượt bị tắt máy giữa chừng: crawler ghi `.tmp` rồi mới `replace` và checkpoint ghi nguyên tử (đọc từ code), nên Bronze không hỏng; trạng thái Silver/Gold sau khi mất điện giữa lượt **chưa kiểm** → Gold dựng lại toàn bộ mỗi lượt (đã chốt) nên chỉ cần chạy lại.

**Chặn trước khi bật cron [đã kiểm ở phần B]**: `equipments_crawl.py` trong Docker sẽ báo `ValueError` ngay ở chunk đầu vì checkpoint lưu đường dẫn `D:\...`; phải sửa so sánh đường dẫn (hoặc chuẩn hóa checkpoint) trước. Log crawl cũ có một lần `405 Method Not Allowed` (2026-10-18 12:23, chạy lại thành công lúc 12:26–12:34), nguyên nhân chưa rõ → pipeline hằng tuần cần retry và báo lỗi.

Thời gian chạy tham khảo từ log: crawl tăng dần ≈ 8 phút (12:26→12:34 ngày 18/10), Silver toàn bộ 183 chunk ≈ 7 phút 10 giây (15:25:52→15:33:02 ngày 31/10). Thời gian Gold chưa có.
