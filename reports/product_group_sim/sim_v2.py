"""Mô phỏng khung nhóm hàng v2 (config/product_group_rules.json) trên Silver run 20261031_112520_812384 (CHỈ ĐỌC).
Dùng đúng module src/equipment_normalization/product_groups.py. Ghi vào reports/product_group_sim/v2/.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/product_group_sim/sim_v2.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random
from collections import Counter, defaultdict
from pathlib import Path
import duckdb
from equipment_normalization import product_groups as pg
OUT = project_root() / "reports/product_group_sim/v2"; SEED = 20261031; RUN = None
pg.load_rules(); R = pg.PRODUCT_GROUP_RULES
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
_n, RUN = con.execute("select count(distinct transform_run_id), min(transform_run_id) from s").fetchone(); assert _n == 1
rows = con.execute("select source_id, equipment_name, hs_code_raw, comparison_key, year(published_date) from s").fetchall()
N = len(rows); pct = lambda a, b: round(100 * a / b, 2) if b else None
res = []
for sid, name, hs, ck, y in rows:
    r = pg.classify_row(name, hs); res.append([sid, name, hs, ck, y, r["product_group_l1"], r["product_group_l2"], r["product_group_source"], r["product_group_detail"]])
cnt = defaultdict(Counter)
for r in res:
    if r[3] and r[7] in ("hs", "keyword"): cnt[r[3]][pg.group_id(r[5], r[6])] += 1
maj = pg.key_majority(cnt)
for r in res:
    if r[7] == "unclassified" and r[3] in maj:
        r[5], r[6] = pg.split_group_id(maj[r[3]]); r[7] = "key_majority"
def w(name, hdr, data):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        cw = csv.writer(f); cw.writerow(hdr); cw.writerows(data)
c1 = Counter(r[5] for r in res); c2 = Counter((r[5], r[6]) for r in res); cs = Counter(r[7] for r in res)
w("1_cap1_cap2.csv", ["cap1", "cap2", "so_dong", "pct"], [(a, b, n, pct(n, N)) for (a, b), n in sorted(c2.items(), key=lambda x: (-c1[x[0][0]], -x[1]))])
w("1_nguon.csv", ["nguon", "so_dong", "pct"], [(a, n, pct(n, N)) for a, n in cs.most_common()])
yt = Counter(r[4] for r in res); yu = Counter(r[4] for r in res if r[7] == "unclassified"); ys = Counter((r[4], r[7]) for r in res)
w("1_theo_nam_nguon.csv", ["nam", "nguon", "so_dong", "pct_trong_nam"], [(y, s, ys[(y, s)], pct(ys[(y, s)], yt[y])) for y in sorted(yt) for s in cs])
# kiểm tra nhất quán với cột đã ghi trong Silver (nếu có)
cols = {r[0] for r in con.execute("describe s").fetchall()}
cons = None
if "product_group_source" in cols:
    stored = {r[0]: r[1:] for r in con.execute("select source_id, product_group_l1, product_group_l2, product_group_source from s").fetchall()}
    cons = {"mismatch_rows": sum(1 for r in res if stored[r[0]] != (r[5], r[6], r[7]))}
# so với v1
S = {"run": RUN, "silver_consistency": cons, "rows": N, "unclassified": [cs["unclassified"], pct(cs["unclassified"], N)], "source": {k: [v, pct(v, N)] for k, v in cs.items()}, "cap1": {k: [v, pct(v, N)] for k, v in c1.items()}}
# trùng khớp HS <-> từ khóa
hs_rows = [r for r in res if r[7] == "hs"]; kw = {}; ok1 = ok2 = matched = 0; conf = Counter(); names = defaultdict(Counter)
for r in hs_rows:
    n = r[1]
    if n not in kw: kw[n] = pg.keyword_match(n) if n else (None, None)
    g = kw[n][0]
    if not g: continue
    matched += 1; l1, l2 = R["groups"][g]["l1"], R["groups"][g]["l2"]
    ok1 += (l1 == r[5]); ok2 += (l1 == r[5] and l2 == r[6])
    if not (l1 == r[5] and l2 == r[6]): conf[((r[5], r[6]), (l1, l2))] += 1; names[((r[5], r[6]), (l1, l2))][n] += 1
S["agree"] = {"hs_rows": len(hs_rows), "keyword_matched": matched, "keyword_coverage_pct": pct(matched, len(hs_rows)), "l1_pct_of_matched": pct(ok1, matched), "l2_pct_of_matched": pct(ok2, matched)}
w("2_top20_cap_nham.csv", ["nhom_theo_HS", "nhom_theo_tu_khoa", "so_dong", "ten_mau_1", "ten_mau_2", "ten_mau_3"],
  [[" / ".join(k[0]), " / ".join(k[1]), n] + [f"{a} ({b})" for a, b in names[k].most_common(3)] for k, n in conf.most_common(20)])
# top 30 chưa phân loại
unc = Counter(r[1] for r in res if r[7] == "unclassified"); hs_of = defaultdict(Counter)
for r in res:
    if r[7] == "unclassified" and r[2]:
        h4, _ = pg.parse_hs(r[2])
        if h4: hs_of[r[1]][h4] += 1
w("3_top30_chua_phan_loai.csv", ["ten_thiet_bi", "so_dong", "hs4_pho_bien"], [(n, c, "; ".join(f"{a}:{b}" for a, b in hs_of[n].most_common(2))) for n, c in unc.most_common(30)])
tot_unc = cs["unclassified"]; S["top30_unc_cover_pct"] = pct(sum(c for _, c in unc.most_common(30)), tot_unc)
# bigram gợi ý trong chưa phân loại
bg = Counter()
for n, c in unc.items():
    t = pg.tokenize(n)[:2]
    if t: bg[" ".join(t)] += c
w("3_top40_2_tu_dau_chua_phan_loai.csv", ["2_tu_dau", "so_dong"], bg.most_common(40))
# 10 tên mẫu / nhóm cấp 2
rng = random.Random(SEED); byg = defaultdict(list)
for i, r in enumerate(res): byg[(r[5], r[6])].append(i)
w("4_mau_10_ten_moi_nhom.csv", ["cap1", "cap2", "ten_thiet_bi", "nguon", "chi_tiet", "hs"], [[k[0], k[1], res[i][1], res[i][7], res[i][8], res[i][2]] for k in sorted(byg) for i in rng.sample(byg[k], min(10, len(byg[k])))])
# các chỗ chọn: số dòng chịu tác động của quy tắc ghi đè
det = Counter(r[8] for r in res if r[7] == "hs" and r[8] in ("hs4+n09", "hs4+n01", "hs4+phu_luc_01", "hs6+phu_luc_01", "hs4_conditional"))
S["hs_override_counts"] = dict(det)
S["key_majority_keys"] = len(maj)
json.dump(S, open(OUT / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False, indent=1))
