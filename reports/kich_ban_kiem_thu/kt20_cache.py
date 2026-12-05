"""Dựng bộ nhớ đệm CHỈ ĐỌC cho kiem_thu_20.py: sao chép các cột cần thiết của Gold (PostgreSQL, ATTACH READ_ONLY) và Silver (Parquet) vào
logs/kt20_cache.duckdb. Không ghi vào Gold, Silver, src, config, sql.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kt20_cache.py"""
import os
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports" / "powerbi_check"))
CACHE = ROOT / "logs" / "kt20_cache.duckdb"


def main():
    import pgq                                  # kết nối PostgreSQL chỉ đọc (cùng cách các script đáp án khác)
    if CACHE.exists():
        CACHE.unlink()
    out = duckdb.connect(str(CACHE))
    out.execute("SET memory_limit='1GB'")
    out.execute("SET threads=1")
    out.execute("LOAD postgres")
    out.execute(f"ATTACH {pgq.g.sql_literal(pgq.ci)} AS pg (TYPE postgres, READ_ONLY)")
    out.execute("""create table fact as
        select f.fact_id, f.source_id, t.ngay, f.product_key, f.don_gia::double don_gia, f.price_flag, f.base_unit, f.gia_don_vi_goc::double gia,
               f.buyer_key, f.ma_tbmt
        from pg.gold.fact_trung_thau f join pg.gold.dim_thoi_gian t on t.date_key = f.date_key""")
    out.execute("create table sp as select product_key, ma_loai_hang, ten_hien_thi, ten_hang, base_unit from pg.gold.dim_san_pham")
    out.execute("create table lh as select ma_loai_hang, ten_loai_hang, nhom_hang from pg.gold.dim_loai_hang")
    out.execute("create table tc as select * from pg.gold.v_tra_cuu_loai_hang")
    silver = (ROOT / "data" / "silver" / "equipments").as_posix() + "/**/*.parquet"
    out.execute(f"""create table silver as
        select source_id, equipment_name_raw name_raw, unit_raw, unit_standard, manufacturer_raw, model_raw, specification_raw,
               published_date, unit_price::double unit_price_s, transform_run_id
        from read_parquet('{silver}')""")
    for t in ("fact", "sp", "lh", "tc", "silver"):
        print(t, out.execute(f"select count(*) from {t}").fetchone()[0])
    out.close()


if __name__ == "__main__":
    main()
