"""So Silver vừa dựng (vd trên Windows) với run mốc `20261123_231420_184449`. CHỈ ĐỌC: không ghi Silver, không ghi gì ngoài stdout.
Cùng Bronze (checkpoint) nên hai lượt phải GIỐNG HỆT. Ba số tổng quát của run mốc (docs/progress.md):
  1.030.452 dòng | identified 64,9383% | 211.876 comparison_key.
Thêm (nếu có --ref): so từng dòng theo source_id trên mọi cột trừ transform_run_id, source_file (khác theo lượt chạy/đường dẫn).

TRƯỚC khi chạy Silver trên Windows, giữ bản sao Silver mốc (Silver chạy lại sẽ ghi đè data\\silver\\equipments):
  Copy-Item data\\silver\\equipments data\\silver_ref_20261123_231420_184449 -Recurse        (PowerShell; bản sao đã có sẵn nếu sandbox đã tạo)
Chạy (PowerShell, tại gốc repo):
  .\\.venv\\Scripts\\python.exe reports\\run_pipeline\\compare_silver.py --ref data\\silver_ref_20261123_231420_184449
Chỉ ba số tổng quát: bỏ --ref. Mã thoát 0 = khớp hết, 1 = có khác biệt, 2 = thiếu dữ liệu.
"""
import argparse
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_ROWS = 1_030_452
EXPECTED_IDENTIFIED_PCT = 64.9383
EXPECTED_KEYS = 211_876
SKIP_COLUMNS = {"transform_run_id", "source_file"}
GROUP = 6                                  # số cột so mỗi truy vấn (giữ RAM thấp)

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def parquet_glob(folder):
    folder = Path(folder)
    if not folder.is_dir():
        raise SystemExit(f"không có thư mục Silver: {folder}")
    if not any(folder.rglob("*.parquet")):
        raise SystemExit(f"không có file .parquet trong {folder}")
    return folder.resolve().as_posix() + "/**/*.parquet"


def lit(text):
    return "'" + text.replace("'", "''") + "'"


def aggregates(con, glob):
    rows, ids, ident, keys, runs, files = con.execute(f"""
        select count(*), count(distinct source_id), count(*) filter (where identity_tier = 'identified'),
               count(distinct comparison_key), count(distinct transform_run_id), count(distinct filename)
        from read_parquet({lit(glob)}, union_by_name = true, filename = true)""").fetchone()
    return {"rows": rows, "distinct_source_id": ids, "identified_rows": ident, "identified_pct": 100 * ident / rows if rows else 0.0,
            "comparison_keys": keys, "run_ids": runs, "files": files}


def check_aggregates(a, expected_rows, expected_pct, expected_keys):
    results = [("số dòng", a["rows"], expected_rows, a["rows"] == expected_rows),
               ("source_id phân biệt = số dòng (không trùng)", a["distinct_source_id"], a["rows"], a["distinct_source_id"] == a["rows"]),
               ("identified %", round(a["identified_pct"], 4), expected_pct, round(a["identified_pct"], 4) == expected_pct),
               ("comparison_key phân biệt", a["comparison_keys"], expected_keys, a["comparison_keys"] == expected_keys),
               ("chỉ một run trong mọi file", a["run_ids"], 1, a["run_ids"] == 1)]
    return results


