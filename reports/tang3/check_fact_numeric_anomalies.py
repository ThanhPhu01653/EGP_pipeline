"""Chỉ đọc (ATTACH READ_ONLY): tìm giá trị numeric của gold.fact_trung_thau mà Decimal .NET (Power BI) không nhận được
(|x| >= 7,9e28, hoặc cần quá 28 chữ số có nghĩa: số chữ số phần nguyên + số chữ số phần thập phân sau khi bỏ số 0 cuối), và giá trị bất thường khác.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tang3/check_fact_numeric_anomalies.py"""
import os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
cfg = g.read_env_file(Path(".env"))
host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
ci = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
               f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres")
con.execute("ATTACH " + g.sql_literal(ci) + " AS pg (TYPE postgres, READ_ONLY)")
q = lambda sql: con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")").fetchall()
COLS = ["so_luong", "don_gia", "gia_tri_uoc_tinh", "gia_don_vi_goc", "so_luong_goc", "base_factor"]
print("kiểu cột:", q("select column_name, data_type, numeric_precision, numeric_scale from information_schema.columns where table_schema='gold' and table_name='fact_trung_thau' and data_type in ('numeric','bigint') order by ordinal_position"))
def digits(c):   # số chữ số có nghĩa cần để biểu diễn đúng
    t = f"abs({c})::text"
    return f"(case when abs({c}) >= 1 then length(split_part({t}, '.', 1)) else 0 end + length(rtrim(split_part({t}, '.', 2), '0')))"
print("\n== cột | dòng | NULL | âm | 0 | max | min | |x|>=7.9e28 | >28 chữ số có nghĩa | max chữ số có nghĩa")
for c in COLS:
    print(c, q(f"""select count(*), count(*) filter (where {c} is null), count(*) filter (where {c} < 0), count(*) filter (where {c} = 0),
        max({c})::text, min({c})::text, count(*) filter (where abs({c}::numeric) >= 7.9e28), count(*) filter (where {digits(c)} > 28), max({digits(c)})
        from gold.fact_trung_thau""")[0])
print("\n== dòng > 28 chữ số có nghĩa hoặc |x| >= 7.9e28 (tối đa 15/cột): source_id | giá trị | price_flag | identity_tier")
for c in COLS:
    rows = q(f"select source_id, {c}::text, price_flag, identity_tier from gold.fact_trung_thau where abs({c}::numeric) >= 7.9e28 or {digits(c)} > 28 order by abs({c}) desc limit 15")
    print(c, len(rows)); [print("  ", r) for r in rows]
print("\n== bất thường khác: giá trị lớn nhất theo cột (top 5): source_id | giá trị | so_luong | don_gia | gia_tri_uoc_tinh | price_flag")
for c in ["don_gia", "so_luong", "gia_tri_uoc_tinh", "gia_don_vi_goc", "so_luong_goc"]:
    print(c); [print("  ", r) for r in q(f"select source_id, {c}::text, so_luong::text, don_gia::text, gia_tri_uoc_tinh::text, price_flag from gold.fact_trung_thau f where f.{c} is not null order by f.{c} desc limit 5")]
print("\n== số dòng |x| >= 1e12 và >= 1e15 theo cột")
for c in COLS:
    print(c, q(f"select count(*) filter (where abs({c}::numeric) >= 1e12), count(*) filter (where abs({c}::numeric) >= 1e15) from gold.fact_trung_thau")[0])
print("\n== số âm (dòng): ", {c: q(f"select count(*) from gold.fact_trung_thau where {c} < 0")[0][0] for c in COLS})

print("\n== ngày: decision_date min/max, dim_thoi_gian min/max, số dòng decision_date < 2000 hoặc > 2027")
print(q("select min(decision_date)::text, max(decision_date)::text, count(*) filter (where decision_date < date '2000-01-01' or decision_date > date '2027-12-31') from gold.fact_trung_thau")[0])
print(q("select min(ngay)::text, max(ngay)::text from gold.dim_thoi_gian")[0])
print("\n== tỷ lệ bất thường: so_luong >= 1e6; gia_tri_uoc_tinh >= 1e12 (dòng)")
print(q("select count(*) filter (where so_luong >= 1e6), count(*) filter (where gia_tri_uoc_tinh >= 1e12), count(*) filter (where so_luong_goc >= 1e9) from gold.fact_trung_thau")[0])
for r in q("select source_id, so_luong::text, don_gia::text, gia_tri_uoc_tinh::text, so_luong_goc::text, price_flag from gold.fact_trung_thau where gia_tri_uoc_tinh >= 1e12 or so_luong >= 1e6 or so_luong_goc >= 1e9 order by gia_tri_uoc_tinh desc nulls last limit 15"): print("  ", r)
