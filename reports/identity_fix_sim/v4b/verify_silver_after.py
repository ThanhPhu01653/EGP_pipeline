"""Đối chiếu Silver mới (run 20261115_142158_233364) với Silver cũ (run 20261031_222552_210629, bản sao ở data/silver_backup_20261031_222552_210629).

Chạy: cd /project && .venv-docker/bin/python reports/identity_fix_sim/v4b/verify_silver_after.py
Chỉ đọc. In: cột mới/mất, số dòng đổi theo từng cột, kiểm tra nhất quán comparison_key, ví dụ cụ thể, B0 trước/sau.
"""
import duckdb

OLD = "data/silver_backup_20261031_222552_210629/equipments/**/*.parquet"
NEW = "data/silver/equipments/**/*.parquet"
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")   # container chỉ ~3,9 GB RAM; 3GB làm sandbox bị khởi động lại
c.execute("SET threads=1")
c.execute(f"create view o as select * from read_parquet('{OLD}', union_by_name=true)")
c.execute(f"create view n as select * from read_parquet('{NEW}', union_by_name=true)")
cols = [r[0] for r in c.execute("describe n").fetchall()]
ocols = [r[0] for r in c.execute("describe o").fetchall()]
print("cot moi:", [x for x in cols if x not in ocols], "| cot mat:", [x for x in ocols if x not in cols])
# Chỉ so các cột liên quan (so toàn bộ ~90 cột cùng lúc làm tràn RAM); chia nhóm nhỏ
CHECK = ["manufacturer_key", "manufacturer_status", "manufacturer_rule", "model_loose", "model_status", "identity_tier", "unit_compare", "unit_standard",
         "unit_status", "base_unit", "comparison_key", "product_group_l1", "product_group_l2", "product_group_source", "origin_standard", "unit_price",
         "price_per_base_unit", "equipment_name", "model", "transform_run_id"]
CHECK = [x for x in CHECK if x in cols and x in ocols]
changed = {}
n_join = None
for i in range(0, len(CHECK), 4):
    part = CHECK[i:i + 4]
    sel = ", ".join(f"count(*) filter (where o.{x} is distinct from n.{x}) as {x}" for x in part)
    r = c.execute(f"select count(*), {sel} from (select source_id, {', '.join(part)} from o) o join (select source_id, {', '.join(part)} from n) n using(source_id)").fetchone()
    n_join = r[0]
    changed.update(dict(zip(part, r[1:])))
print("dong ghep theo source_id:", n_join, "| cot co dong doi:", {k: v for k, v in changed.items() if v})
print("comparison_key lech (identified):", c.execute("select count(*) from n where identity_tier='identified' and comparison_key is distinct from (manufacturer_key||'|'||model_loose||'|'||unit_compare)").fetchone()[0])
print("comparison_key o dong khong identified:", c.execute("select count(*) from n where identity_tier<>'identified' and comparison_key is not null").fetchone()[0])
print("so run trong Silver moi:", [x[0] for x in c.execute("select distinct transform_run_id from n").fetchall()])
print("roche diagnostic*:", c.execute("select manufacturer_key, count(*) from n where manufacturer_key like 'roche diagnostic%' group by 1 order by 2 desc limit 4").fetchall())
print("kr:", c.execute("select comparison_key, count(*) from n where comparison_key like 'nhựa y tế sài gòn|kr|%' or comparison_key like 'nhựa y tế việt nam|kr|%' group by 1 order by 2 desc").fetchall())
print("dong doi unit_compare:", c.execute("select o.unit_compare, n.unit_compare, count(*) from o join n using(source_id) where o.unit_compare is distinct from n.unit_compare group by 1, 2 order by 3 desc limit 8").fetchall())
print("dong doi hang (manufacturer_key) / quy tac moi:", c.execute("select n.manufacturer_rule, count(*) from o join n using(source_id) where o.manufacturer_key is distinct from n.manufacturer_key group by 1 order by 2 desc").fetchall())
