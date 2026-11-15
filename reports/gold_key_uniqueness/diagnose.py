"""Chẩn đoán chỉ đọc: comparison_key có hãng/model_loose/unit_compare/base_unit không duy nhất (sự cố gold_load đầy đủ 15/11).
DuckDB 1GB, 1 luồng, chỉ đọc data/silver/equipments. Chạy: .venv-docker/bin/python reports/gold_key_uniqueness/diagnose.py"""
import json
import duckdb
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
c.execute("create view s as select source_id, comparison_key, manufacturer_key, model_loose, unit_compare, unit_standard, base_unit, base_factor, identity_tier, transform_run_id from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
q = lambda sql, *a: c.execute(sql, list(a)).fetchall()
out = {}
out["runs"] = [r[0] for r in q("select distinct transform_run_id from s")]
out["rows_identified"] = q("select count(*) from s where identity_tier='identified'")[0][0]
c.execute("""create table k as select comparison_key, count(*) n, count(distinct manufacturer_key) c_mk, count(distinct model_loose) c_ml,
   count(distinct unit_compare) c_uc, count(distinct coalesce(base_unit,'')) c_bu, count(distinct coalesce(base_factor,-1)) c_bf,
   count(distinct coalesce(unit_standard,'')) c_us
   from s where identity_tier='identified' group by 1""")
out["keys"] = q("select count(*) from k")[0][0]
out["keys_violating_any"] = q("select count(*) from k where c_mk>1 or c_ml>1 or c_uc>1 or c_bu>1")[0][0]
for col in ("c_mk", "c_ml", "c_uc", "c_bu", "c_bf", "c_us"):
    out[f"keys_{col}_gt1"] = q(f"select count(*) from k where {col}>1")[0][0]
out["keys_only_bu_violation"] = q("select count(*) from k where c_bu>1 and c_mk=1 and c_ml=1 and c_uc=1")[0][0]
out["keys_violating_not_only_bu"] = q("select count(*) from k where (c_mk>1 or c_ml>1 or c_uc>1)")[0][0]
out["rows_in_violating_keys"] = q("select coalesce(sum(n),0) from k where c_bu>1 or c_mk>1 or c_ml>1 or c_uc>1")[0][0]
print(json.dumps(out, ensure_ascii=False, indent=1))
c.execute("create table v as select comparison_key from k where c_mk>1 or c_ml>1 or c_uc>1 or c_bu>1")
print("vd:", q("select comparison_key, n, c_bu, c_us from k where comparison_key in (select comparison_key from v) order by n desc limit 5"))
print("3 key nguoi dung neu:", q("select s.comparison_key, s.unit_compare, s.unit_standard, s.base_unit, s.base_factor, count(*) from s where comparison_key in ('3m|1294|ống','abbott|1267305|cái') group by all order by 1"))
