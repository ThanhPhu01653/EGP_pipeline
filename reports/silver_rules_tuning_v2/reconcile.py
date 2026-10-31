"""Đối chiếu Silver mới với Silver cũ (và mô phỏng) sau đợt áp quy tắc 31/10.

Chạy: cd /project && .venv-docker/bin/python reports/silver_rules_tuning_v2/reconcile.py NEW_DIR OLD_DIR OUT_JSON [--chunk CHUNK]
Ví dụ smoke : ... /tmp/smoke_v2/silver data/silver/equipments_backup_20261031 reports/silver_rules_tuning_v2/smoke_reconcile.json --chunk 2025-01-17_2025-01-24
Ví dụ đầy đủ: ... data/silver/equipments data/silver/equipments_backup_20261031 reports/silver_rules_tuning_v2/reconcile.json
Chỉ đọc. Khớp dòng bằng (source_chunk, source_line).
"""
import json
import sys
from pathlib import Path

import duckdb

new_dir, old_dir, out = sys.argv[1:4]
chunk = sys.argv[sys.argv.index("--chunk") + 1] if "--chunk" in sys.argv else None
where = f"where source_chunk = '{chunk}'" if chunk else ""
con = duckdb.connect()
con.execute(f"create view n as select * from read_parquet('{Path(new_dir).as_posix()}/**/*.parquet', union_by_name=true) {where}")
con.execute(f"create view o as select * from read_parquet('{Path(old_dir).as_posix()}/**/*.parquet', union_by_name=true) {where}")

res = {}
res["rows_new"] = con.execute("select count(*) from n").fetchone()[0]
res["rows_old"] = con.execute("select count(*) from o").fetchone()[0]
res["files_new"] = con.execute("select count(distinct source_chunk) from n").fetchone()[0]
con.execute("create table j as select n.*, o.unit_standard o_unit_standard, o.unit_status o_unit_status, o.origin_standard o_origin_standard, "
            "o.origin_status o_origin_status, o.origin_rule o_origin_rule, o.manufacturer_key o_manufacturer_key, o.manufacturer_status o_manufacturer_status, "
            "o.model_status o_model_status, o.comparison_key o_comparison_key, o.identity_tier o_identity_tier "
            "from n join o using (source_chunk, source_line)")
res["rows_joined"] = con.execute("select count(*) from j").fetchone()[0]

cols_new = [r[0] for r in con.execute("describe n").fetchall()]
cols_old = [r[0] for r in con.execute("describe o").fetchall()]
res["columns_added"] = [c for c in cols_new if c not in cols_old]
res["columns_removed"] = [c for c in cols_old if c not in cols_new]
changeable = {"unit_standard", "unit_status", "unit_rule", "unit_similarity", "package_unit", "package_content_amount",
              "package_content_unit", "packaging_status", "packaging_rule", "unit_compare", "origin_standard", "origin_status",
              "origin_rule", "origin_candidates", "origin_matches", "origin_reason", "manufacturer_key", "manufacturer_status",
              "manufacturer_rule", "model_match_key", "model_status", "comparison_key", "identity_tier", "transform_run_id"}
check = [c for c in cols_old if c in cols_new and c not in changeable and c not in ("source_chunk", "source_line")]
diff = {}
for c in check:
    d = con.execute(f"select count(*) from n join o using (source_chunk, source_line) where n.{c} is distinct from o.{c}").fetchone()[0]
    if d:
        diff[c] = d
res["unchanged_columns_checked"] = len(check)
res["unchanged_columns_with_differences"] = diff


def trans(new_col, old_col, label):
    rows = con.execute(f"select coalesce({old_col},'NULL'), coalesce({new_col},'NULL'), count(*) from j where {old_col} is distinct from {new_col} group by 1,2 order by 3 desc").fetchall()
    res[label] = {f"{a} -> {b}": c for a, b, c in rows}
    res[label + "_total_changed"] = sum(c for _, _, c in rows)


trans("unit_status", "o_unit_status", "unit_status_transitions")
trans("origin_status", "o_origin_status", "origin_status_transitions")
trans("identity_tier", "o_identity_tier", "identity_tier_transitions")
trans("manufacturer_status", "o_manufacturer_status", "manufacturer_status_transitions")
trans("model_status", "o_model_status", "model_status_transitions")
res["origin_standard_changed_rows"] = con.execute("select count(*) from j where o_origin_standard is distinct from origin_standard").fetchone()[0]
res["origin_rule_new_counts"] = dict(con.execute("select origin_rule, count(*) from j where o_origin_rule is distinct from origin_rule group by 1 order by 2 desc").fetchall())
res["origin_standard_changed_when_old_was_standardized"] = con.execute(
    "select count(*) from j where o_origin_status in ('accepted','mapped','auto_corrected','extracted_single') and o_origin_standard is distinct from origin_standard").fetchone()[0]

for table, label in (("n", "new"), ("o", "old")):
    r = {}
    r["unit_status"] = dict(con.execute(f"select unit_status, count(*) from {table} group by 1 order by 2 desc").fetchall())
    r["origin_status"] = dict(con.execute(f"select origin_status, count(*) from {table} group by 1 order by 2 desc").fetchall())
    tot = res["rows_new" if table == "n" else "rows_old"]
    cov = con.execute(f"select count(*) from {table} where origin_status in ('accepted','mapped','auto_corrected','extracted_single')").fetchone()[0]
    r["origin_coverage_rows"], r["origin_coverage_pct"] = cov, round(cov / tot * 100, 4)
    r["manufacturer_status"] = dict(con.execute(f"select manufacturer_status, count(*) from {table} group by 1 order by 2 desc").fetchall())
    r["model_status"] = dict(con.execute(f"select model_status, count(*) from {table} group by 1 order by 2 desc").fetchall())
    r["identity_tier"] = {k: [v, round(v / tot * 100, 4)] for k, v in con.execute(f"select identity_tier, count(*) from {table} group by 1 order by 2 desc").fetchall()}
    r["distinct_comparison_key"] = con.execute(f"select count(distinct comparison_key) from {table}").fetchone()[0]
    r["distinct_manufacturer_key"] = con.execute(f"select count(distinct manufacturer_key) from {table}").fetchone()[0]
    r["comparison_key_kr"] = dict(con.execute(f"select comparison_key, count(*) from {table} where comparison_key like '%|kr|%' and split_part(comparison_key,'|',2)='kr' group by 1 order by 2 desc").fetchall())
    res[label] = r
res["new"]["unit_compare_packaged_top10"] = dict(con.execute("select unit_compare, count(*) from n where unit_status='package_parsed' group by 1 order by 2 desc limit 10").fetchall())
res["new"]["rows_package_parsed_identified"] = con.execute("select count(*) from n where unit_status='package_parsed' and identity_tier='identified'").fetchone()[0]
res["new"]["unit_compare_null_while_standard_not_null"] = con.execute("select count(*) from n where unit_standard is not null and unit_compare is null").fetchone()[0]
res["new"]["comparison_key_not_null_but_not_identified"] = con.execute("select count(*) from n where comparison_key is not null and identity_tier <> 'identified'").fetchone()[0]
res["new"]["identified_without_comparison_key"] = con.execute("select count(*) from n where identity_tier='identified' and comparison_key is null").fetchone()[0]
res["new"]["manufacturer_reference_rows"] = con.execute("select count(*) from n where manufacturer_rule='manufacturer_reference_v1'").fetchone()[0]
Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])
