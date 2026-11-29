"""Kết nối chỉ đọc: DuckDB (1GB, 1 luồng) ATTACH PostgreSQL gold READ_ONLY + view Silver. Dùng chung cho các script trong thư mục này.
Chạy kèm: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/hospital_orientation/<script>.py"""
import os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
def connect(with_silver=False):
    cfg = g.read_env_file(Path(".env"))
    host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
    ci = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                   f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres")
    con.execute("ATTACH " + g.sql_literal(ci) + " AS pg (TYPE postgres, READ_ONLY)")
    if with_silver:
        g.make_silver_view(con, "silver", g.select_silver_files(g.SILVER_DIR))
    return con
