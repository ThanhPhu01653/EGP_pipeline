"""Kiểm tra kết nối DuckDB -> PostgreSQL (Gold) và độ chính xác DECIMAL(38,15).

Biến kết nối theo chuẩn libpq, đọc từ file .env ở gốc repo: PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD.
  - Trên Windows: PGHOST=localhost trong .env.
  - Trong sandbox Hermes: ghi đè bằng biến môi trường, KHÔNG sửa .env:
        PGHOST=host.docker.internal .venv-docker/bin/python reports/gold_prep/check_pg_connection.py
    Thứ tự ưu tiên cho host/port: --host/--port > biến môi trường PGHOST/PGPORT > .env > mặc định (localhost / 5432).
    Các biến còn lại (database, user, mật khẩu) chỉ đọc từ .env.

Các bước (mỗi bước in OK/LỖI):
  0. đọc .env; nạp extension postgres của DuckDB
  1. ATTACH tới PostgreSQL; in phiên bản server (SELECT version()), múi giờ, bảng mã database
  2. tạo schema tạm gold_test, ghi 5 dòng thử (CREATE TABLE AS từ DuckDB) có cột DECIMAL(38,15) và cột chữ tiếng Việt
  3. đọc lại và so khớp TUYỆT ĐỐI với giá trị gốc (decimal.Decimal, không làm tròn); đọc thêm kiểu cột và giá trị ở phía PostgreSQL
  4. xóa schema gold_test (luôn chạy sau khi ATTACH thành công, kể cả khi bước 2–3 lỗi)
Chỉ đụng schema gold_test; không đọc Silver, không sửa src/config/dữ liệu. Mật khẩu không được in ra.
"""
import argparse
import os
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

# Console Windows thường dùng bảng mã không phải UTF-8; tránh UnicodeEncodeError khi in tiếng Việt.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TEST_SCHEMA = "gold_test"      # schema tạm duy nhất mà script được phép tạo/xóa
TEST_TABLE = "decimal_probe"
TZ_OFFSET_SECONDS = 7 * 3600   # giờ Việt Nam; so theo độ lệch UTC vì Windows có thể ghi tên múi giờ khác (vd Asia/Bangkok)

# Giá trị gốc để so khớp (viết thẳng bằng Decimal/str, KHÔNG lấy lại từ DuckDB/PostgreSQL).
# DECIMAL(38,15): tối đa 23 chữ số phần nguyên + 15 chữ số thập phân.
PROBE = [
    (1, Decimal("99999999999999999999999.999999999999999"), "max: 23 số nguyên + 15 số thập phân"),
    (2, Decimal("-99999999999999999999999.999999999999999"), "min (âm lớn nhất)"),
    (3, Decimal("1700000000000000000000.123456789012345"), "cỡ 1,7e21 (đã gặp ở unit_price Silver) + 15 số thập phân"),
    (4, Decimal("0.000000000000001"), "nhỏ nhất dương: chỉ chữ số cuối thứ 15 — Đặng Thị Hồng Nguyễn"),
    (5, None, "NULL"),
]


def read_env_file(path):
    """Đọc KEY=VALUE (bỏ dòng trống/# ; bỏ cặp nháy ngoài cùng). Không dùng thư viện ngoài."""
    values = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def libpq_quote(value):
    """Giá trị trong chuỗi kết nối libpq: bao bằng nháy đơn, escape \\ và '."""
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


