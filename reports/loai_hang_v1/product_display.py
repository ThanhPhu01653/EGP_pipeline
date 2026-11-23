"""Tên hiển thị sản phẩm (chỉ mô phỏng, làm ở Gold): luật làm sạch đã duyệt = clean_display_name(mode='join_short') của reports/silver_rerun_prep/t1_display_name.py
(bỏ nháy đầu, gạch đầu dòng, số thứ tự, mã catalogue trùng model; NỐI dòng tiêu đề ngắn; GIỮ tên hóa chất bắt đầu bằng số).
Đại diện của sản phẩm = tên đã làm sạch xuất hiện nhiều nhất; HÒA thì theo thứ tự chữ (đã duyệt; thay luật 'tên ngắn hơn'). Báo trước/sau trên 30 sản phẩm nhiều dòng nhất."""
import sys, importlib.util, collections
from common import *
sys.argv = ["t1", "join_short"]
spec = importlib.util.spec_from_file_location("t1_display_name", ROOT / "reports" / "silver_rerun_prep" / "t1_display_name.py")
t1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(t1)
src = f"read_parquet('{SILVER}/**/*.parquet', union_by_name=true)"
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
cur = con.execute(f"""select comparison_key, equipment_name_raw, model_raw, count(*) from {src}
    where identity_tier='identified' and equipment_name_raw is not null and trim(equipment_name_raw) <> '' group by 1,2,3""")
names = collections.defaultdict(collections.Counter); raw_c = collections.defaultdict(collections.Counter); total = collections.Counter()
while True:
    chunk = cur.fetchmany(100000)
    if not chunk: break
    for k, n, m, c in chunk:
        names[k][t1.clean_display_name(n, m, mode="join_short")[0] or n] += c; raw_c[k][n] += c; total[k] += c
def pick(counter): return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
before = {k: pick(v) for k, v in raw_c.items()}           # hiện tại: tên gốc nhiều nhất, hòa theo thứ tự chữ
after = {k: pick(v) for k, v in names.items()}
chg = [k for k in after if after[k] != before[k] and " ".join(after[k].split()) != " ".join(before[k].split())]
L = ["# Tên hiển thị sản phẩm: trước/sau (mô phỏng, chưa ghi Gold)\n",
     f"Luật: `clean_display_name(join_short)` rồi chọn tên làm sạch nhiều nhất, hòa theo thứ tự chữ. Sản phẩm identified: {len(after):,}; đổi tên hiển thị: {len(chg):,} ({100*len(chg)/len(after):.1f}%), "
     f"chiếm {sum(total[k] for k in chg):,} dòng.\n", "\n## 30 sản phẩm nhiều dòng nhất\n\n| dòng | trước (tên gốc nhiều nhất) | sau | đổi? |\n|---|---|---|---|"]
for k, c in total.most_common(30):
    L.append(f"| {c:,} | {before[k][:70]!r} | {after[k][:70]!r} | {'có' if k in set(chg) else 'không'} |")
L.append("\n## 20 sản phẩm ĐỔI tên có nhiều dòng nhất (để thấy luật tác động ở đâu)\n\n| dòng | trước | sau |\n|---|---|---|")
for k in sorted(chg, key=lambda k: -total[k])[:20]:
    L.append(f"| {total[k]:,} | {before[k][:75]!r} | {after[k][:75]!r} |")
L.append("\nHòa theo thứ tự chữ thay vì 'tên ngắn hơn': đã duyệt 23/11 (luật ngắn hơn đổi nghĩa ở nhiều ca, xem `reports/silver_rerun_prep/REPORT.md` mục 1).")
(OUT / "product_display_30.md").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
