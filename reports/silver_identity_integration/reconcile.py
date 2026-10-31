"""Đối chiếu sau chạy Silver tích hợp identity (chỉ đọc).

Chạy: cd /project && .venv-docker/bin/python reports/silver_identity_integration/reconcile.py <thư_mục_backup>
Ghi: reports/silver_identity_integration/reconcile.json
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import json
import sys
from pathlib import Path

import duckdb

ROOT = project_root()
NEW = ROOT / "data/silver/equipments"
OLD = Path(sys.argv[1])
OUT = ROOT / "reports/silver_identity_integration/reconcile.json"
SUMMARY = json.loads((ROOT / "reports/identity_profile/summary.json").read_text(encoding="utf-8"))
con = duckdb.connect()
con.execute(f"create view n as select * from read_parquet('{Path(NEW).as_posix()}/**/*.parquet')")
con.execute(f"create view o as select * from read_parquet('{Path(OLD).as_posix()}/**/*.parquet')")
q = lambda sql: con.sql(sql).fetchall()
res = {}

res["rows"] = {"new": q("select count(*) from n")[0][0], "old": q("select count(*) from o")[0][0],
               "new_files": q("select count(distinct source_chunk) from n")[0][0]}
res["origin_changed"] = {
    "total_changed": q("""select count(*) from n join o using (source_chunk, source_line)
        where n.origin_status is distinct from o.origin_status
           or n.origin_standard is distinct from o.origin_standard""")[0][0],
    "status_changed": q("""select count(*) from n join o using (source_chunk, source_line)
        where n.origin_status is distinct from o.origin_status""")[0][0],
    "transitions": q("""select o.origin_status, n.origin_status, count(*) from n join o using (source_chunk, source_line)
        where n.origin_status is distinct from o.origin_status group by 1,2 order by 3 desc"""),
    "join_rows": q("select count(*) from n join o using (source_chunk, source_line)")[0][0],
}
res["manufacturer_status"] = dict(q("select manufacturer_status, count(*) from n group by 1"))
res["model_status"] = dict(q("select model_status, count(*) from n group by 1"))
res["summary_json_manufacturer"] = SUMMARY["manufacturer"]["status_rows"]
res["summary_json_model"] = SUMMARY["model_status_rows"]
res["tier"] = [(t, c, round(c / res["rows"]["new"] * 100, 4)) for t, c in
               q("select identity_tier, count(*) from n group by 1 order by 2 desc")]
res["accepted_present_rows"] = q("select count(*) from n where manufacturer_status='accepted' and model_status='present'")[0][0]
res["accepted_present_by_unit_status"] = q("""select unit_status, count(*) from n
    where manufacturer_status='accepted' and model_status='present' group by 1 order by 2 desc""")
res["pending_check"] = q("""select manufacturer_status, count(*) from n where identity_tier='pending' group by 1""")
res["comparison_key_null_when_not_identified"] = q(
    "select count(*) from n where (identity_tier='identified') != (comparison_key is not null)")[0][0]
res["kr"] = {
    "rows_by_tier": q("select identity_tier, count(*) from n where model_match_key='kr' group by 1"),
    "keys": q("select comparison_key, count(*) from n where model_match_key='kr' and comparison_key is not null group by 1 order by 2 desc"),
    "mpv_rows_by_tier": q("select identity_tier, count(*) from n where model_match_key='kr' and manufacturer_key like 'nhựa y tế%' group by 1"),
}
res["distinct_comparison_keys"] = q("select count(distinct comparison_key) from n")[0][0]
res["pipe_in_model_key_identified"] = q("select count(*) from n where identity_tier='identified' and model_match_key like '%|%'")[0][0]
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
