"""Chạy một câu SQL (đọc từ stdin) CHỈ ĐỌC trên PostgreSQL qua DuckDB (ATTACH READ_ONLY). PGHOST=host.docker.internal PYTHONPATH=src python reports/powerbi_check/pgq.py < file.sql"""
import os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import gold_load as g
cfg = g.read_env_file(g.ROOT / ".env")
ci = " ".join([f"host={g.libpq_quote(os.environ.get('PGHOST'))}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}", f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}"])
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres"); con.execute("ATTACH " + g.sql_literal(ci) + " AS pg (TYPE postgres, READ_ONLY)")
def q(sql):
    cur = con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")")
    return [d[0] for d in cur.description], cur.fetchall()
if __name__ == "__main__":
    sql = sys.stdin.read()
    cols, rows = q(sql)
    print(" | ".join(cols))
    for r in rows: print(" | ".join(str(x) for x in r))
