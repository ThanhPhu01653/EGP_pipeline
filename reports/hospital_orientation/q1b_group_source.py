"""Q1b: nguồn gán nhóm hàng (hs / keyword / key_majority / unclassified) trên Silver, tổng và dòng identified. Chỉ đọc Silver (DuckDB 1GB)."""
from common import *
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
paths = ", ".join(g.sql_literal(Path(f).as_posix()) for f in g.select_silver_files(g.SILVER_DIR))
con.execute(f"create view s2 as select product_group_source, identity_tier, hs_code_raw from read_parquet([{paths}], union_by_name=true)")
print(con.execute("select coalesce(product_group_source,'NULL'), count(*), count(*) filter (where identity_tier='identified'), round(100.0*count(*)/sum(count(*)) over(),2) from s2 group by 1 order by 2 desc").fetchall())
