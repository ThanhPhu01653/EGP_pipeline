"""Chỉ đọc (ATTACH READ_ONLY, không ghi PostgreSQL):
 (1) dry-run Tầng 3 trên Gold ĐÃ NẠP (schema gold, price_flag còn NULL): chạy cùng biểu thức CASE của sql/gold/02_tang3.sql trong SELECT và đối chiếu số từng cờ
     với tính độc lập trong DuckDB từ toàn bộ Silver -> biết trước kết quả lượt nạp đầy đủ mà KHÔNG chạy gold_load đầy đủ;
 (2) 2 ví dụ mỗi cờ từ gold_staging (kết quả --sample 24 vừa chạy).
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tang3/check_readonly.py"""
import json, os, sys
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
out = {}
schema = pgq("select count(*) from information_schema.tables where table_schema='gold' and table_name='fact_trung_thau'")[0][0]
CASE = """case when f.identity_tier <> 'identified' or f.don_gia is null or f.don_gia <= 0 or f.product_key = -1 then 'not_evaluated'
  when m.so_dong < 3 then 'no_group'
  when f.so_luong >= 3 and abs(f.don_gia::double precision / m.trung_vi / f.so_luong::double precision - 1) <= 0.1 then 'suspected_total'
  when f.don_gia::double precision / m.trung_vi >= 10 or f.don_gia::double precision / m.trung_vi <= 0.1 then 'price_outlier'
  else 'none' end"""
if schema:
    sql = f"""with m as (select product_key, count(*) so_dong, percentile_cont(0.5) within group (order by don_gia::double precision) trung_vi
                        from gold.fact_trung_thau where identity_tier = 'identified' and don_gia > 0 and product_key <> -1 group by 1)
              select flag, count(*) from (select {CASE} flag from gold.fact_trung_thau f left join m on m.product_key = f.product_key) group by 1"""
    pg_counts = {k: int(v) for k, v in pgq(sql)}
    out["gold_da_nap_dry_run_pg"] = {f: pg_counts.get(f, 0) for f in g.PRICE_FLAGS}
    files = g.select_silver_files(g.SILVER_DIR)
    g.make_silver_view(con, "silver", files)
    out["silver_doc_lap_duckdb"] = g.expected_price_flag_counts(con)
    out["khop"] = out["gold_da_nap_dry_run_pg"] == out["silver_doc_lap_duckdb"]
    out["tong"] = sum(out["silver_doc_lap_duckdb"].values())
print(json.dumps(out, ensure_ascii=False, indent=1))
print("VÍ DỤ trong gold_staging (mẫu --sample 24): cờ | source_id | tên thiết bị | số lượng | đơn giá | trung vị nhóm | số dòng nhóm | tỷ lệ giá/trung vị")
ex_sql = """with m as (select product_key, count(*) so_dong, percentile_cont(0.5) within group (order by don_gia::double precision) trung_vi
                      from gold_staging.fact_trung_thau where identity_tier = 'identified' and don_gia > 0 and product_key <> -1 group by 1),
     x as (select f.price_flag, f.source_id, p.ten_thiet_bi, f.so_luong, f.don_gia, m.trung_vi, m.so_dong,
                  f.don_gia::double precision / nullif(m.trung_vi, 0) ratio, f.identity_tier,
                  row_number() over (partition by f.price_flag order by %s) rn
           from gold_staging.fact_trung_thau f left join m on m.product_key = f.product_key left join gold_staging.dim_san_pham p on p.product_key = f.product_key
           where f.price_flag = %s)
     select * from x where rn <= 2 order by rn"""
orders = {"price_outlier": "abs(ln(f.don_gia::double precision / m.trung_vi)) desc, f.source_id", "suspected_total": "f.so_luong desc, f.source_id",
          "none": "m.so_dong desc, f.source_id", "no_group": "f.source_id", "not_evaluated": "f.identity_tier, f.source_id"}
examples = {}
for flag in g.PRICE_FLAGS:
    rows = pgq(ex_sql % (orders[flag], g.sql_literal(flag)))
    examples[flag] = rows
    for r in rows:
        print(flag, "|", r[1], "|", (r[2] or "")[:40], "|", r[3], "|", r[4], "|", None if r[5] is None else round(r[5], 2), "|", r[6], "|", None if r[7] is None else round(r[7], 3), "|", r[8])