class Reporter:
    def __init__(self, secret):
        # Thông báo lỗi của extension chứa nguyên chuỗi kết nối, nên che mật khẩu ở mọi dạng nó có thể xuất hiện:
        # nguyên bản, dạng đã escape \\ và \' của libpq, và dạng đã nhân đôi nháy đơn của SQL.
        escaped = secret.replace("\\", "\\\\").replace("'", "\\'")
        forms = {secret, escaped, escaped.replace("'", "''")}
        self.secrets = sorted((f for f in forms if f), key=len, reverse=True)
        self.failed = False

    def mask(self, text):
        text = str(text)
        for secret in self.secrets:
            text = text.replace(secret, "***")
        return text

    def ok(self, msg):
        print(f"  [OK]   {self.mask(msg)}")

    def fail(self, msg):
        self.failed = True
        print(f"  [LỖI]  {self.mask(msg)}")

    def info(self, msg):
        print(f"         {self.mask(msg)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--env-file", default=str(project_root() / ".env"))
    ap.add_argument("--host", default=None, help="ghi đè PGHOST (ưu tiên cao nhất)")
    ap.add_argument("--port", default=None, help="ghi đè PGPORT (ưu tiên cao nhất)")
    args = ap.parse_args()

    print("Bước 0: đọc cấu hình và nạp extension")
    env_path = Path(args.env_file)
    if not env_path.exists():
        print(f"  [LỖI]  Không thấy {env_path}. Tạo từ .env.example (xem docs/gold_setup.md)")
        return 2
    cfg = read_env_file(env_path)
    missing = [k for k in ("PGDATABASE", "PGUSER", "PGPASSWORD") if not cfg.get(k)]
    if missing:
        print(f"  [LỖI]  Thiếu trong {env_path}: {', '.join(missing)} (biến chuẩn libpq; xem .env.example)")
        return 2
    host = args.host or os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
    port = args.port or os.environ.get("PGPORT") or cfg.get("PGPORT") or "5432"
    host_src = "--host" if args.host else "biến môi trường PGHOST" if os.environ.get("PGHOST") else ".env" if cfg.get("PGHOST") else "mặc định"
    user, password, dbname = cfg["PGUSER"], cfg["PGPASSWORD"], cfg["PGDATABASE"]
    rep = Reporter(password)
    rep.ok(f"đọc {env_path.name}: host={host} (từ {host_src}) port={port} dbname={dbname} user={user} (mật khẩu: đã có, không in)")
    if password in ("doi_mat_khau_nay", "mat_khau_cua_ban"):
        rep.info("Cảnh báo: .env vẫn dùng mật khẩu mẫu của .env.example.")

    con = duckdb.connect()
    rep.info(f"DuckDB {duckdb.__version__}")
    try:
        con.execute("INSTALL postgres")
        con.execute("LOAD postgres")
        rep.ok("INSTALL/LOAD postgres")
    except Exception as exc:
        rep.fail(f"không nạp được extension postgres: {exc}")
        return 1

    conninfo = " ".join([f"host={libpq_quote(host)}", f"port={libpq_quote(port)}", f"dbname={libpq_quote(dbname)}",
                         f"user={libpq_quote(user)}", f"password={libpq_quote(password)}", "connect_timeout=10"])
    attached = False
    try:
        print("Bước 1: ATTACH tới PostgreSQL")
        try:
            con.execute("ATTACH '" + conninfo.replace("'", "''") + "' AS pg (TYPE postgres)")
            attached = True
        except Exception as exc:
            rep.fail(f"ATTACH thất bại: {exc}")
            rep.info("Gợi ý: dịch vụ PostgreSQL đang chạy? Từ sandbox Hermes: có đặt PGHOST=host.docker.internal chưa, và "
                     "pg_hba.conf có cho dải mạng của Docker không? Xem mục xử lý lỗi trong docs/gold_setup.md.")
            return 1
        version = con.execute("SELECT * FROM postgres_query('pg', 'select version()')").fetchone()[0]
        rep.ok(f"SELECT version() -> {version}")
        tz_name, tz_off = con.execute("SELECT * FROM postgres_query('pg', 'select current_setting(''TimeZone''), "
                                      "extract(timezone from now())::int')").fetchone()
        (rep.ok if tz_off == TZ_OFFSET_SECONDS else rep.fail)(
            f"múi giờ phiên PostgreSQL = {tz_name} (lệch UTC {tz_off // 3600:+d}h; kỳ vọng +7h)")
        enc = con.execute("SELECT * FROM postgres_query('pg', 'select pg_encoding_to_char(encoding) from pg_database "
                          "where datname = current_database()')").fetchone()[0]
        (rep.ok if enc == "UTF8" else rep.fail)(f"bảng mã database = {enc} (kỳ vọng UTF8 để lưu tiếng Việt)")

        print(f"Bước 2: tạo schema {TEST_SCHEMA} và ghi {len(PROBE)} dòng thử")
        # Chỉ xóa schema đúng tên gold_test còn sót từ lần chạy lỗi trước; không bao giờ đụng schema khác.
        con.execute(f"DROP SCHEMA IF EXISTS pg.{TEST_SCHEMA} CASCADE")
        con.execute(f"CREATE SCHEMA pg.{TEST_SCHEMA}")
        # Bảng nguồn trong DuckDB, giá trị đi qua chuỗi -> DECIMAL(38,15) (không qua số thực dấu phẩy động).
        con.execute("CREATE TEMP TABLE src(id INTEGER, v DECIMAL(38,15), note VARCHAR)")
        con.executemany("INSERT INTO src VALUES (?, CAST(? AS DECIMAL(38,15)), ?)",
                        [(i, None if v is None else str(v), note) for i, v, note in PROBE])
        # Đúng luồng dự định cho Gold: CREATE TABLE ... AS SELECT từ DuckDB sang PostgreSQL.
        con.execute(f"CREATE TABLE pg.{TEST_SCHEMA}.{TEST_TABLE} AS SELECT * FROM src")
        n = con.execute(f"SELECT count(*) FROM pg.{TEST_SCHEMA}.{TEST_TABLE}").fetchone()[0]
        (rep.ok if n == len(PROBE) else rep.fail)(f"đã ghi {n}/{len(PROBE)} dòng vào {TEST_SCHEMA}.{TEST_TABLE}")

        print("Bước 3: đọc lại và so khớp tuyệt đối")
        back = {r[0]: (r[1], r[2]) for r in con.execute(
            f"SELECT id, v, note FROM pg.{TEST_SCHEMA}.{TEST_TABLE} ORDER BY id").fetchall()}
        all_match = True
        for i, original, note in PROBE:
            got, got_note = back.get(i, ("<không có dòng>", None))
            if original is None:
                same = got is None
            else:
                same = isinstance(got, Decimal) and got == original and str(got) == str(original)
            same_note = got_note == note          # chữ tiếng Việt phải đi qua nguyên vẹn
            all_match &= same and same_note
            (rep.ok if same and same_note else rep.fail)(
                f"id={i} {note[:40]}: gốc={original} | đọc lại={got}" + ("" if same_note else f" | CHỮ KHÁC: {got_note!r}"))
        # Phía PostgreSQL: kiểu cột và giá trị dạng text (xác nhận không bị đổi sang double precision)
        col_sql = ("select data_type, numeric_precision, numeric_scale from information_schema.columns "
                   f"where table_schema = ''{TEST_SCHEMA}'' and table_name = ''{TEST_TABLE}'' and column_name = ''v''")
        col = tuple(con.execute(f"SELECT * FROM postgres_query('pg', '{col_sql}')").fetchone())
        (rep.ok if col == ("numeric", 38, 15) else rep.fail)(f"kiểu cột trong PostgreSQL = {col} (kỳ vọng ('numeric', 38, 15))")
        pg_text = {r[0]: r[1] for r in con.execute(
            f"SELECT * FROM postgres_query('pg', 'select id, v::text from {TEST_SCHEMA}.{TEST_TABLE} order by id')").fetchall()}
        text_ok = all((pg_text.get(i) is None) if v is None else (pg_text.get(i) is not None and Decimal(pg_text[i]) == v)
                      for i, v, _ in PROBE)
        (rep.ok if text_ok else rep.fail)(f"giá trị dạng text phía PostgreSQL khớp gốc: {pg_text}")
        good = all_match and text_ok
        (rep.ok if good else rep.fail)("so khớp tuyệt đối 5/5 dòng" if good else "có dòng KHÔNG khớp")
    except Exception as exc:
        rep.fail(f"lỗi ngoài dự kiến: {type(exc).__name__}: {exc}")
    finally:
        if attached:
            print(f"Bước 4: xóa schema {TEST_SCHEMA}")
            try:
                con.execute(f"DROP SCHEMA IF EXISTS pg.{TEST_SCHEMA} CASCADE")
                chk = f"select 1 from information_schema.schemata where schema_name = ''{TEST_SCHEMA}''"
                left = len(con.execute(f"SELECT * FROM postgres_query('pg', '{chk}')").fetchall())
                (rep.ok if left == 0 else rep.fail)(f"schema {TEST_SCHEMA} đã xóa" if left == 0 else f"schema {TEST_SCHEMA} vẫn còn")
            except Exception as exc:
                rep.fail(f"không xóa được schema {TEST_SCHEMA}: {exc}. Xóa tay: DROP SCHEMA {TEST_SCHEMA} CASCADE;")
    print("\nKẾT QUẢ:", "THẤT BẠI (xem dòng [LỖI] ở trên)" if rep.failed else "THÀNH CÔNG — kết nối, bảng mã và DECIMAL(38,15) khớp tuyệt đối")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
