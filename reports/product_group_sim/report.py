"""Báo cáo mô phỏng gán nhóm hàng từ assignments.parquet (do sim.py tạo). Chỉ đọc.
Chạy: cd /project && .venv-docker/bin/python reports/product_group_sim/report.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, json, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim
from build_rules import head
OUT = project_root() / "reports/product_group_sim"; SEED = 20261031
T = pq.read_table(OUT / "assignments.parquet").to_pydict()
N = len(T["source_id"]); pct = lambda a, b: round(100 * a / b, 2) if b else None
def w(name, hdr, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        cw = csv.writer(f); cw.writerow(hdr); cw.writerows(rows)
S = {"rows": N}
# ---- 1 ----
c2 = Counter(zip(T["l1"], T["l2"])); c1 = Counter(T["l1"])
w("1a_nhom_cap1_cap2.csv", ["cap1", "cap2", "so_dong", "pct_tong", "pct_trong_cap1"], [(a, b, n, pct(n, N), pct(n, c1[a])) for (a, b), n in sorted(c2.items(), key=lambda x: (-c1[x[0][0]], -x[1]))])
w("1b_cap1.csv", ["cap1", "so_dong", "pct"], [(a, n, pct(n, N)) for a, n in c1.most_common()])
cs = Counter(T["source"]); w("1c_theo_nguon_gan.csv", ["nguon", "so_dong", "pct"], [(a, n, pct(n, N)) for a, n in cs.most_common()])
S["source"] = {a: [n, pct(n, N)] for a, n in cs.items()}
yrs = sorted(set(T["year"]))
yc1 = Counter(zip(T["year"], T["l1"])); yc2 = Counter(zip(T["year"], T["l1"], T["l2"])); yt = Counter(T["year"]); ys = Counter(zip(T["year"], T["source"]))
w("1d_theo_nam_cap1.csv", ["nam", "cap1", "so_dong", "pct_trong_nam"], [(y, a, yc1[(y, a)], pct(yc1[(y, a)], yt[y])) for y in yrs for a in c1])
w("1e_theo_nam_cap2.csv", ["nam", "cap1", "cap2", "so_dong", "pct_trong_nam"], [(y, a, b, yc2[(y, a, b)], pct(yc2[(y, a, b)], yt[y])) for y in yrs for (a, b) in c2])
w("1f_theo_nam_nguon.csv", ["nam", "nguon", "so_dong", "pct_trong_nam"], [(y, s, ys[(y, s)], pct(ys[(y, s)], yt[y])) for y in yrs for s in cs])
# ---- 2: độ trùng khớp HS vs từ khóa (trên dòng gán theo hs) ----
idx = [i for i, s in enumerate(T["source"]) if s == "hs"]
nm = T["equipment_name"]; grp = T["nhom"]; G = sim.GROUPS
kwl = {}
for i in idx:
    n = nm[i]
    if n not in kwl: kwl[n] = sim.kw_match(n) if n else (None, None)
tot = len(idx); matched = [i for i in idx if kwl[nm[i]][0]]
a2 = sum(1 for i in matched if kwl[nm[i]][0] == grp[i]); a1 = sum(1 for i in matched if G[kwl[nm[i]][0]]["l1"] == G[grp[i]]["l1"])
S["agree"] = {"hs_rows": tot, "keyword_matched": len(matched), "keyword_coverage_pct": pct(len(matched), tot), "agree_l2": a2, "agree_l2_pct_of_matched": pct(a2, len(matched)), "agree_l1": a1, "agree_l1_pct_of_matched": pct(a1, len(matched)),
  "agree_l2_pct_of_all_hs_rows(chua_khop_tinh_la_khong_trung)": pct(a2, tot)}
conf = Counter(); pair_names = defaultdict(Counter); ph_ct = defaultdict(Counter)
for i in idx:
    k = kwl[nm[i]][0] or "(không khớp từ khóa)"; conf[(grp[i], k)] += 1
    if k != grp[i]: pair_names[(grp[i], k)][nm[i]] += 1
    if kwl[nm[i]][0]: ph_ct[kwl[nm[i]][1]][(kwl[nm[i]][0] == grp[i])] += 1
labels = sorted({g for g, _ in conf} | {k for _, k in conf}, key=lambda x: (x.startswith("("), x))
w("2a_ma_tran_nham_lan_cap2.csv", ["nhom_theo_HS (hàng) \\ nhom_theo_tu_khoa (cột)"] + labels, [[g] + [conf.get((g, k), 0) for k in labels] for g in sorted({g for g, _ in conf})])
tp = []
for (g, k), n in sorted(((p, sum(c.values())) for p, c in pair_names.items() if p[1] != "(không khớp từ khóa)"), key=lambda x: -x[1])[:20]:
    top = pair_names[(g, k)].most_common(5); tp.append([g, k, n] + [f"{a} ({b})" for a, b in top] + [""] * (5 - len(top)))
w("2b_top20_cap_nham.csv", ["nhom_theo_HS", "nhom_theo_tu_khoa", "so_dong", "ten_mau_1 (so_dong)", "ten_mau_2", "ten_mau_3", "ten_mau_4", "ten_mau_5"], tp)
# độ chính xác từng từ khóa so với HS (gợi ý bỏ)
w("2c_tu_khoa_trung_khop_voi_HS.csv", ["tu_khoa", "so_dong_hs_co_khop", "trung", "pct_trung"], sorted([(p, sum(c.values()), c[True], pct(c[True], sum(c.values()))) for p, c in ph_ct.items()], key=lambda x: -x[1]))
# ---- 3: top 50 tên Chưa phân loại ----
unc = [i for i, s in enumerate(T["source"]) if s == "chua_phan_loai"]
cn = Counter(nm[i] for i in unc)
hs_of = defaultdict(Counter)
for i in unc:
    if T["hs4_hop_le"][i]: hs_of[nm[i]][T["hs4_hop_le"][i]] += 1
w("3_top50_ten_chua_phan_loai.csv", ["ten_thiet_bi", "so_dong", "hs4_pho_bien_(neu_co)"], [(n, c, "; ".join(f"{a}:{b}" for a, b in hs_of[n].most_common(2))) for n, c in cn.most_common(50)])
S["unc"] = {"rows": len(unc), "pct": pct(len(unc), N), "distinct_names": len(cn), "rows_with_valid_hs4": sum(1 for i in unc if T["hs4_hop_le"][i]), "top50_cover_pct_of_unc": pct(sum(c for _, c in cn.most_common(50)), len(unc))}
# ---- 4: 10 tên mẫu / nhóm cấp 2 ----
rng = random.Random(SEED); byg = defaultdict(list)
for i in range(N): byg[grp[i]].append(i)
rows4 = []
for g in sorted(byg, key=lambda x: (G[x]["l1"], G[x]["l2"])):
    for i in rng.sample(byg[g], min(10, len(byg[g]))): rows4.append([G[g]["l1"], G[g]["l2"], nm[i], T["source"][i], T["rule_detail"][i], T["hs4_hop_le"][i] or ""])
w("4_mau_10_ten_moi_nhom_cap2.csv", ["cap1", "cap2", "ten_thiet_bi", "nguon", "chi_tiet_quy_tac(cum/HS/ti_le)", "hs4"], rows4)
# ---- 5: Phụ lục 01 ----
items = list(csv.DictReader(open(OUT / "bhyt_phu_luc_01.csv", encoding="utf-8-sig")))
ph2items = defaultdict(list); no_kw = []
for it in items:
    h = head(it["ten_muc"]); t = sim.toks(h)
    if not t or h in set(json.load(open(OUT / "product_group_rules_draft.json", encoding="utf-8"))["stoplist_cum_qua_chung"]) or len(h) < 3: no_kw.append(it["ma"]); continue
    ph2items[t].append(it["ma"])
rowsN = Counter(nm); vtN = Counter(nm[i] for i in range(N) if G[grp[i]]["l1"] == "Vật tư y tế")
hit_all = Counter(); hit_vt = Counter()
def count_hits(counter, hit):
    for name, c in counter.items():
        if not name: continue
        t = sim.toks(name); seen = set()
        for n in range(1, min(9, len(t)) + 1):
            for j in range(len(t) - n + 1):
                for code in ph2items.get(t[j:j + n], ()): seen.add(code)
        for code in seen: hit[code] += c
count_hits(rowsN, hit_all); count_hits(vtN, hit_vt)
w("5a_muc_phu_luc_01_khop.csv", ["ma", "ten_muc", "nhom", "tu_khoa_dau", "so_dong_khop_toan_bo", "so_dong_khop_trong_nhom_Vat_tu_y_te", "muc_thanh_toan_dong"],
  [(it["ma"], it["ten_muc"][:80], it["nhom"], head(it["ten_muc"]) if it["ma"] not in no_kw else "(bỏ: quá chung)", hit_all[it["ma"]], hit_vt[it["ma"]], it["muc_thanh_toan_dong"]) for it in items])
pay = [it for it in items if it["muc_thanh_toan_dong"]]
paycodes = {it["ma"] for it in pay}
def union_rows(counter):
    tot = 0
    for name, c in counter.items():
        if not name: continue
        t = sim.toks(name); ok = False
        for n in range(1, min(9, len(t)) + 1):
            for j in range(len(t) - n + 1):
                if any(code in paycodes for code in ph2items.get(t[j:j + n], ())): ok = True
        tot += c if ok else 0
    return tot
S["phuluc"] = {"so_muc": len(items), "so_muc_co_tu_khoa": len(items) - len(no_kw), "muc_khop_>=1_dong_toan_bo": sum(1 for it in items if hit_all[it["ma"]] > 0), "muc_khop_>=1_dong_trong_VT": sum(1 for it in items if hit_vt[it["ma"]] > 0),
  "muc_co_muc_thanh_toan": len(pay), "muc_thanh_toan_khop_>=1_dong_toan_bo": sum(1 for it in pay if hit_all[it["ma"]] > 0), "dong_khop_it_nhat_1_muc_thanh_toan_(khong_trung)_toan_bo": union_rows(rowsN),
  "muc_thanh_toan_khop_trong_VT": sum(1 for it in pay if hit_vt[it["ma"]] > 0), "dong_khop_it_nhat_1_muc_thanh_toan_(khong_trung)_trong_VT": union_rows(vtN)}
# ---- 6: gợi ý từ khóa ----
bg = Counter(); bg_hs = defaultdict(Counter)
for n, c in cn.items():
    t = sim.toks(n)[:2]
    if not t: continue
    k = " ".join(t); bg[k] += c
    for h4, cc in hs_of[n].items(): bg_hs[k][h4] += cc * 1
w("6a_goi_y_them_2_tu_dau_trong_chua_phan_loai.csv", ["2_tu_dau", "so_dong_chua_phan_loai", "hs4_pho_bien_cua_cac_dong_co_ma"], [(k, c, "; ".join(f"{a}:{b}" for a, b in bg_hs[k].most_common(3))) for k, c in bg.most_common(60)])
hs_unc = Counter(T["hs4_hop_le"][i] for i in unc if T["hs4_hop_le"][i]); 
w("6b_hs4_trong_chua_phan_loai.csv", ["hs4", "so_dong"], hs_unc.most_common(30))
# dòng gán HS thuộc Dung dịch rửa nhưng tên là N01 sát khuẩn tay/vết thương
n01 = 0; n01ex = Counter()
for i in idx:
    if grp[i] == "Vật tư, vật phẩm khác / Dung dịch rửa máy, khử khuẩn dụng cụ":
        k, ph = sim.kw_match(nm[i], only={"Vật tư y tế / N01"})
        if k: n01 += 1; n01ex[nm[i]] += 1
S["n01_conflict"] = {"hs_dd_rua_nhung_ten_khop_N01": n01, "mau": n01ex.most_common(5)}
json.dump(S, open(OUT / "summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False, indent=1))
