"""Dựng bảng `prod2` trong data/work_loai_hang.duckdb: mỗi comparison_key identified có ten_hien_thi (đúng hàm gold_load dùng: src/display_names.py) và ten_cu."""
import sys
from common import *
from display_names import product_display_names
con = connect()
src = f"read_parquet('{SILVER}/**/*.parquet', union_by_name=true)"
cur = con.cursor()
cur.execute(f"""with m as (select comparison_key k, model_raw v from (select comparison_key, model_raw, row_number() over (partition by comparison_key order by count(*) desc, model_raw) rn
                  from {src} where identity_tier='identified' and model_raw is not null group by 1,2) where rn=1)
 select s.comparison_key, s.equipment_name_raw, m.v, count(*) from {src} s left join m on m.k=s.comparison_key
 where s.identity_tier='identified' and s.equipment_name_raw is not null and trim(s.equipment_name_raw)<>'' group by 1,2,3 order by 1, 2""")
def rows():
    while True:
        chunk = cur.fetchmany(50000)
        if not chunk: return
        yield from chunk
out = list(product_display_names(rows()))
con.execute("drop table if exists prod2"); con.execute("create table prod2(comparison_key varchar, ten_hien_thi varchar, ten_cu varchar)")
con.executemany("insert into prod2 values (?,?,?)", out)
print(len(out), con.execute("select count(*) from prod2 where ten_hien_thi is distinct from ten_cu").fetchone())
