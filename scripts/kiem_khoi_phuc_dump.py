"""Khôi phục thử bản sao lưu Gold (data/backup/gold_20261213.dump) vào MỘT CƠ SỞ DỮ LIỆU TẠM, đếm số dòng mọi bảng
của schema gold và etl, so với cơ sở Gold thật, rồi xóa cơ sở tạm.

Chỉ ĐỌC cơ sở Gold thật (psql chỉ đọc). Ghi duy nhất vào cơ sở tạm do script tự tạo (mặc định egp_gold_kiem);
nếu cơ sở tạm đã có sẵn và còn trống (vai trò dự án có thể không có quyền CREATEDB, chủ dự án tạo trước) thì dùng nó,
nếu đã có bảng gold/etl thì dừng, không đè. Cuối cùng xóa cơ sở tạm. Mật khẩu đọc từ .env vào biến môi trường của tiến trình con, không in ra.

Dùng: .venv/Scripts/python.exe scripts/kiem_khoi_phuc_dump.py [--db-tam egp_gold_kiem] [--giu-lai]
Thoát 0 nếu mọi bảng có cùng số dòng; 1 nếu lệch hoặc lỗi.
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("PG_BIN", r"C:\Program Files\PostgreSQL\18\bin"))
DUMP = ROOT / "data" / "backup" / "gold_20261213.dump"
BANG_SQL = ("SELECT table_schema || '.' || table_name FROM information_schema.tables "
            "WHERE table_schema IN ('gold','etl') AND table_type = 'BASE TABLE' ORDER BY 1;")


def doc_env():
    env = {}
    for ln in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", ln)
        if m and not ln.lstrip().startswith("#"):
            env[m.group(1)] = m.group(2).strip("'\"")
    return env


def chay(args, env, db, stdin=None, timeout=1800):
    e = dict(os.environ)
    e["PGPASSWORD"] = env.get("PGPASSWORD", "")
    e["PGCLIENTENCODING"] = "UTF8"
    cmd = [str(BIN / args[0]), *args[1:]]
    return subprocess.run(cmd, stdin=stdin, capture_output=True, env=e, timeout=timeout)


def psql(env, db, sql, doc_only=True):
    base = ["psql", "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-h", env.get("PGHOST", "localhost"),
            "-p", env.get("PGPORT", "5432"), "-U", env["PGUSER"], "-d", db, "-c", sql]
    r = chay(base, env, db)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:500])
    return r.stdout.decode("utf-8", "replace").strip()


def dem_bang(env, db, bang):
    return {b: int(psql(env, db, f"SELECT count(*) FROM {b};")) for b in bang}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db-tam", default="egp_gold_kiem")
    ap.add_argument("--giu-lai", action="store_true", help="không xóa cơ sở tạm sau khi so")
    a = ap.parse_args()
    env = doc_env()
    thật = env["PGDATABASE"]
    if a.db_tam == thật:
        sys.exit("Tên cơ sở tạm trùng cơ sở thật; dừng.")
    if not DUMP.exists():
        sys.exit(f"Không thấy {DUMP}")

    ton_tai = psql(env, "postgres", f"SELECT count(*) FROM pg_database WHERE datname = '{a.db_tam}';") != "0"
    if ton_tai:
        # Cơ sở tạm do chủ dự án tạo sẵn (vai trò dự án không có quyền CREATEDB): chỉ dùng nếu còn trống.
        co = psql(env, a.db_tam, "SELECT count(*) FROM information_schema.tables WHERE table_schema IN ('gold','etl');")
        if co != "0":
            sys.exit(f"Cơ sở {a.db_tam} đã có bảng gold/etl ({co}); không đè. Xóa tay hoặc đổi --db-tam.")

    bang = psql(env, thật, BANG_SQL).splitlines()
    dem_that = dem_bang(env, thật, bang)
    ket_qua = 1
    ket_qua_da_chay = True
    try:
        t0 = time.time()
        if not ton_tai:
            psql(env, "postgres", f'CREATE DATABASE "{a.db_tam}";')
        # Đường dẫn có chữ "Đ": pg_restore Windows không mở được qua -f, nên đưa tệp vào stdin.
        with open(DUMP, "rb") as fh:
            r = chay(["pg_restore", "-h", env.get("PGHOST", "localhost"), "-p", env.get("PGPORT", "5432"),
                      "-U", env["PGUSER"], "-d", a.db_tam, "--no-owner", "--exit-on-error"], env, a.db_tam, stdin=fh)
        giay = time.time() - t0
        print(f"pg_restore thoát mã {r.returncode} sau {giay:.0f} giây (gồm tạo cơ sở)")
        if r.stderr.strip():
            print("stderr:", r.stderr.decode("utf-8", "replace").strip()[:500])
        bang_tam = psql(env, a.db_tam, BANG_SQL).splitlines()
        dem_tam = dem_bang(env, a.db_tam, bang_tam)
        lech = 0
        print(f"{'bảng':40} {'Gold thật':>12} {'bản khôi phục':>14}")
        for b in sorted(set(bang) | set(bang_tam)):
            x, y = dem_that.get(b), dem_tam.get(b)
            dau = "" if x == y else "  <-- LỆCH"
            lech += x != y
            print(f"{b:40} {x if x is not None else '-':>12} {y if y is not None else '-':>14}{dau}")
        print(f"{len(bang)} bảng gốc, {len(bang_tam)} bảng sau khôi phục, {lech} bảng lệch")
        ket_qua = 0 if (r.returncode == 0 and lech == 0 and len(bang) == len(bang_tam)) else 1
    finally:
        if not a.giu_lai and ket_qua_da_chay:
            try:
                psql(env, "postgres", f'DROP DATABASE IF EXISTS "{a.db_tam}";')
                con = psql(env, "postgres", f"SELECT count(*) FROM pg_database WHERE datname = '{a.db_tam}';")
                print(f"Đã xóa cơ sở tạm {a.db_tam} (còn lại: {con})")
            except Exception as ex:  # noqa: BLE001
                print("CẢNH BÁO: không xóa được cơ sở tạm:", ex)
    print("KHỚP" if ket_qua == 0 else "KHÔNG KHỚP")
    sys.exit(ket_qua)


if __name__ == "__main__":
    main()
