"""Số liệu cho for_supervisor.md (chỉ đọc Silver hiện hành và bản sao 31/10). DuckDB 1GB, 1 luồng.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/key_fragmentation/for_supervisor_numbers.py"""
import json
import duckdb
c = duckdb.connect(); c.execute("SET memory_limit='1GB'"); c.execute("SET threads=1")
cols = "source_id, equipment_name, manufacturer_raw, manufacturer_key, model_raw, model_loose, unit_compare, unit_price, comparison_key, identity_tier, buyer_code, published_date"
c.execute(f"create view n as select {cols} from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
c.execute(f"create view o as select {cols} from read_parquet('data/silver_backup_20261031_222552_210629/equipments/**/*.parquet', union_by_name=true)")
q = lambda sql, *a: c.execute(sql, list(a)).fetchall()
out = {}
for tag in ("o", "n"):
    c.execute(f"create or replace table k_{tag} as select comparison_key, count(*) n from {tag} where identity_tier='identified' group by 1")
    out[tag] = dict(zip(("keys", "mean_rows_per_key", "key_1_row_pct", "keys_ge10", "keys_ge100", "largest"),
        q(f"select count(*), round(avg(n),2), round(100.0*count(*) filter (where n=1)/count(*),2), count(*) filter (where n>=10), count(*) filter (where n>=100), max(n) from k_{tag}")[0]))
    out[tag]["pct_rows_ge10"] = q(f"select round(100.0*sum(n) filter (where n>=10)/sum(n),2) from k_{tag}")[0][0]
print(json.dumps(out, indent=1))
print("TOP10 moi:")
for r in q("""select k.comparison_key, k.n, mode(s.equipment_name), count(distinct s.buyer_code) from k_n k join n s using(comparison_key) where s.identity_tier='identified'
              group by 1,2 order by 2 desc, 1 limit 10"""): print(r)
# Ví dụ 1: Roche
print("ROCHE: model có >=2 tên hãng Roche trước (31/10) hay sau")
for r in q("""select s.model_loose, count(*) n, count(distinct o.manufacturer_key) so_ten_truoc, string_agg(distinct o.manufacturer_key, ' ; ') from n s join o using(source_id)
              where s.identity_tier='identified' and s.manufacturer_key='roche diagnostic' group by 1 having count(distinct o.manufacturer_key)>=2 order by 2 desc limit 6"""): print(r)
