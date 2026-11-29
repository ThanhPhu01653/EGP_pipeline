import duckdb,glob
con=duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
con.execute("create table bi as select id from read_json('data/bronze/equipments/**/*.jsonl', format='newline_delimited', columns={'id':'VARCHAR'})")
con.execute("create table si as select source_id id from read_parquet('data/silver/equipments/**/*.parquet')")
print(con.execute("select (select count(*) from bi), (select count(distinct id) from bi), (select count(*) from si), (select count(*) from bi where id not in (select id from si)), (select count(*) from si where id not in (select id from bi))").fetchone())
