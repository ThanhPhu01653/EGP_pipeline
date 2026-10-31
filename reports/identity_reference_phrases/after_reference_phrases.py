"""Sau khi chạy lại Silver: thống kê cụm tham chiếu đã áp (chỉ đọc).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_reference_phrases/after_reference_phrases.py
Ghi reports/identity_reference_phrases/after_*.csv và after_summary.json.
Model: tính lại bằng identity.model_status trên các giá trị `model` khác nhau (Silver không lưu model_rule).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv
import json
import sys
from pathlib import Path

import duckdb

from equipment_normalization import identity  # noqa: E402

ROOT = project_root()
OUT = ROOT / "reports" / "identity_reference_phrases"
NEW = ROOT / "data/silver/equipments"
OLD = ROOT / "data/silver/equipments_backup_20261031"
identity.load_rules()
con = duckdb.connect()
con.execute(f"create view n as select * from read_parquet('{Path(NEW).as_posix()}/**/*.parquet')")
con.execute(f"create view o as select source_chunk, source_line, identity_tier, manufacturer_status, model_status from read_parquet('{Path(OLD).as_posix()}/**/*.parquet')")
con.execute("create table j as select n.manufacturer_raw, n.model, n.model_status, n.manufacturer_status, n.manufacturer_rule, n.identity_tier, "
            "o.identity_tier o_tier, o.manufacturer_status o_mstatus, o.model_status o_model_status from n join o using (source_chunk, source_line)")


def esc(x):
    return (x or "").replace("\r", "\\r").replace("\n", "\\n")


summary = {}
# --- hãng
mrows = con.execute("select manufacturer_raw, count(*), sum((o_tier='identified')::int), sum((o_tier='pending')::int), sum((identity_tier='pending')::int), sum((identity_tier='unidentified')::int) "
                    "from j where manufacturer_rule='manufacturer_reference_v1' group by 1 order by 2 desc").fetchall()
with (OUT / "after_manufacturer_reference_values.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["manufacturer_raw", "rows", "old_tier_identified", "old_tier_pending", "new_tier_pending", "new_tier_unidentified"])
    for r in mrows:
        w.writerow([esc(r[0]), *r[1:]])
summary["manufacturer_reference_rows"] = sum(r[1] for r in mrows)
summary["manufacturer_reference_distinct_values"] = len(mrows)
summary["manufacturer_reference_old_identified_rows"] = sum(r[2] for r in mrows)
summary["manufacturer_reference_new_tier"] = {
    "pending": sum(r[4] for r in mrows), "unidentified": sum(r[5] for r in mrows)}
# --- model
models = con.execute("select model, count(*), sum((o_tier='identified')::int), sum((o_model_status='present')::int) from j where model is not null group by 1").fetchall()
ref_id = identity.IDENTITY_RULES["model_rule_ids"]["reference"]
ref_rows, ref_values, ref_old_identified, ref_old_present = 0, [], 0, 0
for value, n, old_id, old_present in models:
    if identity.model_status(value)["model_rule"] == ref_id:
        ref_rows += n
        ref_old_identified += old_id
        ref_old_present += old_present
        ref_values.append((value, n, old_id, old_present))
ref_values.sort(key=lambda x: -x[1])
with (OUT / "after_model_reference_values.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model", "rows", "old_tier_identified", "old_model_status_present"])
    for v, n, a, b in ref_values:
        w.writerow([esc(v), n, a, b])
summary["model_reference_rows"] = ref_rows
summary["model_reference_distinct_values"] = len(ref_values)
summary["model_reference_old_identified_rows"] = ref_old_identified
summary["model_reference_old_present_rows"] = ref_old_present
summary["model_status_new"] = dict(con.execute("select model_status, count(*) from n group by 1").fetchall())
# "Mua tại Việt Nam" còn lại (cụm đã bỏ vì bắt nhầm tên hãng thật)
summary["mua_tai_rows_manufacturer_not_flagged"] = con.execute(
    "select count(*) from j where lower(manufacturer_raw) like '%mua tại%' and manufacturer_rule <> 'manufacturer_reference_v1'").fetchone()[0]
summary["mua_tai_rows_model_not_flagged"] = sum(
    n for v, n, *_ in models if v and "mua tại" in v.lower() and identity.model_status(v)["model_rule"] != ref_id)
(OUT / "after_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=1))
