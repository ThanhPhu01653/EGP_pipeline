"""Pha 2, mục 4 và 6a: liệt kê MỌI giá trị (hãng, model) bị cụm tham chiếu MỚI bắt ('mua tại' có cờ chi_khi_chiem_phan_chinh, 'chi tiết theo', 'theo biểu') mà bộ luật cũ không bắt,
để soát bắt nhầm. Ghi reference_new_values.csv (mọi giá trị, cụm bắt, số dòng, kết quả cũ/mới) và reference_new_summary.json. Chạy trên Silver run mốc."""
import json
from collections import defaultdict

from common import *
from equipment_normalization import identity
from variants import variant

con = connect()
vals = {}
for col in ("manufacturer", "model"):
    for v, n, ni in con.execute(f"select {col}, count(*), count(*) filter (where identity_tier = 'identified') from s where {col} is not null group by 1").fetchall():
        vals[(col, v)] = (n, ni)


def status(col, v):
    if col == "manufacturer":
        d = identity.manufacturer_key(v)
        return d["manufacturer_rule"] == "manufacturer_reference_v1", d["manufacturer_reason"].split("'")[1] if d["manufacturer_rule"] == "manufacturer_reference_v1" else ""
    d = identity.model_status(v)
    return d["model_rule"] == "model_reference_v1", d["model_reason"].split("'")[1] if d["model_rule"] == "model_reference_v1" else ""


off_all = ("item4_mua_tai", "item6a_cum_tham_chieu")
old = {}
with variant(off_all):
    for (col, v) in vals:
        old[(col, v)] = status(col, v)
by_item = defaultdict(lambda: [0, 0, 0])
rows = []
with variant(()):
    for (col, v), (n, ni) in vals.items():
        new = status(col, v)
        if new[0] and not old[(col, v)][0]:
            rows.append((col, v[:200].replace("\n", " "), new[1], n, ni))
            b = by_item[(col, new[1])]
            b[0] += 1
            b[1] += n
            b[2] += ni
        elif old[(col, v)][0] and not new[0]:
            raise SystemExit(f"LỖI: giá trị đang là câu tham chiếu nay không còn: {col} {v!r}")
rows.sort(key=lambda r: (r[2], r[0], -r[3]))
write_csv("reference_new_values.csv", ["cot", "gia_tri", "cum_bat", "so_dong", "so_dong_identified", "duyet (D = đúng là câu tham chiếu, S = bắt nhầm)"], [r + ("",) for r in rows])
summary = {f"{c}|{p}": {"so_gia_tri": v[0], "so_dong": v[1], "so_dong_identified": v[2]} for (c, p), v in sorted(by_item.items())}
json.dump(summary, open(OUT / "reference_new_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
for r in rows[:80]:
    print("  ", r[0], "|", r[2], "|", r[1][:90], "|", r[3])
