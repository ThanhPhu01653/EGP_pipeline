"""Bỏ riêng từng nhóm quyết định theo rank/vị trí khỏi bảng M1 rồi dựng lại cụm: đếm số manufacturer_key đổi cụm và số dòng Silver ảnh hưởng.
Cũng đo: dòng của 200 ghi đè tên hiển thị, dòng đơn vị lít/kg (BASE_UNIT_CONVERSION). Ghi M1b_override_ablation.csv, M1b_summary.json."""
import csv, json
from collections import defaultdict
from audit_common import *
con = connect()
kd = {k: n for k, n in con.execute("select manufacturer_key, count(*) from s where manufacturer_key is not null group by 1").fetchall()}
dec = list(csv.DictReader(open(OUT / "M1_review_decisions_simulated.csv", encoding="utf-8-sig")))
def clusters(rows):
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for r in rows:
        if r["quyet_dinh"] == "gop" and r["gia_tri_a"] and r["gia_tri_b"]:
            ra, rb = f(r["gia_tri_a"]), f(r["gia_tri_b"])
            if ra != rb: par[rb] = ra
    g = defaultdict(set)
    for k in list(par): g[f(k)].add(k)
    out = {}
    for m in g.values():
        fm = frozenset(m)
        for k in m: out[k] = fm
    return out
base = clusters(dec)
groups = {"NO_MERGE (5 cặp: rank 73,78,128,211,89)": lambda r: False, }
# NO_MERGE là bỏ cạnh gộp mà luật nhãn sẽ gộp => đo bằng cách thêm các cạnh đó
pairs = {int(r["rank"]): r for r in csv.DictReader(open(ROOT / "reports/identity_profile/alias_pairs_resolved.csv", encoding="utf-8-sig"))}
def measure(rows, label):
    c = clusters(rows)
    changed = {k for k in set(base) | set(c) if base.get(k, frozenset([k])) != c.get(k, frozenset([k]))}
    return (label, len(changed), sum(kd.get(k, 0) for k in changed))
res = []
for tag, src in (("BRIDGE_106", "union_find_aliases.py BRIDGE_106"), ("BRIDGE_ROCHE", "union_find_aliases.py BRIDGE_ROCHE"), ("MANUAL_ALIASES", "kr_tnt_keys.csv")):
    res.append(measure([r for r in dec if r["bang_chung"] != src], f"bo {tag}"))
res.append(measure([r for r in dec if not (r["bang_chung"] == "alias_candidates_reviewed_v1.csv" and r["ly_do"].startswith("ghi đè: chủ dự án quyết gộp"))], "bo FORCE_MERGE (rank 79)"))
extra = []
for rank in (73, 78, 128, 211, 89):
    p = pairs[rank]
    extra.append({"loai": "alias_cap", "gia_tri_a": p["key_a_final"], "gia_tri_b": p["key_b_final"], "quyet_dinh": "gop"})
res.append(measure([dict(r) for r in dec if not (r["ly_do"].startswith("ghi đè: chủ dự án quyết không gộp"))] + [dict(e) for e in extra], "bo NO_MERGE (5 cặp bị gộp lại)"))
write_csv("M1b_override_ablation.csv", ["nhom_ghi_de", "so_key_doi_cum", "so_dong_manufacturer_key_doi"], res)
ov = list(csv.DictReader(open(ROOT / "config/manufacturer_display_overrides.csv", encoding="utf-8-sig")))
ov_rows = sum(kd.get(r["manufacturer_key"], 0) for r in ov)
lk = con.execute("select count(*) from s where unit_standard in ('lít','kg')").fetchone()[0]
lk2 = con.execute("select count(*) from s where unit_base in ('ml','g')").fetchone()[0] if "unit_base" in [c[0] for c in con.execute("describe s").fetchall()] else None
json.dump({"override_rows": res, "display_overrides_dong": ov_rows, "display_overrides_tong": len(ov), "dong_don_vi_lit_kg": lk, "dong_unit_base_ml_g": lk2}, open(OUT / "M1b_summary.json", "w"), ensure_ascii=False, indent=1)
print(res, ov_rows, lk, lk2)
