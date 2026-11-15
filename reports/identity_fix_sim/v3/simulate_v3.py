"""[v3] Mô phỏng 3 sửa định danh (B siết bằng chứng, C chỉ gắn cờ) (A đơn vị đếm, B gộp hãng chứa nhau, C model dạng mô tả). CHỈ ĐỌC Silver run 20261031_222552_210629.

Mô phỏng trong bộ nhớ; không sửa src/config/dữ liệu. Chỉ báo số, không phải quy tắc đã duyệt.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_fix_sim/v3/simulate_v3.py
"""
import csv
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/identity_fix_sim/v3"
SILVER = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
SEED = 20261112
COUNT_UNITS = ("cái", "chiếc", "cây", "sợi", "bộ", "ống")
RATIO_LO, RATIO_HI = 0.77, 1.3
MIN_PRICED = 2
GENERIC_MIN_BRANDS = 3     # như gold_load.GENERIC_MODEL_MIN_MANUFACTURERS
MIN_MODEL_LEN = 4
PERIOD_FROM = "2024-10-01"
T0 = time.time()
fmt = lambda n: f"{n:,}".replace(",", ".")
pct = lambda a, b: (f"{100.0 * a / b:.2f}%".replace(".", ",") if b else "n/a")


def log(m):
    print(f"[{time.time() - T0:6.1f}s] {m}", flush=True)


