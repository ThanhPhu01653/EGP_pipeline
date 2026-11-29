import os, sys, json
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
cfg = g.read_env_file(Path(".env"))
host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
conninfo = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}", f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres")
con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres, READ_ONLY)")
q = lambda sql: con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")").fetchall()
print("schemas", [r[0] for r in q("select schema_name from information_schema.schemata where schema_name in ('gold','gold_staging') order by 1")])
print("flags", dict(q("select coalesce(price_flag,'NULL'), count(*) from gold.fact_trung_thau group by 1")))
print("view rows", q("select count(*) from gold.v_tra_cuu_gia"), "mv", q("select count(*) from gold.mv_gia_san_pham"), "fact", q("select count(*) from gold.fact_trung_thau"))
print("objects", [r[0] for r in q("select table_name from information_schema.tables where table_schema='gold' order by 1")])
