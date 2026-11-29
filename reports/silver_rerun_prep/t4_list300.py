"""Mục 4a: 300 tên thiết bị (equipment_name đã làm sạch) phổ biến nhất đang 'Chưa phân loại' (product_group_source = unclassified). Chỉ đọc."""
from common import *
con = connect()
tot = con.execute("select count(*) from silver where product_group_source='unclassified'").fetchone()[0]
rows = con.execute("""select equipment_name, count(*) c, count(*) filter (where identity_tier='identified') ci, any_value(hs_code_raw) from silver
                      where product_group_source='unclassified' group by 1 order by 2 desc limit 300""").fetchall()
acc = 0; lines = [f"# 300 tên phổ biến nhất đang Chưa phân loại (tổng dòng unclassified {tot:,})\n", "| # | tên (equipment_name) | dòng | identified | cộng dồn % |", "|---|---|---|---|---|"]
for i, (n, c, ci, hs) in enumerate(rows, 1):
    acc += c; lines.append(f"| {i} | {(n or "(thiếu tên)")[:90]} | {c} | {ci} | {100*acc/tot:.1f} |")
(OUT / "t4_unclassified_top300.md").write_text("\n".join(lines), encoding="utf-8")
nd = con.execute("select count(distinct equipment_name) from silver where product_group_source='unclassified'").fetchone()[0]
print("tong", tot, "tên phân biệt", nd, "300 tên đầu phủ", f"{100*acc/tot:.1f}%")
