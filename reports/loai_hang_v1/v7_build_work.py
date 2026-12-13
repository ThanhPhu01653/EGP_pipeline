"""Dựng bảng làm việc v7 từ Silver HIỆN HÀNH (không dùng lại bảng 23/11) trong data/work_loai_hang_0612.duckdb (data/ không commit).
Dùng đúng hàm của gold_load (tên hiển thị sản phẩm/hãng, dòng sạch, cờ giá) để số đo khớp Gold, không viết lại luật.
Bảng:
  prod(comparison_key, manufacturer_key, hang, model_goc, base_unit, n_rows, n_clean, ten_hien_thi): 1 dòng / sản phẩm identified; n_rows = số dòng identified, n_clean = số dòng sạch.
  clean(comparison_key, base_unit, gia, published_date): mọi dòng sạch (price_flag = 'none', base_unit, giá theo đơn vị gốc > 0).
  meta(k, v): silver_run, số dòng Silver, số dòng identified, số sản phẩm.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/loai_hang_v1/v7_build_work.py   (DuckDB 1GB, 1 luồng)"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import gold_load as g   # noqa: E402

WORK = ROOT / "data" / "work_loai_hang_0612.duckdb"


def main():
    if WORK.exists():
        WORK.unlink()
    con = duckdb.connect(str(WORK))
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    files = g.select_silver_files(g.SILVER_DIR)
    g.make_silver_view(con, "silver", files)
    runs = [r[0] for r in con.execute("select distinct transform_run_id from read_parquet([" + ", ".join(g.sql_literal(Path(f).as_posix()) for f in files) + "], union_by_name=true)").fetchall()]
    n_silver, n_ident = con.execute("select count(*), count(*) filter (where identity_tier = 'identified') from silver").fetchone()
    print("silver:", len(files), "file, run", runs, "|", n_silver, "dòng,", n_ident, "identified", flush=True)

    con.execute(f"create table clean as {g.clean_price_rows_sql()}")
    print("clean:", con.execute("select count(*) from clean").fetchone()[0], flush=True)

    display = g.product_display_name_map(con)
    print("tên hiển thị:", len(display), flush=True)
    hang_names = g.manufacturer_display_names(con, g.load_manufacturer_overrides(g.MANUFACTURER_OVERRIDES_CSV), g.bare_name_checker())
    con.execute(f"""create table model_t as {g.mode_sql('silver', 'comparison_key', 'model_raw', "identity_tier = 'identified'")}""")
    con.execute("""create table prod0 as
        select s.comparison_key, any_value(s.manufacturer_key) manufacturer_key, any_value(s.base_unit) base_unit, count(*) n_rows
        from silver s where s.identity_tier = 'identified' group by 1""")
    import pyarrow as pa
    con.register("disp", pa.table({"k": list(display), "v": list(display.values())}))
    con.register("hn", pa.table({"k": list(hang_names), "v": list(hang_names.values())}))
    con.execute("""create table prod as
        select p.comparison_key, p.manufacturer_key, coalesce(h.v, p.manufacturer_key) hang, m.v model_goc, p.base_unit, p.n_rows,
               coalesce(c.n, 0) n_clean, d.v ten_hien_thi
        from prod0 p left join disp d on d.k = p.comparison_key left join hn h on h.k = p.manufacturer_key
             left join model_t m on m.k = p.comparison_key
             left join (select comparison_key, count(*) n from clean group by 1) c on c.comparison_key = p.comparison_key""")
    con.execute("drop table prod0")
    con.execute("drop table model_t")
    con.execute("create table meta(k varchar, v varchar)")
    con.execute("insert into meta values ('silver_run', ?), ('silver_rows', ?), ('identified_rows', ?), ('products', ?), ('files', ?)",
                [",".join(runs), str(n_silver), str(n_ident), str(con.execute("select count(*) from prod").fetchone()[0]), str(len(files))])
    print(con.execute("select count(*), sum(n_rows), sum(n_clean), count(ten_hien_thi) from prod").fetchone())
    print("flags:", g.expected_price_flag_counts(con))


if __name__ == "__main__":
    main()
