"""task_0812_chuan_hoa_nfc.md: đếm giá trị và dòng fact có chuỗi KHÁC dạng NFC ở mọi cột chữ của các bảng chiều Gold (PostgreSQL 18: `IS NFC NORMALIZED`).
Dùng:  PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/nfc_0812/do_nfc.py <schema> [nhãn]
schema = gold (Gold đang chạy) hoặc gold_staging (lượt dựng sample/đang dựng). Ghi reports/nfc_0812/do_nfc_<nhãn>.md. Chỉ đọc."""
import sys
from pathlib import Path

import pgq

schema = sys.argv[1] if len(sys.argv) > 1 else "gold"
label = sys.argv[2] if len(sys.argv) > 2 else schema
OUT = Path(__file__).resolve().parent
# bảng chiều -> (khóa, cách nối sang fact: số dòng fact của từng giá trị)
DIMS = {
    "dim_hang": ("manufacturer_id", "select manufacturer_id k, count(*) n from {s}.fact_trung_thau group by 1"),
    "dim_san_pham": ("product_key", "select product_key k, count(*) n from {s}.fact_trung_thau group by 1"),
    "dim_loai_hang": ("loai_hang_key", "select p.loai_hang_key k, count(*) n from {s}.fact_trung_thau f join {s}.dim_san_pham p using (product_key) group by 1"),
    "dim_nhom_hang": ("group_key", "select group_key k, count(*) n from {s}.fact_trung_thau group by 1"),
    "dim_don_vi_mua": ("buyer_key", "select buyer_key k, count(*) n from {s}.fact_trung_thau group by 1"),
}
lines = [f"# Đo NFC trên schema `{schema}` ({label})", "", "| bảng | cột | giá trị khác NFC | dòng fact | tổng giá trị |", "|---|---|---:|---:|---:|"]
total = 0
for dim, (key, factsql) in DIMS.items():
    try:
        _, cols = pgq.q(f"select column_name from information_schema.columns where table_schema='{schema}' and table_name='{dim}' and data_type='text' order by ordinal_position")
    except Exception as e:
        lines.append(f"| {dim} | (lỗi {e}) | | | |")
        continue
    if not cols:
        lines.append(f"| {dim} | (không có bảng hoặc không có cột chữ) | | | |")
        continue
    for (c,) in cols:
        sql = (f"with fx as ({factsql.format(s=schema)}) select count(*) filter (where d.\"{c}\" is not null and not (d.\"{c}\" is nfc normalized)), "
               f"coalesce(sum(fx.n) filter (where d.\"{c}\" is not null and not (d.\"{c}\" is nfc normalized)),0), count(*) from {schema}.{dim} d left join fx on fx.k = d.{key}")
        _, r = pgq.q(sql)
        bad, rows, n = r[0]
        total += bad
        lines.append(f"| {dim} | {c} | {bad} | {rows} | {n} |")
lines += ["", f"Tổng giá trị khác NFC: {total}"]
(OUT / f"do_nfc_{label}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
