"""Kiểm cú pháp PostgreSQL của etl.etl_run_log: chạy DDL + INSERT + UPDATE trong BEGIN ... ROLLBACK, rồi xác nhận schema etl KHÔNG tồn tại (không để lại gì trong PostgreSQL).
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/run_pipeline/pg_etl_syntax_check.py"""
import os, sys
from datetime import timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import duckdb, gold_load as g, run_pipeline as rp
cfg = g.read_env_file(g.ROOT / ".env")
conninfo = " ".join([f"host={g.libpq_quote(os.environ.get('PGHOST', 'localhost'))}", f"port={g.libpq_quote(cfg.get('PGPORT', '5432'))}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                     f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect(); con.execute("LOAD postgres"); con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres)")
pg = g.Pg(con)
print("etl trước:", pg.scalar("select count(*) from information_schema.schemata where schema_name = 'etl'"))
stm = []
log = rp.EtlRunLog(stm.append)
t = rp.now_vn()
log.start("kiem_cu_phap", t); log.finish("kiem_cu_phap", t + timedelta(minutes=1), "failed", failed_step="silver", crawl_rows=1, latest_data_date="2026-11-22")
con.execute("BEGIN")
try:
    for st in stm:
        pg.execute(st)
    print("trong giao dịch, số dòng:", pg.scalar("select count(*) from etl.etl_run_log"), pg.query("select run_id, status, failed_step, crawl_rows, latest_data_date::text, finished_at is not null from etl.etl_run_log"))
finally:
    con.execute("ROLLBACK")
print("đã chạy", len(stm), "câu lệnh trong giao dịch, ROLLBACK")
print("etl sau:", pg.scalar("select count(*) from information_schema.schemata where schema_name = 'etl'"))