def write_csv(name, headers, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


con = duckdb.connect()
con.execute("SET memory_limit='3GB'")
con.execute("SET threads=2")
con.execute(f"create view s as select * from read_parquet('{SILVER}', union_by_name=true)")
runs = [r[0] for r in con.execute("select distinct transform_run_id from s").fetchall()]
if runs != [RUN]:
    raise SystemExit(f"DỪNG: Silver không chỉ có run {RUN}: {runs}")
q = lambda sql, *a: con.execute(sql, list(a)).fetchall()
con.execute("""create table idr as select row_number() over () rid, source_id, lower(trim(regexp_replace(equipment_name, '\\s+', ' ', 'g'))) eq,
    published_date pub, manufacturer_key mk, model_loose ml, unit_compare uc, comparison_key ck, model_raw, cast(unit_price as double) price
    from s where identity_tier = 'identified'""")
N_ID = q("select count(*) from idr")[0][0]
N_ALL = q("select count(*) from s")[0][0]
log(f"Silver {fmt(N_ALL)} dòng; identified {fmt(N_ID)}")
assert q("select count(distinct ck) from idr")[0][0] == q("select count(*) from (select 1 from idr group by mk, ml, uc)")[0][0]

# ============================ A. đơn vị đếm tương đương ============================
grp = defaultdict(dict)    # (mk, ml) -> {unit: [rows, [prices>0]]}
for mk, ml, uc, n in q(f"select mk, ml, uc, count(*) from idr where uc in {COUNT_UNITS} group by 1, 2, 3"):
    grp[(mk, ml)][uc] = [n, []]
for mk, ml, uc, prices in q(f"select mk, ml, uc, list(price) from idr where uc in {COUNT_UNITS} and price > 0 group by 1, 2, 3"):
    grp[(mk, ml)][uc][1] = list(prices)
multi = {k: v for k, v in grp.items() if len(v) >= 2}
unit_map = {}              # (mk, ml, unit) -> unit đại diện
merged_groups, rows_merged = 0, 0
ratios_ok, ratios_bad = [], []
ex_ok, ex_bad = [], []
untestable_pairs = 0
tested_pairs = 0
for (mk, ml), units in sorted(multi.items()):
    names = sorted(units, key=lambda u: (-units[u][0], u))      # đơn vị nhiều dòng nhất đứng đầu
    uf = UnionFind()
    group_pairs = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pa, pb = units[a][1], units[b][1]
            if len(pa) < MIN_PRICED or len(pb) < MIN_PRICED:
                untestable_pairs += 1
                continue
            # tỷ lệ = trung vị đơn vị ít dòng / trung vị đơn vị nhiều dòng (a đứng trước nên nhiều dòng hơn hoặc bằng)
            ma, mb = statistics.median(pa), statistics.median(pb)
            ratio = mb / ma
            ok = RATIO_LO <= ratio <= RATIO_HI
            tested_pairs += 1
            group_pairs.append((a, b, ma, mb, ratio, ok))
            (ratios_ok if ok else ratios_bad).append(ratio)
            if ok:
                uf.union(a, b)
    for a, b, ma, mb, ratio, ok in group_pairs:
        rec = (mk, ml, a, units[a][0], len(units[a][1]), float(ma), b, units[b][0], len(units[b][1]), float(mb), round(ratio, 4))
        (ex_ok if ok else ex_bad).append(rec)
    comps = defaultdict(list)
    for u in names:
        comps[uf.find(u)].append(u)
    changed = False
    for members in comps.values():
        if len(members) > 1:
            rep = members[0]
            for u in members[1:]:
                unit_map[(mk, ml, u)] = rep
                rows_merged += units[u][0]
            changed = True
    merged_groups += changed
log(f"A: {len(multi)} nhóm (hãng, model) có ≥2 đơn vị đếm; kiểm {tested_pairs} cặp đơn vị; gộp {merged_groups} nhóm, {rows_merged} dòng đổi đơn vị")
rnd = random.Random(SEED)
sel_ok = sorted(rnd.sample(ex_ok, min(20, len(ex_ok))), key=lambda r: (-(r[3] + r[7]), r[0], r[1]))
sel_bad = sorted(rnd.sample(ex_bad, min(20, len(ex_bad))), key=lambda r: (-(r[3] + r[7]), r[0], r[1]))
HA = ["manufacturer_key", "model_loose", "don_vi_chinh", "dong_chinh", "dong_co_gia_chinh", "gia_trung_vi_chinh", "don_vi_kia", "dong_kia",
      "dong_co_gia_kia", "gia_trung_vi_kia", "ty_le_kia_tren_chinh"]
write_csv("A_examples_merged.csv", HA, sel_ok)
write_csv("A_examples_rejected.csv", HA, sel_bad)
write_csv("A_unit_map.csv", ["manufacturer_key", "model_loose", "unit_from", "unit_to"], [(a, b, c, d) for (a, b, c), d in sorted(unit_map.items())])
bins = [(0, 0.5), (0.5, 0.77), (0.77, 0.9), (0.9, 1.0), (1.0, 1.1), (1.1, 1.3), (1.3, 2), (2, 5), (5, 1e18)]
allr = ratios_ok + ratios_bad
dist = []
for lo, hi in bins:
    c = sum(1 for r in allr if lo <= r < hi or (hi == 1.3 and r == 1.3))
    dist.append((f"[{lo:g}; {hi:g}{']' if hi == 1.3 else ')'}" if hi < 1e17 else f"≥{lo:g}", c))
# bin 1,1 – 1,3 đóng ở 1,3: chỉnh để khớp đúng điều kiện chấp nhận
dist_ok = sum(1 for r in allr if RATIO_LO <= r <= RATIO_HI)
write_csv("A_ratio_distribution.csv", ["khoang_ty_le", "so_cap_don_vi"], dist)
log("A xong")


# ============================ C. cờ model_mo_ta (KHÔNG loại khỏi identified) ============================
VN_CHARS = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
RX_WORD = re.compile(r"[^\W\d_]+")
RX_PHRASE = re.compile(r"không có|(?<![^\W_])theo(?![^\W_])|các cỡ")
tok = lambda s_: [t for t in re.split(r"[^\w]+", s_.casefold()) if t]


def vn_words(m):
    return sum(1 for w in RX_WORD.findall(m.casefold()) if any(ch in VN_CHARS for ch in w))


def overlap_eq(m, eq):
    tm = tok(m)
    if len(tm) < 2:
        return False
    te = set(tok(eq))
    return sum(1 for t in tm if t in te) / len(tm) >= 0.6


flag_c = {}
cnt_c = {"vn3": 0, "eq": 0, "phrase": 0}
for rid, m, eq in q("select rid, model_raw, eq from idr"):
    if not m:
        continue
    f = []
    if vn_words(m) >= 3:
        f.append("vn3")
    if overlap_eq(m, eq or ""):
        f.append("eq")
    if RX_PHRASE.search(m.casefold()):
        f.append("phrase")
    if f:
        flag_c[rid] = f
        for x in f:
            cnt_c[x] += 1
c_total = len(flag_c)
log(f"C: cờ model_mo_ta = {c_total} dòng {cnt_c}")
con.execute("create table cset(rid bigint)")
con.executemany("insert into cset values (?)", [(r,) for r in flag_c])
# model_loose có ít nhất một dòng bị cờ C thì coi là model mô tả (thận trọng: chưa chắc thì không dùng làm bằng chứng)
c_models = {r[0] for r in q("select distinct i.ml from idr i join cset c on c.rid = i.rid")}
write_csv("C_flag_counts.csv", ["tieu_chi", "so_dong_identified"],
          [("vn3: >=3 tu co dau", cnt_c["vn3"]), ("eq: trung phan lon equipment_name", cnt_c["eq"]), ("phrase: khong co/theo/cac co", cnt_c["phrase"]), ("hop (cờ model_mo_ta)", c_total)])

# ============================ B (siết). hãng chứa nhau + model chung thật ============================
PHRASES = ["trang thiết bị y tế", "thiết bị y tế", "vật tư y tế", "dược phẩm", "vtyt", "y tế"]
LEGAL = {"cpdp", "ctcp", "cp", "tnhh", "phàn", "phân"}
RX_JUNK = re.compile(r"làm từ|chất liệu|tên nhà sản xuất|tờ khai|tkhq|số đăng ký|đăng ký lưu hành|giấy phép|gpnk|\bsđk\b|\d{8,}")
MAX_KEY_LEN = 80
MIN_MODEL_LEN_V3 = 5


def normalize_key(key):
    toks = key.split()
    for ph in PHRASES:
        p = ph.split()
        i = 0
        while i <= len(toks) - len(p):
            if toks[i:i + len(p)] == p and len(toks) - len(p) >= 1:
                toks = toks[:i] + toks[i + len(p):]
            else:
                i += 1
    t2 = [t for t in toks if t not in LEGAL]
    if t2:
        toks = t2
    if len(toks) >= 3 and toks[-2:] == ["việt", "nam"]:
        toks = toks[:-2]
    return tuple(toks)


rows_idn = dict(q("select mk, count(*) from idr group by 1"))
junk = {k for k in rows_idn if len(k) > MAX_KEY_LEN or RX_JUNK.search(k)}
model_brands = defaultdict(set)
for mk, ml in q("select distinct mk, ml from idr"):
    model_brands[ml].add(mk)
generic = {ml for ml, bs in model_brands.items() if len(bs) >= GENERIC_MIN_BRANDS}


def eligible_model(ml):
    return (len(ml) >= MIN_MODEL_LEN_V3 and any(ch.isdigit() for ch in ml) and ml not in generic and ml not in c_models)


elig = {ml for ml in model_brands if eligible_model(ml)}
brand_elig = defaultdict(set)
for ml in elig:
    for b in model_brands[ml]:
        brand_elig[b].add(ml)
norm = {k: normalize_key(k) for k in rows_idn}
pair_models = defaultdict(list)
for ml in elig:
    bs = model_brands[ml]
    if len(bs) != 2:
        continue
    a, b = sorted(bs)
    if a in junk or b in junk:
        continue
    pair_models[(a, b)].append(ml)
cand = []
for (a, b), ms in pair_models.items():
    ta, tb = set(norm[a]), set(norm[b])
    if ta <= tb or tb <= ta:
        cand.append((a, b, sorted(ms)))
edge_models = {frozenset((a, b)): ms for a, b, ms in cand}
log(f"B v3: model hợp lệ {fmt(len(elig))}/{fmt(len(model_brands))}; key rác {len(junk)}; cặp có model chung {fmt(len(pair_models))}; cạnh (chứa nhau + model chung) {len(cand)}")
uf = UnionFind()
for a, b, _ in cand:
    uf.union(a, b)
members = defaultdict(set)
for k in list(uf.parent):
    members[uf.find(k)].add(k)


def contains(a, b):
    ta, tb = set(norm[a]), set(norm[b])
    return ta <= tb or tb <= ta


clusters = []
for ms in members.values():
    names = sorted(ms, key=lambda k: (-rows_idn[k], k))
    cnt = defaultdict(int)
    for k in names:
        for m in brand_elig[k]:
            cnt[m] += 1
    shared = sorted((m for m, c in cnt.items() if c >= 2), key=lambda m: (-cnt[m], m))
    bad_lit, bad_strict = [], []     # cặp không chứa nhau VÀ không model chung / cặp không phải cạnh trực tiếp
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            direct = frozenset((x, y)) in edge_models
            has_model = bool(brand_elig[x] & brand_elig[y])
            if not direct:
                bad_strict.append((x, y))
                if not contains(x, y) and not has_model:
                    bad_lit.append((x, y))
    clusters.append({"names": names, "rep": names[0], "rows": sum(rows_idn[k] for k in names), "shared": shared, "bad_lit": bad_lit, "bad_strict": bad_strict})
clusters.sort(key=lambda c: (-c["rows"], c["rep"]))
for i, c in enumerate(clusters, 1):
    c["id"] = i
mk_map = {k: c["rep"] for c in clusters for k in c["names"] if k != c["rep"]}
rows_b = sum(rows_idn[k] for k in mk_map)
sizes = [len(c["names"]) for c in clusters]
sus = [c for c in clusters if c["bad_lit"]]
sus_strict = [c for c in clusters if c["bad_strict"]]
log(f"B v3: {len(clusters)} cụm; {len(mk_map)} hãng đổi tên; {rows_b} dòng đổi hãng; nghi nối chuỗi (nghĩa đen) {len(sus)}; (chặt) {len(sus_strict)}")
write_csv("B_clusters.csv", ["cluster_id", "so_ten", "so_dong_identified", "so_model_chung", "vi_du_model_chung", "cum_nghi_noi_chuoi", "so_cap_khong_canh_truc_tiep", "ten_hang (so_dong)"],
          [(c["id"], len(c["names"]), c["rows"], len(c["shared"]), "; ".join(c["shared"][:5]), "co" if c["bad_lit"] else "", len(c["bad_strict"]),
            " || ".join(f"{k} ({rows_idn[k]})" for k in c["names"])) for c in clusters])
write_csv("B_chain_suspects.csv", ["cluster_id", "so_ten", "loai", "ten_a", "ten_b", "a_chua_b_hoac_nguoc_lai", "model_chung_truc_tiep"],
          [(c["id"], len(c["names"]), "nghia_den" if (x, y) in set(c["bad_lit"]) else "chat", x, y, contains(x, y), "; ".join(sorted(brand_elig[x] & brand_elig[y])[:3]))
           for c in sus_strict for x, y in c["bad_strict"]])
# kiểm tra cụ thể: nhựa y tế sài gòn vs nhựa y tế việt nam
KA, KB = "nhựa y tế sài gòn", "nhựa y tế việt nam"
cid = {k: c["id"] for c in clusters for k in c["names"]}
check = {"a_in_identified": KA in rows_idn, "b_in_identified": KB in rows_idn, "a_rows": rows_idn.get(KA), "b_rows": rows_idn.get(KB),
         "a_cluster": cid.get(KA), "b_cluster": cid.get(KB), "a_norm": " ".join(norm.get(KA, ())), "b_norm": " ".join(norm.get(KB, ())),
         "model_chung_tho": sorted(set(model_brands_all := {ml for ml, bs in model_brands.items() if KA in bs and KB in bs}))[:8],
         "model_chung_hop_le": sorted(brand_elig[KA] & brand_elig[KB])[:8]}
same = check["a_cluster"] is not None and check["a_cluster"] == check["b_cluster"]
log(f"Kiểm tra sài gòn: {check}; chung cụm: {same}")
rnd = random.Random(SEED)
big = [c for c in clusters if len(c["names"]) >= 3]
two = [c for c in clusters if len(c["names"]) == 2]
pick2 = sorted(rnd.sample(two, min(40, len(two))), key=lambda c: c["id"])


def flags(c):
    f = []
    if len(c["names"]) > 5:
        f.append("cụm >5 tên")
    if len(c["shared"]) == 1:
        f.append("chỉ 1 model chung")
    if any(len(norm[k]) == 1 for k in c["names"]):
        f.append("có tên chuẩn hóa chỉ 1 token")
    return "; ".join(f)


rev = []
for grp_name, lst in (("cum_>=3_ten", big), ("ngau_nhien_2_ten", pick2)):
    for c in lst:
        rev.append((grp_name, c["id"], len(c["names"]), " || ".join(f"{k} ({fmt(rows_idn[k])})" for k in c["names"]), c["rows"], len(c["shared"]),
                    "; ".join(c["shared"][:5]), " || ".join(" ".join(norm[k]) for k in c["names"]), "co" if c["bad_lit"] else "", len(c["bad_strict"]), flags(c), "", ""))
write_csv("merge_review_v3.csv", ["nhom_mau", "cluster_id", "so_ten", "ten_hang (so_dong_identified)", "so_dong_identified", "so_model_chung", "vi_du_model_chung",
                                  "key_sau_chuan_hoa_thu", "cum_nghi_noi_chuoi", "so_cap_khong_canh_truc_tiep", "dau_hieu_may", "verdict", "ghi_chu"], rev)

# ============================ D. tác động A và A+B (bản siết) ============================
con.execute("create table mapA(mk varchar, ml varchar, u varchar, r varchar)")
con.executemany("insert into mapA values (?, ?, ?, ?)", [(a, b, c, d) for (a, b, c), d in unit_map.items()])
con.execute("create table mapB(k varchar, r varchar)")
con.executemany("insert into mapB values (?, ?)", list(mk_map.items()))
con.execute("""create table sc as select i.rid, i.eq, i.pub, i.mk mk0, i.ml, i.uc uc0, coalesce(a.r, i.uc) uc_a, coalesce(b.r, i.mk) mk_b, c.rid is not null model_mo_ta
    from idr i left join mapA a on a.mk = i.mk and a.ml = i.ml and a.u = i.uc left join mapB b on b.k = i.mk left join cset c on c.rid = i.rid""")
SCEN = [("0_hien_tai", "mk0", "uc0"), ("A", "mk0", "uc_a"), ("A+B_v3", "mk_b", "uc_a")]
dens, tops = [], {}
for name, mkc, ucc in SCEN:
    con.execute(f"create or replace table sz as select {mkc} k1, ml k2, {ucc} k3, count(*) n from sc group by 1, 2, 3")
    nk = q("select count(*) from sz")[0][0]
    k1 = q("select count(*) from sz where n = 1")[0][0]
    row = [name, N_ID, nk, k1]
    for th in (10, 100):
        k, r = q(f"select count(*), coalesce(sum(n), 0) from sz where n >= {th}")[0]
        row += [k, r]
    dens.append(row)
    tops[name] = q("select k1, k2, k3, n from sz order by n desc, k1, k2, k3 limit 50")
write_csv("D_b0_density.csv", ["kich_ban", "dong_identified", "so_key", "key_1_dong", "key_ge10", "dong_ge10", "key_ge100", "dong_ge100"], dens)
top_rows = [(name, rk, a, b, c, n) for name in tops for rk, (a, b, c, n) in enumerate(tops[name], 1)]
write_csv("D_b0_top50.csv", ["kich_ban", "rank", "manufacturer_key", "model_loose", "unit_compare", "so_dong"], top_rows)
t_sets = {n: {(r[2], r[3], r[4]) for r in top_rows if r[0] == n} for n in tops}
t_sum = {n: sum(r[5] for r in top_rows if r[0] == n) for n in tops}
names30 = q(f"""select lower(trim(regexp_replace(equipment_name, '\\s+', ' ', 'g'))) eq, count(*) n from s
                where published_date >= DATE '{PERIOD_FROM}' and equipment_name is not null and trim(equipment_name) <> ''
                group by 1 order by n desc, eq limit 30""")
ps = {}
with open(ROOT / "reports/key_fragmentation/product_split.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        ps.setdefault(int(r["hang_muc_rank"]), r["equipment_name"])
mismatch = [(i + 1, a[0], ps.get(i + 1)) for i, a in enumerate(names30) if ps.get(i + 1) != a[0]]
if mismatch:
    raise SystemExit(f"DỪNG: 30 tên đầu không khớp product_split.csv: {mismatch[:3]}")
item_rows = []
for rk, (eq, n_eq) in enumerate(names30, 1):
    rec = [rk, eq, n_eq]
    first = True
    for name, mkc, ucc in SCEN:
        nk, mx, nrow = q(f"select count(*), max(n), sum(n) from (select {mkc}, ml, {ucc}, count(*) n from sc where eq = ? and pub >= DATE '{PERIOD_FROM}' group by 1, 2, 3)", eq)[0]
        if first:
            rec += [nrow]
            first = False
        rec += [nk or 0, mx or 0]
    item_rows.append(rec)
write_csv("D_top30_items.csv", ["hang_muc_rank", "equipment_name", "so_dong_ten_tu_2024_10", "dong_identified_truoc", "key_truoc", "key_lon_nhat_truoc", "key_A",
                                "key_lon_nhat_A", "key_A+B_v3", "key_lon_nhat_A+B_v3"], item_rows)
sum_items = [sum(r[i] for r in item_rows) for i in (4, 6, 8)]
# so với v2 (bản trước, đọc từ file đã xuất)
v2 = {}
with open(OUT.parent / "D_b0_density.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        v2[r["kich_ban"]] = r

# ============================ REPORT.md ============================
T = lambda h, rows: ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
d0 = dens[0]
v2ab = v2.get("A+B")
md = ["# v3 — B siết bằng chứng, C chỉ gắn cờ (mô phỏng, chỉ đọc)", "",
      f"Nguồn: Silver run `{RUN}` ({fmt(N_ALL)} dòng; identified {fmt(N_ID)}; {fmt(d0[2])} `comparison_key`). Script `reports/identity_fix_sim/v3/simulate_v3.py`, seed {SEED}. Tiếp `reports/identity_fix_sim/REPORT.md` (v2). "
      "Mô phỏng trong bộ nhớ, không sửa `src/`, `config/`, dữ liệu; chưa là quy tắc áp vào config.", "",
      "## 1. A (giữ nguyên v2)", "",
      f"Cùng thuật toán và số như v2: gộp {fmt(merged_groups)} nhóm (hãng, model), {fmt(rows_merged)} dòng đổi đơn vị ({pct(rows_merged, N_ID)}); cặp đạt {fmt(len(ratios_ok))}, bị từ chối {fmt(len(ratios_bad))}; "
      f"kiểm được {fmt(tested_pairs)} cặp, không kiểm được {fmt(untestable_pairs)}. File: `A_unit_map.csv`, `A_examples_merged.csv`, `A_examples_rejected.csv`, `A_ratio_distribution.csv`.", "",
      "## 2. B siết bằng chứng", "",
      f"- Model chung hợp lệ: `model_loose` có ≥1 chữ số, dài ≥{MIN_MODEL_LEN_V3} ký tự, không is_generic (≥{GENERIC_MIN_BRANDS} hãng), và không thuộc tiêu chí C (thận trọng: model nào có ≥1 dòng bị cờ `model_mo_ta` thì bỏ). Còn {fmt(len(elig))}/{fmt(len(model_brands))} model.",
      f"- Key hãng rác bị loại khỏi ứng viên: {fmt(len(junk))} key (chứa `làm từ`, `chất liệu`, `tên nhà sản xuất`, `tờ khai`/`tkhq`/`số đăng ký`/`đăng ký lưu hành`/`giấy phép`/`gpnk`/`sđk`, chuỗi ≥8 chữ số, hoặc dài >{MAX_KEY_LEN} ký tự).",
      f"- Cạnh Union-Find chỉ tạo khi hai key chứa nhau trực tiếp (token sau chuẩn hóa thử như v2) **và** có model chung hợp lệ trực tiếp: {fmt(len(pair_models))} cặp hãng có model chung hợp lệ, **{fmt(len(cand))} cạnh**.",
      f"- **{fmt(len(clusters))} cụm**; số tên mỗi cụm: " + ", ".join(f"{k} tên: {fmt(v)}" for k, v in sorted({s_: sizes.count(s_) for s_ in set(sizes)}.items())) + f"; cụm ≥3 tên: {fmt(len(big))}; **{fmt(len(mk_map))} hãng đổi tên, {fmt(rows_b)} dòng đổi hãng** ({pct(rows_b, N_ID)}). Đại diện = hãng nhiều dòng identified nhất.",
      (f"- So với v2 (A+B): {fmt(int(v2ab['so_key']))} key → v3 {fmt(dens[2][2])}." if v2ab else ""),
      f"- **Cụm nghi nối chuỗi** (có ≥2 thành viên không chứa nhau **và** không có model chung hợp lệ trực tiếp): **{fmt(len(sus))} cụm**. Biến thể chặt (có cặp thành viên không phải cạnh trực tiếp, tức thiếu một trong hai điều kiện): {fmt(len(sus_strict))} cụm. Danh sách cặp: `B_chain_suspects.csv`; cột `cum_nghi_noi_chuoi` trong `B_clusters.csv` và `merge_review_v3.csv`.", ""]
md += ["Kiểm tra cụ thể `nhựa y tế sài gòn` và `nhựa y tế việt nam`:", ""] + T(["mục", "giá trị"], [
    ("`nhựa y tế sài gòn`: dòng identified", check["a_rows"]), ("`nhựa y tế việt nam`: dòng identified", check["b_rows"]),
    ("chuẩn hóa thử (sài gòn / việt nam)", f"`{check['a_norm']}` / `{check['b_norm']}`"),
    ("model chung thô (mọi model hai hãng cùng có)", "; ".join(check["model_chung_tho"]) or "không"),
    ("model chung hợp lệ (v3)", "; ".join(check["model_chung_hop_le"]) or "không có"),
    ("cụm (sài gòn / việt nam)", f"{check['a_cluster']} / {check['b_cluster']}"),
    ("**cùng cụm?**", "**CÓ**" if same else "**KHÔNG**")]) + [""]
md += ["Cụm lớn nhất (10 cụm nhiều dòng):", ""] + T(["#", "số tên", "dòng", "model chung", "nghi nối chuỗi", "tên (dòng)"],
        [(c["id"], len(c["names"]), fmt(c["rows"]), len(c["shared"]), "có" if c["bad_lit"] else "", " / ".join(f"{k} ({rows_idn[k]})" for k in c["names"][:3])[:140]) for c in clusters[:10]]) + [""]
md += ["Cụm có nhiều tên nhất:", ""] + T(["#", "số tên", "dòng", "nghi nối chuỗi", "tên (3 đầu)"],
        [(c["id"], len(c["names"]), fmt(c["rows"]), "có" if c["bad_lit"] else "", " / ".join(c["names"][:3])[:140]) for c in sorted(clusters, key=lambda c: -len(c["names"]))[:5]]) + [""]
md += ["## 3. C: chỉ gắn cờ `model_mo_ta` (không loại khỏi identified)", "",
       f"Tiêu chí như v2 (≥3 từ có dấu; ≥60% token trùng `equipment_name`; chứa `không có`/`theo`/`các cỡ`). Dòng có cờ: **{fmt(c_total)}** ({pct(c_total, N_ID)} identified): vn3 {fmt(cnt_c['vn3'])}, eq {fmt(cnt_c['eq'])}, phrase {fmt(cnt_c['phrase'])} (chồng lấn). "
       f"Số model_loose bị coi là mô tả (dùng để loại khỏi bằng chứng B): {fmt(len(c_models))}. Không dòng nào bị loại; B0 dưới đây vẫn giữ {fmt(N_ID)} dòng. `C_flag_counts.csv`.", "",
       "## 4. Tác động A và A+B (bản siết)", ""] + \
     T(["kịch bản", "dòng identified", "số key", "key 1 dòng", "key ≥10 (dòng, %)", "key ≥100 (dòng, %)"],
       [(r[0], fmt(r[1]), fmt(r[2]), fmt(r[3]), f"{fmt(r[4])} ({fmt(r[5])}; {pct(r[5], r[1])})", f"{fmt(r[6])} ({fmt(r[7])}; {pct(r[7], r[1])})") for r in dens]) + \
     (["", f"Đối chiếu v2 (B chưa siết, cùng A): A+B có {fmt(int(v2ab['so_key']))} key; key ≥10: {fmt(int(v2ab['key_ge10']))}; key ≥100: {fmt(int(v2ab['key_ge100']))}."] if v2ab else []) + \
     ["", "Top 50 key (đủ ở `D_b0_top50.csv`):", ""] + T(["kịch bản", "tổng dòng top 50", "key trùng top 50 hiện tại"], [(n, fmt(t_sum[n]), len(t_sets[n] & t_sets["0_hien_tai"])) for n in tops]) + \
     ["", f"30 mặt hàng đầu của `product_split.csv` (giai đoạn ≥ {PERIOD_FROM}; `D_top30_items.csv`). Tổng key của 30 mặt hàng: trước {fmt(sum_items[0])}, A {fmt(sum_items[1])}, A+B v3 {fmt(sum_items[2])}.", ""] + \
     T(["#", "mặt hàng", "key trước", "lớn nhất", "key A", "lớn nhất", "key A+B v3", "lớn nhất"], [(r[0], r[1][:34], *[fmt(x) for x in r[4:]]) for r in item_rows]) + \
     ["", "## 5. File soát tay", "",
      f"`merge_review_v3.csv`: toàn bộ {fmt(len(big))} cụm ≥3 tên + {len(pick2)} cụm 2 tên ngẫu nhiên (`random.Random({SEED})`); cột `cum_nghi_noi_chuoi`, `so_cap_khong_canh_truc_tiep`, `dau_hieu_may` là cờ tự động; `verdict`, `ghi_chu` để trống.", "",
      "## Giới hạn", "",
      "- Mô phỏng chưa soát tay; model chung hợp lệ vẫn chỉ là gợi ý. Bỏ model có cờ C và model <5 ký tự/không có chữ số làm B bỏ sót nhiều cặp thật (an toàn hơn, nhưng số key giảm ít hơn).",
      "- Chuẩn hóa tên là heuristic; cụm 1 token sau chuẩn hóa vẫn nhiễu. `cum_nghi_noi_chuoi` chỉ phát hiện cấu trúc cụm, không chứng minh đúng/sai về chủ sở hữu.",
      "- Không chạy lại Silver; không kiểm tác động lên Gold hay độ chính xác.", ""]
(OUT / "REPORT.md").write_text("\n".join(x for x in md if x is not None), encoding="utf-8")
log("xong")
