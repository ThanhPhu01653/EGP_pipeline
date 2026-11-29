import duckdb
c = duckdb.connect(); c.execute("SET memory_limit='1GB'"); c.execute("SET threads=1")
cols = "source_id, manufacturer_raw, manufacturer_key, model_loose, unit_compare, unit_price, comparison_key, identity_tier"
c.execute(f"create view n as select {cols} from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
c.execute(f"create view o as select {cols} from read_parquet('data/silver_backup_20261031_222552_210629/equipments/**/*.parquet', union_by_name=true)")
q = lambda sql: c.execute(sql).fetchall()
print(q("select o.comparison_key, count(*) from o join n s using(source_id) where s.comparison_key='roche diagnostic|04880293214|hộp' group by 1 order by 2 desc"))
print(q("select s.comparison_key, count(*), median(s.unit_price) filter (where s.unit_price>0) from n s where s.comparison_key='roche diagnostic|04880293214|hộp' group by 1"))
print(q("select count(distinct o.manufacturer_key) from o join n s using(source_id) where s.manufacturer_key='roche diagnostic' and s.identity_tier='identified'"))
