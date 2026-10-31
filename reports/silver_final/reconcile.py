"""Đối chiếu Silver mới với bản sao lưu (CHỈ ĐỌC). Dùng: python reconcile.py NEW_DIR OLD_DIR OUT_JSON [only_chunk]"""
from pathlib import Path
import json, sys
import duckdb
new_dir, old_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
chunk = sys.argv[4] if len(sys.argv) > 4 else None
con = duckdb.connect()
flt = f"where source_chunk='{chunk}'" if chunk else ""
con.execute(f"create view n as select * from read_parquet('{Path(new_dir).as_posix()}/**/*.parquet', union_by_name=true) {flt}")
con.execute(f"create view o as select * from read_parquet('{Path(old_dir).as_posix()}/**/*.parquet', union_by_name=true) {flt}")
ncols = [r[0] for r in con.execute("describe n").fetchall()]; ocols = [r[0] for r in con.execute("describe o").fetchall()]
shared = [c for c in ncols if c in ocols and c not in ("transform_run_id", "source_file")]
R = {"new_only_columns": [c for c in ncols if c not in ocols], "old_only_columns": [c for c in ocols if c not in ncols],
     "rows_new": con.execute("select count(*) from n").fetchone()[0], "rows_old": con.execute("select count(*) from o").fetchone()[0]}
R["same_ids"] = con.execute("select count(*) from n join o using (source_id)").fetchone()[0]
sel = ", ".join(f"count(*) filter (where n.{c} is distinct from o.{c}) as \"{c}\"" for c in shared if c != "source_id")
row = con.execute(f"select {sel} from n join o using (source_id)").fetchone()
R["rows_differing_by_column"] = {c: int(v) for c, v in zip([c for c in shared if c != "source_id"], row) if v}
R["unchanged_columns"] = [c for c, v in zip([c for c in shared if c != "source_id"], row) if not v]
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(R, ensure_ascii=False, indent=1, default=str))
