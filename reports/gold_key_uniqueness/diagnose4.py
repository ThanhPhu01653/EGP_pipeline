"""Chẩn đoán 4 (chỉ đọc): trạng thái đơn vị và base_factor của 10.500 dòng bị A đổi."""
import duckdb
c = duckdb.connect(); c.execute("SET memory_limit='1GB'"); c.execute("SET threads=1")
c.execute("create view n as select source_id, unit_compare, unit_status, base_unit, base_factor, identity_tier from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
c.execute("create view o as select source_id, unit_compare ucp from read_parquet('data/silver_backup_20261031_222552_210629/equipments/**/*.parquet', union_by_name=true)")
print(c.execute("select n.unit_status, n.base_factor, count(*) from n join o using(source_id) where n.identity_tier='identified' and n.unit_compare is distinct from o.ucp group by all").fetchall())
