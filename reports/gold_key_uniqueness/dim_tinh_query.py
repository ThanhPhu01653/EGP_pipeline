"""Chỉ đọc: liệt kê gold.dim_tinh (37 dòng) kèm số dòng fact mỗi tỉnh. PGHOST=host.docker.internal PYTHONPATH=src python ... """
import csv, os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
cfg = g.read_env_file(Path(".env"))
host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
conninfo = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                     f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres")
con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres, READ_ONLY)")
pgq = lambda sql: con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")").fetchall()
cols = [r[0] for r in pgq("select column_name from information_schema.columns where table_schema='gold' and table_name='dim_tinh' order by ordinal_position")]
print("cot dim_tinh:", cols)
rows = pgq("select t.province_key, t.ma_tinh, t.ten_tinh, t.loai, count(f.fact_id) from gold.dim_tinh t left join gold.fact_trung_thau f on f.province_key = t.province_key group by 1,2,3,4 order by t.province_key")
print(len(rows), "dong; tong fact:", sum(r[4] for r in rows))
for r in rows: print(r)
print("loai:", pgq("select loai, count(*) from gold.dim_tinh group by 1 order by 1"))
print("fact nhieu_tinh:", pgq("select nhieu_tinh, count(*) from gold.fact_trung_thau group by 1 order by 1"))
with open("reports/gold_key_uniqueness/dim_tinh_37_rows.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["province_key", "ma_tinh", "ten_tinh", "loai", "so_dong_fact"]); w.writerows(rows)
