"""Chẩn đoán 2 (chỉ đọc): quy kết vi phạm cho bước A bằng cách so với Silver trước bước A (backup run 20261031_222552_210629, unit_compare chưa qua A).
DuckDB 1GB, 1 luồng. Chạy: .venv-docker/bin/python reports/gold_key_uniqueness/diagnose2.py"""
import json
import duckdb
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
c.execute("create view n as select source_id, comparison_key, manufacturer_key, model_loose, unit_compare, unit_standard, unit_status, base_unit, base_factor, identity_tier from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
c.execute("create view o as select source_id, unit_compare ucp, unit_standard usp, base_unit bup, base_factor bfp, identity_tier itp from read_parquet('data/silver_backup_20261031_222552_210629/equipments/**/*.parquet', union_by_name=true)")
q = lambda sql: c.execute(sql).fetchall()
out = {}
out["so_dong_ghep_duoc"] = q("select count(*) from n join o using(source_id)")[0][0]
out["identity_tier_khac_truoc"] = q("select count(*) from n join o using(source_id) where n.identity_tier is distinct from o.itp")[0][0]
out["unit_standard_khac_truoc"] = q("select count(*) from n join o using(source_id) where n.unit_standard is distinct from o.usp")[0][0]
out["base_unit_khac_truoc"] = q("select count(*) from n join o using(source_id) where n.base_unit is distinct from o.bup")[0][0]
out["base_factor_khac_truoc"] = q("select count(*) from n join o using(source_id) where n.base_factor is distinct from o.bfp")[0][0]
out["dong_unit_compare_doi_boi_A(identified)"] = q("select count(*) from n join o using(source_id) where n.identity_tier='identified' and n.unit_compare is distinct from o.ucp")[0][0]
out["dong_unit_compare_doi_ngoai_identified"] = q("select count(*) from n join o using(source_id) where n.identity_tier<>'identified' and n.unit_compare is distinct from o.ucp")[0][0]
c.execute("""create table k as select n.comparison_key, count(*) rows_, count(distinct coalesce(n.base_unit,'')) c_bu,
   count(*) filter (where n.unit_compare is distinct from o.ucp) rows_a_doi
   from n join o using(source_id) where n.identity_tier='identified' group by 1""")
out["keys"] = q("select count(*) from k")[0][0]
out["keys_vi_pham"] = q("select count(*) from k where c_bu>1")[0][0]
out["keys_vi_pham_co_dong_A_doi"] = q("select count(*) from k where c_bu>1 and rows_a_doi>0")[0][0]
out["keys_vi_pham_KHONG_lien_quan_A"] = q("select count(*) from k where c_bu>1 and rows_a_doi=0")[0][0]
out["keys_co_dong_A_doi"] = q("select count(*) from k where rows_a_doi>0")[0][0]
out["keys_co_dong_A_doi_nhung_khong_vi_pham"] = q("select count(*) from k where rows_a_doi>0 and c_bu=1")[0][0]
out["dong_trong_key_vi_pham"] = q("select coalesce(sum(rows_),0) from k where c_bu>1")[0][0]
out["dong_A_doi_trong_key_vi_pham"] = q("select coalesce(sum(rows_a_doi),0) from k where c_bu>1")[0][0]
print(json.dumps(out, ensure_ascii=False, indent=1))
print("cap (unit_compare, base_unit) o dong identified, sau A, voi unit_compare != base_unit:")
for r in q("select unit_compare, base_unit, count(*), count(*) filter (where unit_status='package_parsed') from n where identity_tier='identified' and unit_compare is distinct from base_unit group by 1,2 order by 3 desc limit 25"): print(r)
print("identified co base_unit NULL:", q("select count(*), count(distinct comparison_key) from n where identity_tier='identified' and base_unit is null"))
print("unit_status trong identified:", q("select unit_status, count(*) from n where identity_tier='identified' group by 1"))
print("dong A doi: (unit_compare truoc -> sau, base_unit):")
for r in q("select o.ucp, n.unit_compare, n.base_unit, n.unit_status, count(*) from n join o using(source_id) where n.identity_tier='identified' and n.unit_compare is distinct from o.ucp group by all order by 5 desc limit 20"): print(r)
print("dong A doi ma base_unit khac ucp truoc:", q("select count(*) from n join o using(source_id) where n.identity_tier='identified' and n.unit_compare is distinct from o.ucp and n.base_unit is distinct from o.ucp"))
