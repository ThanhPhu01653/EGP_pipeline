"""Điều phối pipeline định kỳ: crawl -> Silver (dựng lại toàn bộ) -> Gold (gold_staging, đối chiếu, đổi tên) -> ghi etl.etl_run_log.
Thiết kế đã duyệt 8/11 (D8, D9): docs/gold_design.md mục "Vận hành định kỳ". Windows Task Scheduler gọi scripts/run_pipeline.ps1, script này gọi file này.
Power BI làm mới bằng tay (D10), không nằm trong chuỗi.

Mỗi bước là một lệnh riêng (cùng trình thông dịch sys.executable), trả mã lỗi; bước nào lỗi thì DỪNG ngay và Gold cũ vẫn phục vụ (gold_load chỉ đổi tên schema khi qua hết đối chiếu).
Log từng bước: logs/pipeline_<run_id>.log. Khóa chống chạy chồng: data/pipeline.lock (PID + giờ bắt đầu; khóa cũ hơn 12 giờ là khóa chết, báo rồi mới gỡ).

Mã thoát: 0 = thành công; bước lỗi = mã thoát của bước đó (>= 1; log ghi tên bước lỗi); 3 = có lượt khác đang chạy (khóa còn hạn); 2 = tham số sai.
Chạy: python src/run_pipeline.py [--skip-crawl] [--only {crawl,silver,gold}] [--dry-run] [--memory-limit 4GB] [--threads 4]
--memory-limit và --threads chỉ truyền cho gold_load.py (bỏ qua = mặc định của gold_load.py).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from project_paths import project_root

ROOT = project_root()
VN_TZ = timezone(timedelta(hours=7))
STEP_NAMES = ("crawl", "silver", "gold")
LOCK_MAX_AGE = timedelta(hours=12)
EXIT_LOCK_HELD = 3
CHECKPOINT = ROOT / "config" / "equipments_checkpoint.json"
SILVER_REPORT_DIR = ROOT / "reports" / "silver"
GOLD_REPORT_DIR = ROOT / "reports" / "gold_load"
ETL_SQL = ROOT / "sql" / "gold" / "04_etl_run_log.sql"


class LockHeld(Exception):
    pass


def now_vn():
    return datetime.now(VN_TZ)


# ---------------------------------------------------------------- bước và lệnh
def build_steps(args, root=ROOT):
    """[(tên bước, argv)] theo thứ tự crawl -> silver -> gold, đã áp --skip-crawl và --only."""
    py, src = sys.executable, Path(root) / "src"
    gold = [py, str(src / "gold_load.py")]
    if args.memory_limit:
        gold += ["--memory-limit", args.memory_limit]
    if args.threads:
        gold += ["--threads", str(args.threads)]
    steps = [("crawl", [py, str(src / "equipments_crawl.py")]), ("silver", [py, str(src / "equipments_silver.py")]), ("gold", gold)]
    if args.only:
        return [s for s in steps if s[0] == args.only]
    if args.skip_crawl:
        return [s for s in steps if s[0] != "crawl"]
    return steps


def format_command(argv):
    return subprocess.list2cmdline(argv)


# ---------------------------------------------------------------- khóa
def acquire_lock(path, run_id, now=None, max_age=LOCK_MAX_AGE, log=print):
    """Tạo file khóa nguyên tử (O_EXCL). Khóa còn hạn: LockHeld. Khóa cũ hơn max_age: coi là khóa chết, báo rõ rồi gỡ và tạo lại."""
    path, now = Path(path), now or now_vn()
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            info = read_lock(path)
            started = info.get("started_at")
            age = now - started if started else None
            if age is not None and age <= max_age:
                raise LockHeld(f"đang có lượt chạy khác (PID {info.get('pid')}, run {info.get('run_id')}, bắt đầu {started.isoformat(timespec='seconds')}, "
                               f"{age.total_seconds() / 3600:.1f} giờ trước); file khóa: {path}")
            log(f"KHÓA CHẾT: {path} (PID {info.get('pid')}, run {info.get('run_id')}, bắt đầu "
                f"{started.isoformat(timespec='seconds') if started else 'không đọc được'}; "
                f"{'tuổi ' + format(age.total_seconds() / 3600, '.1f') + ' giờ' if age is not None else 'không rõ tuổi'} > {max_age.total_seconds() / 3600:.0f} giờ). Gỡ khóa.")
            path.unlink(missing_ok=True)
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "run_id": run_id, "started_at": now.isoformat(timespec="seconds")}, f)
        return
    raise LockHeld(f"không tạo được file khóa {path}")


def read_lock(path):
    """{pid, run_id, started_at (datetime hoặc None nếu không đọc được)}. File hỏng: dùng giờ sửa file làm giờ bắt đầu."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        data["started_at"] = datetime.fromisoformat(data["started_at"])
    except (OSError, ValueError, KeyError, TypeError):
        try:
            data = {"started_at": datetime.fromtimestamp(path.stat().st_mtime, VN_TZ)}
        except OSError:
            data = {"started_at": None}
    return data


