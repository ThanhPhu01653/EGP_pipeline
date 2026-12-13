"""Dựng bảng làm việc cho task tên hiển thị v2 (06/12) trong data/work_display_0612.duckdb (data/ không commit): Gold hiện hành (PostgreSQL, CHỈ ĐỌC) + Silver hiện hành.
Bảng:
  g_hang(manufacturer_id, manufacturer_key, ten_hien_thi, ten_goc_pho_bien, so_cach_ghi_goc, n_fact): dim_hang của Gold + số dòng fact.
  g_sp(product_key, comparison_key, manufacturer_key, ten_thiet_bi, model_goc, ten_hien_thi, ma_loai_hang, ti_le_model_nhieu_ma, n_fact): dim_san_pham của Gold + số dòng fact.
  hang_raw(manufacturer_key, manufacturer_raw, n, nhieu_hang): các cách ghi hãng gốc của hãng accepted trong Silver (nhieu_hang = cờ manufacturer_nhieu_hang).
  name_rows(comparison_key, name_raw, model_mode, n): tên gốc theo sản phẩm identified (đầu vào của display_names.product_display_names).
  model_flags(comparison_key, model_raw_mode, r_nhieu_ma, r_mo_ta): model gốc nhiều nhất và tỷ lệ dòng mang cờ model_nhieu_ma / model_mo_ta.
  meta(k, v).
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/display_names_v2/build_work.py   (DuckDB 1GB, 1 luồng)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports" / "powerbi_check"))
import pgq   # noqa: E402  (ATTACH READ_ONLY vào PostgreSQL gold)
import gold_load as g   # noqa: E402

WORK = ROOT / "data" / "work_display_0612.duckdb"


def main():
    if WORK.exists():
        WORK.unlink()
    con = pgq.con
    con.execute("ATTACH " + g.sql_literal(WORK.as_posix()) + " AS w")
    con.execute("create table w.g_hang as select * from postgres_query('pg', $$select h.manufacturer_id, h.manufacturer_key, h.ten_hien_thi, h.ten_goc_pho_bien, h.so_cach_ghi_goc, count(f.*) n_fact "
                "from gold.dim_hang h left join gold.fact_trung_thau f on f.manufacturer_id = h.manufacturer_id group by 1, 2, 3, 4, 5$$)")
    con.execute("create table w.g_sp as select * from postgres_query('pg', $$select p.product_key, p.comparison_key, p.manufacturer_key, p.ten_thiet_bi, p.model_goc, p.ten_hien_thi, p.ma_loai_hang, p.ti_le_model_nhieu_ma, count(f.*) n_fact "
                "from gold.dim_san_pham p left join gold.fact_trung_thau f on f.product_key = p.product_key group by 1, 2, 3, 4, 5, 6, 7, 8$$)")
    print("Gold:", con.execute("select (select count(*) from w.g_hang), (select sum(n_fact) from w.g_hang), (select count(*) from w.g_sp), (select sum(n_fact) from w.g_sp)").fetchone(), flush=True)
    con.execute("SET threads=1")
    files = g.select_silver_files(g.SILVER_DIR)
    paths = ", ".join(g.sql_literal(Path(f).as_posix()) for f in files)
    con.execute(f"create or replace temp view silver as select source_id, equipment_name_raw, model_raw, manufacturer_raw, manufacturer_key, manufacturer_status, comparison_key, identity_tier, "
                f"manufacturer_nhieu_hang, model_nhieu_ma, model_mo_ta, transform_run_id from read_parquet([{paths}], union_by_name=true)")
    con.execute("""create table w.hang_raw as select manufacturer_key, manufacturer_raw, count(*) n, bool_or(coalesce(manufacturer_nhieu_hang, false)) nhieu_hang
                   from silver where manufacturer_status = 'accepted' and manufacturer_key is not null group by 1, 2""")
    con.execute(f"""create table w.model_t as {g.mode_sql('silver', 'comparison_key', 'model_raw', "identity_tier = 'identified'")}""")
    con.execute("""create table w.name_rows as
        select s.comparison_key, s.equipment_name_raw name_raw, m.v model_mode, count(*) n from silver s left join w.model_t m on m.k = s.comparison_key
        where s.identity_tier = 'identified' and s.equipment_name_raw is not null and trim(s.equipment_name_raw) <> '' group by 1, 2, 3 order by 1, 2""")
    con.execute("""create table w.model_flags as
        select s.comparison_key, m.v model_raw_mode, avg(case when s.model_nhieu_ma then 1.0 else 0.0 end) r_nhieu_ma, avg(case when s.model_mo_ta then 1.0 else 0.0 end) r_mo_ta
        from silver s left join w.model_t m on m.k = s.comparison_key where s.identity_tier = 'identified' group by 1, 2""")
    con.execute("drop table w.model_t")
    runs = [r[0] for r in con.execute("select distinct transform_run_id from silver").fetchall()]
    con.execute("create table w.meta(k varchar, v varchar)")
    con.execute("insert into w.meta values ('silver_run', ?), ('files', ?)", [",".join(runs), str(len(files))])
    for t in ("hang_raw", "name_rows", "model_flags"):
        print(t, con.execute(f"select count(*) from w.{t}").fetchone()[0], flush=True)
    print("silver run:", runs)


if __name__ == "__main__":
    main()
