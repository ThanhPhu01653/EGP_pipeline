"""Kiểm tra: luật đại diện mới chỉ đổi NHÃN. So Silver trước (data/silver_backup_20261115_142158_233364_pre_rep) và sau (data/silver/equipments).

DuckDB tối đa 1GB, 1 luồng, chỉ các cột cần thiết. Chạy: .venv-docker/bin/python reports/identity_fix_sim/v5_rep/verify_label_only.py
"""
import csv
import duckdb

OLD = "data/silver_backup_20261115_142158_233364_pre_rep/**/*.parquet"
NEW = "data/silver/equipments/**/*.parquet"
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
cols = "source_id, manufacturer_key, comparison_key, unit_compare, identity_tier, model_loose, product_group_l1, product_group_l2, product_group_source, model_mo_ta"
c.execute(f"create view o as select {cols} from read_parquet('{OLD}', union_by_name=true)")
c.execute(f"create view n as select {cols} from read_parquet('{NEW}', union_by_name=true)")
q = lambda sql: c.execute(sql).fetchall()
print("so dong:", q("select (select count(*) from o), (select count(*) from n)"))
for col in ("identity_tier", "unit_compare", "model_loose", "model_mo_ta", "product_group_l1", "product_group_l2", "product_group_source"):
    print(f"dong doi {col}:", q(f"select count(*) from o join n using(source_id) where o.{col} is distinct from n.{col}")[0][0])
print("dong doi manufacturer_key:", q("select count(*) from o join n using(source_id) where o.manufacturer_key is distinct from n.manufacturer_key")[0][0])
print("dong doi comparison_key:", q("select count(*) from o join n using(source_id) where o.comparison_key is distinct from n.comparison_key")[0][0])
print("comparison_key doi nhung manufacturer_key khong doi:", q("select count(*) from o join n using(source_id) where o.comparison_key is distinct from n.comparison_key and o.manufacturer_key is not distinct from n.manufacturer_key")[0][0])
# ánh xạ nhãn cũ -> mới phải là hàm (mỗi nhãn cũ đúng một nhãn mới) và 1-1 (không gộp thêm)
print("nhan cu -> nhieu nhan moi:", q("select count(*) from (select o.manufacturer_key k from o join n using(source_id) group by 1 having count(distinct n.manufacturer_key) > 1)")[0][0])
print("nhan moi <- nhieu nhan cu (gop them):", q("select count(*) from (select n.manufacturer_key k from o join n using(source_id) where n.manufacturer_key is not null group by 1 having count(distinct o.manufacturer_key) > 1)")[0][0], "(phai bang so cum: nhan moi la dai dien cua ca cum)")
rows = q("select o.manufacturer_key, n.manufacturer_key, count(*) from o join n using(source_id) where o.manufacturer_key is distinct from n.manufacturer_key group by 1, 2 order by 3 desc")
print("so cap nhan cu->moi bi doi:", len(rows))
with open("reports/identity_fix_sim/v5_rep/silver_label_changes.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["manufacturer_key_truoc", "manufacturer_key_sau", "so_dong"])
    w.writerows(rows)
print("so_key_phan_biet truoc/sau:", q("select (select count(distinct comparison_key) from o), (select count(distinct comparison_key) from n)"))
