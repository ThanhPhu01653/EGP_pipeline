"""Chỉ số B0 từ một bộ Silver (DuckDB tối đa 1GB, 1 luồng). Dùng: python metrics_silver.py "<glob parquet>" """
import json
import sys

import duckdb

c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
c.execute(f"create view s as select * from read_parquet('{sys.argv[1]}', union_by_name=true)")
runs = [r[0] for r in c.execute("select distinct transform_run_id from s").fetchall()]
n, nid = c.execute("select count(*), count(*) filter (where identity_tier='identified') from s").fetchone()
c.execute("create table k as select comparison_key, count(*) n from s where identity_tier='identified' group by 1")
nk = c.execute("select count(*) from k").fetchone()[0]
k1 = c.execute("select count(*) from k where n=1").fetchone()[0]
k10, r10 = c.execute("select count(*), sum(n) from k where n>=10").fetchone()
k100, r100 = c.execute("select count(*), sum(n) from k where n>=100").fetchone()
out = dict(runs=runs, rows=n, identified=nid, keys=nk, keys_1row=k1, keys_ge10=k10, rows_ge10=r10, pct_rows_ge10=round(100 * r10 / nid, 2),
           keys_ge100=k100, rows_ge100=r100, pct_rows_ge100=round(100 * r100 / nid, 2), largest_key=c.execute("select max(n) from k").fetchone()[0],
           manufacturer_keys_accepted=c.execute("select count(distinct manufacturer_key) from s where manufacturer_status='accepted'").fetchone()[0],
           model_mo_ta_identified=c.execute("select count(*) filter (where model_mo_ta and identity_tier='identified') from s").fetchone()[0])
print(json.dumps(out, ensure_ascii=False))
