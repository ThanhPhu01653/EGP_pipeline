"""Chỉ đọc Silver (DuckDB 1GB, 1 luồng): so lower(tên phổ biến nhất theo chữ gốc) [= cách view dùng, từ dim_san_pham.ten_thiet_bi]
với tên phổ biến nhất sau khi hạ chữ thường trước khi đếm, theo comparison_key (identified).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/tang3/check_ten_hang_hoa_dai_dien.py"""
import sys
import duckdb
sys.path.insert(0, "src")
import gold_load as g
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
g.make_silver_view(con, "silver", g.select_silver_files(g.SILVER_DIR))
a = g.mode_sql("silver", "comparison_key", "equipment_name_raw", "identity_tier = 'identified'")
con.execute("create view silver_l as select comparison_key, identity_tier, lower(equipment_name_raw) as ten_l from silver")
b = g.mode_sql("silver_l", "comparison_key", "ten_l", "identity_tier = 'identified'")
r = con.execute(f"""with a as ({a}), b as ({b})
  select count(*), count(*) filter (where lower(a.v) <> b.v) from a join b using (k)""").fetchone()
print("san_pham", r[0], "khac_nhau", r[1])
for row in con.execute(f"""with a as ({a}), b as ({b}) select k, a.v, b.v from a join b using (k) where lower(a.v) <> b.v limit 5""").fetchall(): print(row)
