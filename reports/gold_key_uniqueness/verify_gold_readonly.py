"""Kiểm tra CHỈ ĐỌC schema gold trên PostgreSQL (Windows) từ sandbox: ATTACH ... READ_ONLY, chỉ SELECT. Không in mật khẩu.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/gold_key_uniqueness/verify_gold_readonly.py"""
import json, os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
cfg = g.read_env_file(Path(".env"))
host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
port = os.environ.get("PGPORT") or cfg.get("PGPORT") or "5432"
conninfo = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(port)}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                     f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect()
con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
con.execute("LOAD postgres")
con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres, READ_ONLY)")
pgq = lambda sql: con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")").fetchall()
out = {}
out["server"] = pgq("select version()")[0][0]
out["schemas"] = [r[0] for r in pgq("select schema_name from information_schema.schemata where schema_name in ('gold','gold_staging') order by 1")]
out["tables_gold"] = [r[0] for r in pgq("select table_name from information_schema.tables where table_schema='gold' order by 1")]
out["rows_gold"] = {t: pgq(f"select count(*) from gold.{t}")[0][0] for t in out["tables_gold"]}
fact = "gold.fact_trung_thau"
cols = [r[0] for r in pgq("select column_name from information_schema.columns where table_schema='gold' and table_name='fact_trung_thau'")]
out["fact_columns"] = cols
out["fact_distinct_source_id"] = pgq(f"select count(distinct source_id) from {fact}")[0][0]
out["fact_sum_so_luong"] = str(pgq(f"select sum(so_luong) from {fact}")[0][0])
out["fact_sum_don_gia"] = str(pgq(f"select sum(don_gia) from {fact}")[0][0])
out["fact_price_flag_null"] = pgq(f"select count(*) from {fact} where price_flag is null")[0][0]
out["dim_san_pham_unique_comparison_key"] = pgq("select count(*), count(distinct comparison_key) from gold.dim_san_pham where product_key <> -1")[0]
out["dim_san_pham_base_key_distinct"] = pgq("select count(distinct base_key) from gold.dim_san_pham where product_key <> -1")[0][0]
out["dim_san_pham_comparison_keys_with_2_base_units"] = pgq("select count(*) from (select comparison_key from gold.dim_san_pham group by 1 having count(distinct base_unit) > 1)")[0][0]
out["fact_with_product"] = pgq(f"select count(*) from {fact} where product_key <> -1")[0][0]
# Silver (đọc từ Parquet) để đối chiếu độc lập với báo cáo
silver = con.execute("select count(*), count(distinct source_id), sum(quantity), sum(unit_price), count(*) filter (where identity_tier='identified'), count(distinct comparison_key) from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)").fetchone()
out["silver"] = {"rows": silver[0], "distinct_source_id": silver[1], "sum_quantity": str(silver[2]), "sum_unit_price": str(silver[3]), "identified": silver[4], "distinct_comparison_key(+null)": silver[5]}
out["silver_runs"] = [r[0] for r in con.execute("select distinct transform_run_id from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)").fetchall()]
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