def release_lock(path):
    path = Path(path)
    try:
        if read_lock(path).get("pid") == os.getpid():
            path.unlink(missing_ok=True)
    except OSError:
        pass


# ---------------------------------------------------------------- số liệu từng bước
def checkpoint_summary(path=CHECKPOINT):
    """(tổng dòng trong checkpoint, ngày dữ liệu mới nhất) hoặc (None, None) nếu không đọc được."""
    try:
        done = json.loads(Path(path).read_text(encoding="utf-8-sig"))["completed"]
        rows = sum(int(v["rows"]) for v in done.values())
        latest = max(v["coverage"]["end"] for v in done.values())
        return rows, latest
    except (OSError, ValueError, KeyError, TypeError):
        return None, None


def newest_json(folder, pattern, since, exclude=""):
    """Nội dung JSON của file khớp `pattern` mới nhất, sửa SAU `since` (epoch giây); None nếu không có."""
    files = [p for p in Path(folder).glob(pattern) if (not exclude or exclude not in p.name) and p.stat().st_mtime >= since]
    if not files:
        return None
    try:
        return json.loads(max(files, key=lambda p: p.stat().st_mtime).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def step_rows(name, since, silver_dir=SILVER_REPORT_DIR, gold_dir=GOLD_REPORT_DIR, checkpoint=CHECKPOINT):
    """Số dòng của bước vừa chạy xong: crawl = tổng dòng checkpoint; silver = total_parquet_rows của lượt Silver; gold = dòng fact sau khi đổi tên."""
    if name == "crawl":
        return checkpoint_summary(checkpoint)[0]
    if name == "silver":
        data = newest_json(silver_dir, "equipment_run_*.json", since)
        return data.get("total_parquet_rows") if data and data.get("status") == "completed" else None
    if name == "gold":
        data = newest_json(gold_dir, "reconcile_*.json", since, exclude="_sample")
        return data.get("gold_fact_rows_after_swap") if data and data.get("status") == "passed_swapped" else None
    return None


# ---------------------------------------------------------------- etl.etl_run_log
def sql_text(value):
    return "NULL" if value is None else "'" + str(value).replace("'", "''") + "'"


def sql_date(value):
    return "NULL" if value is None else sql_text(value) + "::date"


def sql_num(value):
    return "NULL" if value is None else str(int(value))


class EtlRunLog:
    """Ghi etl.etl_run_log qua `execute(sql)` (PostgreSQL thật: gold_load.Pg; kiểm thử: DuckDB). DDL ở sql/gold/04_etl_run_log.sql."""

    def __init__(self, execute, ddl_path=ETL_SQL):
        self.execute, self.ddl_path = execute, Path(ddl_path)

    def ensure_table(self):
        from gold_load import split_schema_sql
        statements, _after = split_schema_sql(self.ddl_path.read_text(encoding="utf-8"))
        for st in statements:
            self.execute(st)

    def start(self, run_id, started_at):
        self.ensure_table()
        self.execute(f"INSERT INTO etl.etl_run_log (run_id, started_at, status) VALUES ({sql_text(run_id)}, {sql_text(started_at.isoformat(timespec='seconds'))}, 'running')")

    def finish(self, run_id, finished_at, status, failed_step=None, crawl_rows=None, silver_rows=None, gold_fact_rows=None, latest_data_date=None):
        self.execute(f"UPDATE etl.etl_run_log SET finished_at = {sql_text(finished_at.isoformat(timespec='seconds'))}, status = {sql_text(status)}, failed_step = {sql_text(failed_step)}, "
                     f"crawl_rows = {sql_num(crawl_rows)}, silver_rows = {sql_num(silver_rows)}, gold_fact_rows = {sql_num(gold_fact_rows)}, "
                     f"latest_data_date = {sql_date(latest_data_date)} WHERE run_id = {sql_text(run_id)}")


class PgEtl:
    """EtlRunLog nối PostgreSQL thật theo .env (cùng cách gold_load.py); mỗi lần ghi mở một kết nối ngắn."""

    def __init__(self, env_file=ROOT / ".env"):
        self.env_file = Path(env_file)

    def _run(self, action):
        import duckdb
        import gold_load as g
        cfg = g.read_env_file(self.env_file) if self.env_file.exists() else {}
        missing = [k for k in ("PGDATABASE", "PGUSER", "PGPASSWORD") if not cfg.get(k)]
        if missing:
            raise RuntimeError(f"thiếu {', '.join(missing)} trong {self.env_file}")
        conninfo = " ".join([f"host={g.libpq_quote(os.environ.get('PGHOST') or cfg.get('PGHOST') or 'localhost')}",
                             f"port={g.libpq_quote(os.environ.get('PGPORT') or cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                             f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
        con = duckdb.connect()
        try:
            con.execute("INSTALL postgres")
            con.execute("LOAD postgres")
            con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres)")
            return action(EtlRunLog(g.Pg(con).execute))
        except Exception as exc:                 # không để mật khẩu lọt vào log
            raise RuntimeError(g.Masker(cfg["PGPASSWORD"])(f"{type(exc).__name__}: {exc}")) from None
        finally:
            con.close()

    def start(self, run_id, started_at):
        self._run(lambda log: log.start(run_id, started_at))

    def finish(self, run_id, finished_at, status, **numbers):
        self._run(lambda log: log.finish(run_id, finished_at, status, **numbers))


# ---------------------------------------------------------------- chạy
def run_step(name, argv, log_file, cwd, env):
    """Chạy một bước, ghi thẳng stdout+stderr của nó vào log (UTF-8, không giải mã lại). Trả mã thoát."""
    log_file.flush()
    started = time.monotonic()
    code = subprocess.call(argv, cwd=str(cwd), env=env, stdout=log_file, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    log_file.flush()
    return code, time.monotonic() - started


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--skip-crawl", action="store_true", help="bỏ bước crawl (chạy silver, gold)")
    ap.add_argument("--only", choices=STEP_NAMES, help="chỉ chạy một bước")
    ap.add_argument("--dry-run", action="store_true", help="chỉ in các lệnh sẽ chạy, không chạy gì và không tạo khóa hay log")
    ap.add_argument("--memory-limit", default=None, help="truyền cho gold_load.py (vd 4GB)")
    ap.add_argument("--threads", type=int, default=None, help="truyền cho gold_load.py")
    return ap


def main(argv=None, steps=None, root=ROOT, etl=None, out=print):
    """steps/etl/out chỉ để kiểm thử: steps = [(tên, argv)] thay cho bộ lệnh thật; etl = đối tượng có start/finish (None: PgEtl theo .env)."""
    args = build_parser().parse_args(argv)
    if args.only and args.skip_crawl:
        build_parser().error("--only và --skip-crawl loại trừ nhau")
    root = Path(root)
    steps = steps if steps is not None else build_steps(args, root)
    if args.dry_run:
        out("DRY-RUN: các lệnh sẽ chạy theo thứ tự (không chạy gì, không tạo khóa, không ghi log):")
        for i, (name, cmd) in enumerate(steps, 1):
            out(f"  {i}. [{name}] {format_command(cmd)}")
        return 0

    run_id = now_vn().strftime("%Y%m%d_%H%M%S")
    started = now_vn()
    lock_path = root / "data" / "pipeline.lock"
    log_path = root / "logs" / f"pipeline_{run_id}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")     # tiến trình con ghi UTF-8 (Windows: mặc định cp1252 khi chuyển hướng ra file/ống)
    result = {"status": "failed", "failed_step": None}
    numbers = {}
    exit_code = 1
    with open(log_path, "ab") as log:
        def say(text):
            out(text)
            log.write((text + "\n").encode("utf-8"))
            log.flush()

        try:
            acquire_lock(lock_path, run_id, started, log=say)
        except LockHeld as exc:
            say(f"DỪNG: {exc}")
            return EXIT_LOCK_HELD
        try:
            say(f"PIPELINE {run_id} bắt đầu {started.isoformat(timespec='seconds')} | các bước: {', '.join(n for n, _ in steps)} | log: {log_path}")
            etl = etl if etl is not None else PgEtl(root / ".env")
            try:
                etl.start(run_id, started)
            except Exception as exc:  # noqa: BLE001 - nhật ký DB hỏng không được chặn lượt chạy; file log vẫn có
                say(f"CẢNH BÁO: không ghi được etl.etl_run_log lúc bắt đầu: {exc}")
            exit_code = 0
            for name, cmd in steps:
                step_started = now_vn()
                say(f"=== BƯỚC {name} | bắt đầu {step_started.isoformat(timespec='seconds')} | lệnh: {format_command(cmd)}")
                try:
                    code, seconds = run_step(name, cmd, log, root, env)
                except OSError as exc:
                    code, seconds = 127, 0.0
                    say(f"không chạy được lệnh: {exc}")
                say(f"=== BƯỚC {name} | kết thúc mã {code} | {seconds:.0f} giây")
                if code != 0:
                    result["failed_step"] = name
                    exit_code = code if code > 0 else 1
                    say(f"PIPELINE LỖI: DỪNG Ở BƯỚC {name} (mã {exit_code}); các bước sau không chạy; Gold cũ giữ nguyên.")
                    break
                if name in STEP_NAMES:
                    numbers["gold_fact_rows" if name == "gold" else f"{name}_rows"] = step_rows(
                        name, step_started.timestamp(), root / "reports" / "silver", root / "reports" / "gold_load", root / "config" / "equipments_checkpoint.json")
            else:
                result["status"] = "success"
                say("PIPELINE THÀNH CÔNG")
            try:
                etl.finish(run_id, now_vn(), result["status"], failed_step=result["failed_step"],
                           latest_data_date=checkpoint_summary(root / "config" / "equipments_checkpoint.json")[1], **numbers)
            except Exception as exc:  # noqa: BLE001
                say(f"CẢNH BÁO: không ghi được etl.etl_run_log lúc kết thúc: {exc}")
        finally:
            release_lock(lock_path)
    return exit_code


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
