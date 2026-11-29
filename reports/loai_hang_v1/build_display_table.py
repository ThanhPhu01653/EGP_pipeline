"""Dựng bảng `prod2` trong data/work_loai_hang.duckdb: mỗi comparison_key identified có ten_hien_thi (đúng hàm gold_load dùng: src/display_names.py) và ten_cu."""
import sys
import pyarrow as pa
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
TABLE = sys.argv[1] if len(sys.argv) > 1 else "prod2"          # v3: prod3 (prod2 giữ tên hiển thị của v2 để so sánh)
assert TABLE in ("prod2", "prod3", "prod4")
con.execute(f"drop table if exists {TABLE}"); con.execute(f"create table {TABLE}(comparison_key varchar, ten_hien_thi varchar, ten_cu varchar)")
con.register("out_arrow", pa.table({"comparison_key": pa.array([r[0] for r in out], pa.string()), "ten_hien_thi": pa.array([r[1] for r in out], pa.string()), "ten_cu": pa.array([r[2] for r in out], pa.string())}))
con.execute(f"insert into {TABLE} select * from out_arrow")
print(TABLE, len(out), con.execute(f"select count(*) from {TABLE} where ten_hien_thi is distinct from ten_cu").fetchone())
