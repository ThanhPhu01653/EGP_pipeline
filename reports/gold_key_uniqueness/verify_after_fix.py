"""Kiểm tra sau khi sửa base_unit (phương án 1) và chạy lại Silver. Chỉ đọc; DuckDB 1GB, 1 luồng.
So Silver mới (data/silver/equipments) với bản sao Silver Windows trước sửa (data/silver_backup_20261115_175506_981847_pre_base_unit).
Chạy: .venv-docker/bin/python reports/gold_key_uniqueness/verify_after_fix.py"""
import json
import duckdb
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
cols = "source_id, comparison_key, manufacturer_key, model_loose, unit_compare, unit_standard, unit_status, base_unit, base_factor, price_per_base_unit, identity_tier, product_group_l1, product_group_l2, product_group_source, model_mo_ta"
c.execute(f"create view n as select {cols} from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")
c.execute(f"create view o as select {cols} from read_parquet('data/silver_backup_20261115_175506_981847_pre_base_unit/**/*.parquet', union_by_name=true)")
q = lambda sql: c.execute(sql).fetchall()
out = {}
out["runs_moi"] = [r[0] for r in q("select distinct transform_run_id from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true)")]
out["so_dong_moi_cu"] = q("select (select count(*) from n), (select count(*) from o)")[0]
for col in ("comparison_key", "manufacturer_key", "model_loose", "unit_compare", "unit_standard", "unit_status", "base_unit", "base_factor", "price_per_base_unit", "identity_tier", "product_group_l1", "product_group_l2", "product_group_source", "model_mo_ta"):
    out[f"dong_doi_{col}"] = q(f"select count(*) from n join o using(source_id) where n.{col} is distinct from o.{col}")[0][0]
out["dong_doi_base_unit_ma_unit_compare_khong_doi"] = q("select count(*) from n join o using(source_id) where n.base_unit is distinct from o.base_unit and n.unit_compare is not distinct from o.unit_compare")[0][0]
# key vi phạm và base_key thật
c.execute("""create table k as select comparison_key, count(*) n, count(distinct manufacturer_key) c_mk, count(distinct model_loose) c_ml, count(distinct unit_compare) c_uc,
             count(distinct coalesce(base_unit,'')) c_bu from n where identity_tier='identified' group by 1""")
out["keys"] = q("select count(*) from k")[0][0]
out["keys_vi_pham"] = q("select count(*) from k where c_mk>1 or c_ml>1 or c_uc>1 or c_bu>1")[0][0]
out["keys_vi_pham_truoc_sua_(ban_sao)"] = q("select count(*) from (select comparison_key from o where identity_tier='identified' group by 1 having count(distinct coalesce(base_unit,''))>1)")[0][0]
out["base_key_phan_biet_truoc"] = q("select count(*) from (select distinct manufacturer_key, model_loose, base_unit from o where identity_tier='identified')")[0][0]
out["base_key_phan_biet_sau"] = q("select count(*) from (select distinct manufacturer_key, model_loose, base_unit from n where identity_tier='identified')")[0][0]
out["base_key_du_doan"] = 204284
out["dong_identified_base_unit_khac_unit_compare_(chi_D7_va_quy_cach)"] = q("select count(*) from n where identity_tier='identified' and base_unit is distinct from unit_compare")[0][0]
out["trong_do_don_vi_dem_khac_nhau(cai/bo/ong/soi/cay)"] = q("select count(*) from n where identity_tier='identified' and base_unit is distinct from unit_compare and unit_status<>'package_parsed' and unit_compare in ('cái','chiếc','cây','sợi','bộ','ống') and base_unit in ('cái','chiếc','cây','sợi','bộ','ống')")[0][0]
print(json.dumps(out, ensure_ascii=False, indent=1))
