"""A1 (task 29/11 phần 3): kiểm giả thuyết lỗi import Power BI do numeric(p,s) không vừa System.Decimal. CHỈ ĐỌC (ATTACH READ_ONLY).
Quy tắc Npgsql (Power BI Desktop dùng Npgsql 4.0.17): PostgreSQL gửi mỗi giá trị kèm scale hiển thị của CỘT (numeric(38,15) -> luôn 15 chữ số thập phân, kể cả số 0 đệm);
System.Decimal là số nguyên 96 bit (tối đa 79.228.162.514.264.337.593.543.950.335) chia 10^scale, scale <= 28. Giá trị nào có |x| * 10^scale >= 2^96 thì Npgsql ném OverflowException
(\"Numeric value does not fit in a System.Decimal\"). Script đếm, theo từng cột numeric của MỌI bảng/view trong schema đích, số dòng vi phạm quy tắc đó.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/numeric_scale_check.py [schema=gold]"""
import os, sys
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import gold_load as g
SCHEMA = sys.argv[1] if len(sys.argv) > 1 else "gold"
LIMIT = 2 ** 96                                   # 79228162514264337593543950336
cfg = g.read_env_file(g.ROOT / ".env")
ci = " ".join([f"host={g.libpq_quote(os.environ.get('PGHOST') or cfg.get('PGHOST') or 'localhost')}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
               f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1"); con.execute("LOAD postgres")
con.execute("ATTACH " + g.sql_literal(ci) + " AS pg (TYPE postgres, READ_ONLY)")
q = lambda sql: con.execute("select * from postgres_query('pg', " + g.sql_literal(sql) + ")").fetchall()
cols = q(f"""select c.table_name, t.table_type, c.column_name, c.numeric_precision, c.numeric_scale
             from information_schema.columns c join information_schema.tables t using (table_schema, table_name)
             where c.table_schema = '{SCHEMA}' and c.data_type = 'numeric' order by 1, c.ordinal_position""")
print(f"{SCHEMA}: {len(cols)} cột numeric")
print("bảng | loại | cột | numeric(p,s) | dòng không NULL | |x|*10^s >= 2^96 (Npgsql lỗi) | max |x| | số chữ số có nghĩa > 28")
total = 0
for table, ttype, col, prec, scale in cols:
    s = scale if scale is not None else 0
    n_nonnull, bad, mx = q(f"select count({col}), count(*) filter (where abs({col}) * power(10::numeric, {s}) >= {LIMIT}::numeric), max(abs({col}))::text from {SCHEMA}.{table}")[0]
    total += bad
    print(f"{table} | {ttype} | {col} | numeric({prec},{scale}) | {n_nonnull:,} | {bad:,} | {mx} | scale>28: {'CÓ' if s > 28 else 'không'}")
print("TỔNG dòng-cột vi phạm:", total)