def compare_columns(con, new_glob, ref_glob):
    """Số dòng khác nhau theo từng cột (join theo source_id), cộng dòng chỉ có ở một phía. Trả (bảng khác biệt theo cột, chỉ_mới, chỉ_ref, số_dòng_chung)."""
    cols_new = [r[0] for r in con.execute(f"describe select * from read_parquet({lit(new_glob)}, union_by_name = true)").fetchall()]
    cols_ref = {r[0] for r in con.execute(f"describe select * from read_parquet({lit(ref_glob)}, union_by_name = true)").fetchall()}
    only_new_cols, only_ref_cols = [c for c in cols_new if c not in cols_ref], sorted(cols_ref - set(cols_new))
    cols = [c for c in cols_new if c in cols_ref and c not in SKIP_COLUMNS and c != "source_id"]
    only_new = con.execute(f"select count(*) from (select source_id from read_parquet({lit(new_glob)}, union_by_name = true)) a "
                           f"anti join (select source_id from read_parquet({lit(ref_glob)}, union_by_name = true)) b using (source_id)").fetchone()[0]
    only_ref = con.execute(f"select count(*) from (select source_id from read_parquet({lit(ref_glob)}, union_by_name = true)) a "
                           f"anti join (select source_id from read_parquet({lit(new_glob)}, union_by_name = true)) b using (source_id)").fetchone()[0]
    diffs, common = {}, None
    for i in range(0, len(cols), GROUP):
        part = cols[i:i + GROUP]
        select_new = ", ".join(f'"{c}"' for c in part)
        agg = ", ".join(f'count(*) filter (where a."{c}" is distinct from b."{c}")' for c in part)
        row = con.execute(f"select count(*), {agg} from (select source_id, {select_new} from read_parquet({lit(new_glob)}, union_by_name = true)) a "
                          f"join (select source_id, {select_new} from read_parquet({lit(ref_glob)}, union_by_name = true)) b using (source_id)").fetchone()
        common = row[0]
        diffs.update(dict(zip(part, row[1:])))
    return diffs, only_new, only_ref, common, only_new_cols, only_ref_cols


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--new", default=str(ROOT / "data" / "silver" / "equipments"), help="thư mục Silver vừa dựng")
    ap.add_argument("--ref", default=None, help="thư mục bản sao Silver mốc để so từng dòng (bỏ qua: chỉ ba số tổng quát)")
    ap.add_argument("--rows", type=int, default=EXPECTED_ROWS)
    ap.add_argument("--identified-pct", type=float, default=EXPECTED_IDENTIFIED_PCT)
    ap.add_argument("--keys", type=int, default=EXPECTED_KEYS)
    ap.add_argument("--memory-limit", default="2GB")
    ap.add_argument("--threads", type=int, default=2)
    args = ap.parse_args(argv)
    new_glob = parquet_glob(args.new)
    con = duckdb.connect()
    con.execute(f"SET memory_limit = {lit(args.memory_limit)}")
    con.execute(f"SET threads = {int(args.threads)}")
    ok = True
    agg = aggregates(con, new_glob)
    print(f"Silver mới: {args.new} ({agg['files']} file)")
    for name, got, want, good in check_aggregates(agg, args.rows, args.identified_pct, args.keys):
        ok &= good
        print(f"  [{'OK ' if good else 'KHÁC'}] {name}: {got:,} | kỳ vọng {want:,}" if isinstance(got, int) else f"  [{'OK ' if good else 'KHÁC'}] {name}: {got} | kỳ vọng {want}")
    if args.ref:
        ref_glob = parquet_glob(args.ref)
        ref_agg = aggregates(con, ref_glob)
        print(f"Silver mốc: {args.ref} ({ref_agg['files']} file, {ref_agg['rows']:,} dòng, {ref_agg['run_ids']} run)")
        diffs, only_new, only_ref, common, cols_new_only, cols_ref_only = compare_columns(con, new_glob, ref_glob)
        print(f"So từng dòng theo source_id: {common:,} dòng chung; chỉ có ở mới {only_new:,}; chỉ có ở mốc {only_ref:,}; "
              f"bỏ qua cột {', '.join(sorted(SKIP_COLUMNS))}")
        if cols_new_only or cols_ref_only:
            print(f"  [KHÁC] khác tập cột: chỉ ở mới {cols_new_only}; chỉ ở mốc {cols_ref_only}")
            ok = False
        bad = {c: n for c, n in diffs.items() if n}
        for c, n in sorted(bad.items(), key=lambda kv: -kv[1]):
            print(f"  [KHÁC] cột {c}: {n:,} dòng khác")
        print(f"  [{'OK ' if not bad and not only_new and not only_ref else 'KHÁC'}] {len(diffs)} cột so; {len(bad)} cột có khác biệt")
        ok &= not bad and not only_new and not only_ref
    print("KẾT QUẢ: " + ("KHỚP HẾT" if ok else "CÓ KHÁC BIỆT"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
