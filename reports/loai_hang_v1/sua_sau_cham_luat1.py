"""Việc 2 của Task 07/12: luật lệch giá (luật 1 của loại hàng v7) bỏ qua cặp có đơn vị gốc là bao bì.
Đo TRƯỚC (không bỏ qua) và SAU (bỏ qua `gold_load.packaging_units()`) trên cùng Silver (data/work_loai_hang_0612.duckdb) và cùng catalog hiện hành.
Dùng đúng hàm của gold_load/loai_hang_gia, không viết lại luật. Ghi: sua_sau_cham_luat1.md, sua_sau_cham_luat1_duoc_giu.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/sua_sau_cham_luat1.py"""
import collections

import gold_load as g
import loai_hang_gia as G
from v7_common import *

RATIO = g.PRICE_OUTLIER_RATIO
con = connect()
prods = products(con)                      # {key: (ten_hien_thi, hang, model_goc, base_unit, n_rows, n_clean)}
res = classify_all(L.default_catalog(ROOT), prods)
assigned = {k: v.ma_loai_hang for k, v in res.items() if v.ma_loai_hang}
stats, pair_row, _ = G.price_stats(con, assigned, "select comparison_key, base_unit, gia from clean")
skip = g.packaging_units()
before = {m.comparison_key: m for m in G.find_mismatches(stats, pair_row, RATIO)}
after = {m.comparison_key: m for m in G.find_mismatches(stats, pair_row, RATIO, skip_units=skip)}
kept = {k: m for k, m in before.items() if k not in after}
assert set(after) <= set(before)


def tally(ms):
    keys = list(ms)
    return len(keys), sum(prods[k][4] for k in keys), len({ms[k].ma_loai_hang for k in keys})


tb, ta, tk = tally(before), tally(after), tally(kept)
by_unit = collections.Counter(prods[k][3] for k in kept)
by_lh = collections.Counter(m.ma_loai_hang for m in kept.values())
rows = [{"comparison_key": k, "ma_loai_hang": m.ma_loai_hang, "don_vi_goc": m.base_unit, "ten_hien_thi": prods[k][0], "hang": prods[k][1], "so_dong": prods[k][4], "ty_so": round(m.ratio, 3)} for k, m in kept.items()]
wr(OUT / "sua_sau_cham_luat1_duoc_giu.csv", sorted(rows, key=lambda r: (r["ma_loai_hang"], r["comparison_key"])))

# 7. các ca chủ dự án chấm "loại đúng" (D) trong mẫu v7 vẫn phải bị loại; các ca "loại oan" (S) có đơn vị bao bì phải được giữ
cham = rd(OUT / "v7_lech_gia_sample_cham.csv")
lab = [c for c in cham[0] if c.startswith("nhan")][0]
lines, bad = [], 0
for c in cham:
    k, n = c["comparison_key"], c[lab].strip()
    out = "vẫn bị loại" if k in after else ("được giữ" if k in kept else "không thuộc luật 1 nữa")
    ok = (n == "D" and k in after) or (n == "S" and k in kept) or n == "?"
    bad += not ok
    lines.append(f"| {c['stt']} | {c['ma_loai_hang']} | {c['don_vi_goc']} | {n} | {out} | {'đạt' if ok else 'KHÔNG ĐẠT'} |")
RUN = con.execute("select v from meta where k='silver_run'").fetchone()[0]
md = [f"# Việc 2 (task ngày 07/12): luật lệch giá bỏ qua đơn vị bao bì",
      f"Silver run của bảng làm việc: {RUN}. Ngưỡng {RATIO}; cách tính trung vị cặp: theo dòng. Đơn vị bao bì bỏ qua (`gold_load.packaging_units()`, {len(skip)} đơn vị): {', '.join(sorted(skip))}.",
      "", "| | sản phẩm | dòng | loại hàng |", "|---|---:|---:|---:|",
      f"| Trước (luật v7 cũ) | {tb[0]} | {tb[1]} | {tb[2]} |", f"| Sau (bỏ qua bao bì) | {ta[0]} | {ta[1]} | {ta[2]} |", f"| Được giữ lại | {tk[0]} | {tk[1]} | {tk[2]} |", "",
      "Được giữ lại theo đơn vị gốc: " + ", ".join(f"{u} {n}" for u, n in by_unit.most_common()),
      "", "Được giữ lại theo loại hàng (đầu bảng): " + ", ".join(f"{m} {n}" for m, n in by_lh.most_common(15)), "",
      "## 20 ca đã chấm trong v7_lech_gia_sample_cham.csv (D = loại đúng, S = loại oan, ? = chưa rõ)", "",
      "| stt | loại hàng | đơn vị | nhãn | sau sửa | kết quả |", "|---|---|---|---|---|---|", *lines, "", f"Số ca không đạt: {bad}"]
(OUT / "sua_sau_cham_luat1.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
