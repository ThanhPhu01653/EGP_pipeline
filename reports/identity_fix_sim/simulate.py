"""Mô phỏng 3 sửa định danh (A đơn vị đếm, B gộp hãng chứa nhau, C model dạng mô tả). CHỈ ĐỌC Silver run 20261031_222552_210629.

Mô phỏng trong bộ nhớ; không sửa src/config/dữ liệu. Chỉ báo số, không phải quy tắc đã duyệt.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_fix_sim/simulate.py
"""
import csv
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/identity_fix_sim"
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

# ============================ B. gộp hãng chứa nhau + model chung ============================
PHRASES = ["trang thiết bị y tế", "thiết bị y tế", "vật tư y tế", "dược phẩm", "vtyt", "y tế"]
LEGAL = {"cpdp", "ctcp", "cp", "tnhh", "phàn", "phân"}


def normalize_key(key):
    toks = key.split()
    for ph in PHRASES:                      # cụm dài trước; chỉ bỏ nếu còn ≥1 token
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
    elif len(toks) == 2 and toks == ["việt", "nam"]:
        pass
    return tuple(toks)


rows_idn = dict(q("select mk, count(*) from idr group by 1"))
model_brands = defaultdict(set)
for mk, ml in q("select distinct mk, ml from idr"):
    model_brands[ml].add(mk)
generic = {ml for ml, bs in model_brands.items() if len(bs) >= GENERIC_MIN_BRANDS}
norm = {k: normalize_key(k) for k in rows_idn}
cand = []      # (a, b, models)  a là bên có tập token nhỏ hơn hoặc bằng
pair_models = defaultdict(list)
for ml, bs in model_brands.items():
    if ml in generic or len(ml) < MIN_MODEL_LEN or len(bs) != 2:
        continue
    a, b = sorted(bs)
    pair_models[(a, b)].append(ml)
n_pairs_model = len(pair_models)
for (a, b), ms in pair_models.items():
    ta, tb = set(norm[a]), set(norm[b])
    if ta <= tb or tb <= ta:
        cand.append((a, b, sorted(ms)))
log(f"B: {fmt(len(generic))} model is_generic; {fmt(n_pairs_model)} cặp hãng có model chung; ứng viên (token chứa nhau): {len(cand)}")
uf = UnionFind()
for a, b, _ in cand:
    uf.union(a, b)
members = defaultdict(set)
for k in list(uf.parent):
    members[uf.find(k)].add(k)
brand_models = defaultdict(set)
for ml, bs in model_brands.items():
    for b in bs:
        brand_models[b].add(ml)
clusters = []
for ms in members.values():
    names = sorted(ms, key=lambda k: (-rows_idn[k], k))
    cnt = defaultdict(int)
    for k in names:
        for m in brand_models[k]:
            if m not in generic and len(m) >= MIN_MODEL_LEN:
                cnt[m] += 1
    shared = sorted((m for m, c in cnt.items() if c >= 2), key=lambda m: (-cnt[m], m))
    clusters.append({"names": names, "rep": names[0], "rows": sum(rows_idn[k] for k in names), "shared": shared})
clusters.sort(key=lambda c: (-c["rows"], c["rep"]))
for i, c in enumerate(clusters, 1):
    c["id"] = i
mk_map = {k: c["rep"] for c in clusters for k in c["names"] if k != c["rep"]}
rows_b = sum(rows_idn[k] for k in mk_map)
sizes = [len(c["names"]) for c in clusters]
log(f"B: {len(clusters)} cụm; {len(mk_map)} hãng đổi tên; {rows_b} dòng đổi hãng")
rndb = random.Random(SEED)
rest = clusters[40:]
pick = sorted(rndb.sample(rest, min(40, len(rest))), key=lambda c: c["id"])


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
for grp_name, lst in (("lon_nhat", clusters[:40]), ("ngau_nhien", pick)):
    for c in lst:
        rev.append((grp_name, c["id"], len(c["names"]), " || ".join(f"{k} ({fmt(rows_idn[k])})" for k in c["names"]), c["rows"], len(c["shared"]),
                    "; ".join(c["shared"][:5]), " || ".join(" ".join(norm[k]) for k in c["names"]), flags(c), "", ""))
write_csv("merge_review_v2.csv", ["nhom_mau", "cluster_id", "so_ten", "ten_hang (so_dong_identified)", "so_dong_identified", "so_model_chung",
                                  "vi_du_model_chung", "key_sau_chuan_hoa_thu", "dau_hieu_may", "verdict", "ghi_chu"], rev)
write_csv("B_clusters.csv", ["cluster_id", "so_ten", "so_dong_identified", "so_model_chung", "vi_du_model_chung", "ten_hang (so_dong)"],
          [(c["id"], len(c["names"]), c["rows"], len(c["shared"]), "; ".join(c["shared"][:5]), " || ".join(f"{k} ({rows_idn[k]})" for k in c["names"])) for c in clusters])

# ============================ C. model dạng mô tả ============================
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


c_rows = q("select rid, model_raw, eq from idr")
flag_c = {}
cnt_c = {"vn3": 0, "eq": 0, "phrase": 0}
for rid, m, eq in c_rows:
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
log(f"C: {c_total} dòng model dạng mô tả {cnt_c}")
ids_c = set(flag_c)
rnd_c = random.Random(SEED)
ex_c = []
byk = {"vn3": [], "eq": [], "phrase": []}
for rid in sorted(flag_c):
    byk[flag_c[rid][0] if len(flag_c[rid]) == 1 else "multi"] = byk.get(flag_c[rid][0] if len(flag_c[rid]) == 1 else "multi", []) + [rid]
chosen = []
for kind in ("vn3", "eq", "phrase", "multi"):
    pool = byk.get(kind, [])
    take = 7 if kind == "multi" else 8
    chosen += rnd_c.sample(pool, min(take, len(pool)))
chosen = chosen[:30]
det = {r[0]: r for r in q(f"select rid, eq, mk, model_raw, ml, uc from idr where rid in ({','.join(map(str, chosen))})")}
write_csv("C_examples.csv", ["tieu_chi", "equipment_name", "manufacturer_key", "model_raw", "model_loose", "unit_compare"],
          [("+".join(flag_c[r]), det[r][1], det[r][2], det[r][3], det[r][4], det[r][5]) for r in chosen])

# ============================ D. tác động ============================
con.execute("create table mapA(mk varchar, ml varchar, u varchar, r varchar)")
con.executemany("insert into mapA values (?, ?, ?, ?)", [(a, b, c, d) for (a, b, c), d in unit_map.items()])
con.execute("create table mapB(k varchar, r varchar)")
con.executemany("insert into mapB values (?, ?)", list(mk_map.items()))
con.execute("create table cset(rid bigint)")
con.executemany("insert into cset values (?)", [(r,) for r in ids_c])
con.execute("""create table sc as select i.rid, i.eq, i.pub, i.mk mk0, i.ml, i.uc uc0, i.model_raw,
    coalesce(a.r, i.uc) uc_a, coalesce(b.r, i.mk) mk_b, c.rid is not null in_c
    from idr i left join mapA a on a.mk = i.mk and a.ml = i.ml and a.u = i.uc left join mapB b on b.k = i.mk left join cset c on c.rid = i.rid""")
SCEN = [("0_hien_tai", "mk0", "uc0", False), ("A", "mk0", "uc_a", False), ("A+B", "mk_b", "uc_a", False), ("A+B+C", "mk_b", "uc_a", True)]


def where(drop_c):
    return "where not in_c" if drop_c else ""


dens = []
tops = {}
sizes_sc = {}
for name, mkc, ucc, dropc in SCEN:
    con.execute(f"create or replace table sz as select {mkc} k1, ml k2, {ucc} k3, count(*) n from sc {where(dropc)} group by 1, 2, 3")
    n_rows = q("select sum(n) from sz")[0][0]
    nk = q("select count(*) from sz")[0][0]
    k1 = q("select count(*) from sz where n = 1")[0][0]
    row = [name, n_rows, nk, k1]
    for th in (10, 100):
        k, r = q(f"select count(*), coalesce(sum(n), 0) from sz where n >= {th}")[0]
        row += [k, r]
    dens.append(row)
    tops[name] = q("select k1, k2, k3, n from sz order by n desc, k1, k2, k3 limit 50")
write_csv("D_b0_density.csv", ["kich_ban", "dong_identified", "so_key", "key_1_dong", "key_ge10", "dong_ge10", "key_ge100", "dong_ge100"], dens)
top_rows = []
for name in tops:
    for rk, (a, b, c, n) in enumerate(tops[name], 1):
        top_rows.append((name, rk, a, b, c, n))
write_csv("D_b0_top50.csv", ["kich_ban", "rank", "manufacturer_key", "model_loose", "unit_compare", "so_dong"], top_rows)
t_sets = {n: {(r[2], r[3], r[4]) for r in top_rows if r[0] == n} for n in tops}
t_sum = {n: sum(r[5] for r in top_rows if r[0] == n) for n in tops}

# 30 mặt hàng đầu trong product_split (cùng cách chọn: 100 tên nhiều dòng nhất từ PERIOD_FROM, xếp theo mọi dòng của giai đoạn)
names30 = q(f"""select lower(trim(regexp_replace(equipment_name, '\\s+', ' ', 'g'))) eq, count(*) n from s
                where published_date >= DATE '{PERIOD_FROM}' and equipment_name is not null and trim(equipment_name) <> ''
                group by 1 order by n desc, eq limit 30""")
# đối chiếu với product_split.csv đã xuất
ps = {}
with open(ROOT / "reports/key_fragmentation/product_split.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        ps.setdefault(int(r["hang_muc_rank"]), r["equipment_name"])
mismatch = [(i + 1, a[0], ps.get(i + 1)) for i, a in enumerate(names30) if ps.get(i + 1) != a[0]]
if mismatch:
    raise SystemExit(f"DỪNG: 30 tên đầu không khớp product_split.csv: {mismatch[:3]}")
item_rows = []
for rk, (eq, n_all_eq) in enumerate(names30, 1):
    rec = [rk, eq, n_all_eq]
    first = True
    for name, mkc, ucc, dropc in SCEN:
        nk, mx, nrow = q(f"""select count(*), max(n), sum(n) from (select {mkc}, ml, {ucc}, count(*) n from sc
                             where eq = ? and pub >= DATE '{PERIOD_FROM}' {'and not in_c' if dropc else ''} group by 1, 2, 3)""", eq)[0]
        if first:
            rec += [nrow]
            first = False
        rec += [nk or 0, mx or 0]
    item_rows.append(rec)
write_csv("D_top30_items.csv", ["hang_muc_rank", "equipment_name", "so_dong_ten_tu_2024_10", "dong_identified_truoc",
                                "key_truoc", "key_lon_nhat_truoc", "key_A", "key_lon_nhat_A", "key_A+B", "key_lon_nhat_A+B", "key_A+B+C", "key_lon_nhat_A+B+C"], item_rows)
sum_items = [sum(r[i] for r in item_rows) for i in (4, 6, 8, 10)]

# ============================ REPORT.md ============================
T = lambda h, rows: ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
d0 = dens[0]
md = ["# Mô phỏng 3 sửa định danh: đơn vị đếm, hãng chứa nhau, model mô tả (chỉ đọc)", "",
      f"Nguồn: Silver run `{RUN}` ({fmt(N_ALL)} dòng; identified {fmt(N_ID)}; {fmt(d0[2])} `comparison_key`). Script `reports/identity_fix_sim/simulate.py`, seed {SEED}. "
      "Mô phỏng trong bộ nhớ, không sửa `src/`, `config/`, dữ liệu. Chỉ báo số; chưa là quy tắc được duyệt. Bối cảnh: `reports/key_fragmentation/product_split.csv`.", "",
      "## A. Đơn vị đếm tương đương theo bằng chứng giá", "",
      f"- Nhóm đếm: {', '.join(COUNT_UNITS)} (trên `unit_compare` identified). `chiếc` đã được Silver ánh xạ vào `cái` nên không còn xuất hiện: số dòng theo đơn vị: " +
      ", ".join(f"{u} {fmt(n)}" for u, n in q(f"select uc, count(*) from idr where uc in {COUNT_UNITS} group by 1 order by 2 desc")) + ".",
      f"- Giá = `unit_price` > 0 ({fmt(q('select count(*) from idr where price > 0')[0][0])}/{fmt(N_ID)} dòng identified). Hai đơn vị gộp được khi cùng (`manufacturer_key`, `model_loose`), mỗi bên ≥{MIN_PRICED} dòng có giá, "
      f"tỷ lệ trung vị trong [{RATIO_LO}; {RATIO_HI}]. Tỷ lệ = trung vị đơn vị ít dòng / trung vị đơn vị nhiều dòng (hòa: theo thứ tự chữ). Gộp bắc cầu trong nhóm (Union-Find); đơn vị đại diện = đơn vị nhiều dòng nhất.",
      f"- Nhóm (hãng, model) có ≥2 đơn vị đếm: {fmt(len(multi))}. Cặp đơn vị: kiểm được {fmt(tested_pairs)} (đủ ≥{MIN_PRICED} dòng giá mỗi bên); không kiểm được {fmt(untestable_pairs)} (một bên <{MIN_PRICED} dòng giá, không gộp).",
      f"- **Gộp: {fmt(merged_groups)} nhóm (hãng, model); {fmt(rows_merged)} dòng đổi `unit_compare`** ({pct(rows_merged, N_ID)} identified). Cặp đạt: {fmt(len(ratios_ok))}; bị từ chối vì lệch giá: {fmt(len(ratios_bad))}.", "",
      "Phân bố tỷ lệ giá của mọi cặp kiểm được (khoảng chấp nhận: [0,77; 1,3]):", ""] + T(["tỷ lệ", "số cặp"], dist) + \
     ["", f"(Tổng trong khoảng chấp nhận: {fmt(dist_ok)}; bảng chia đoạn nửa mở nên đoạn 1,1–1,3 gồm cả 1,3.)", "",
      "20 ví dụ gộp: `A_examples_merged.csv`; 20 ví dụ bị từ chối vì lệch giá: `A_examples_rejected.csv`; ánh xạ đơn vị đầy đủ: `A_unit_map.csv`. 5 ví dụ đầu mỗi loại:", ""] + \
     T(["hãng", "model", "đơn vị chính (dòng; giá TV)", "đơn vị kia (dòng; giá TV)", "tỷ lệ"],
       [(r[0][:28], r[1][:20], f"{r[2]} ({r[3]}; {r[5]:g})", f"{r[6]} ({r[7]}; {r[9]:g})", r[10]) for r in sel_ok[:5]]) + [""] + \
     T(["hãng", "model", "đơn vị chính (dòng; giá TV)", "đơn vị kia (dòng; giá TV)", "tỷ lệ (bị từ chối)"],
       [(r[0][:28], r[1][:20], f"{r[2]} ({r[3]}; {r[5]:g})", f"{r[6]} ({r[7]}; {r[9]:g})", r[10]) for r in sel_bad[:5]]) + \
     ["", "## B. Gộp hãng theo tên chứa nhau + model chung", "",
      "- Chuẩn hóa thử trên `manufacturer_key`: bỏ cụm " + ", ".join(f"`{p}`" for p in PHRASES) + " (chỉ khi còn ≥1 token); bỏ token " + ", ".join(f"`{t}`" for t in sorted(LEGAL)) + "; bỏ `việt nam` ở cuối (khi còn ≥1 token).",
      f"- Ứng viên: cặp key mà tập token (sau chuẩn hóa thử) của một bên nằm trọn trong bên kia (gồm bằng nhau) **và** có ≥1 `model_loose` chung (bỏ is_generic: {fmt(len(generic))} model có ≥{GENERIC_MIN_BRANDS} hãng; bỏ model <{MIN_MODEL_LEN} ký tự). "
      f"Vì model không generic chỉ có ở ≤2 hãng, cặp có model chung đi thẳng từ model: {fmt(n_pairs_model)} cặp hãng có ≥1 model chung hợp lệ; **{fmt(len(cand))} cặp** thỏa tên chứa nhau.",
      f"- Union-Find: **{fmt(len(clusters))} cụm**; số tên mỗi cụm: " + ", ".join(f"{k} tên: {fmt(v)}" for k, v in sorted({s_: sizes.count(s_) for s_ in set(sizes)}.items())) +
      f"; **{fmt(len(mk_map))} hãng đổi tên, {fmt(rows_b)} dòng identified đổi hãng** ({pct(rows_b, N_ID)}). Đại diện = hãng nhiều dòng identified nhất. Chỉ xét hãng có dòng identified.",
      "- `merge_review_v2.csv`: 40 cụm lớn nhất (theo số dòng identified) + 40 cụm ngẫu nhiên (lấy từ cụm còn lại), cột `verdict`, `ghi_chu` để trống; `dau_hieu_may` chỉ là cờ tự động. Đủ cụm ở `B_clusters.csv`.", "",
      "10 cụm nhiều dòng nhất:", ""] + T(["#", "số tên", "dòng", "model chung", "tên (dòng)"],
                                        [(c["id"], len(c["names"]), fmt(c["rows"]), len(c["shared"]), " / ".join(f"{k} ({rows_idn[k]})" for k in c["names"][:3])[:150]) for c in clusters[:10]]) + \
     ["", "## C. Model dạng mô tả (chỉ đếm, chưa loại ở mục A, B)", "",
      f"Trên {fmt(N_ID)} dòng identified (heuristic, chưa soát tay). Tiêu chí: (vn3) `model_raw` có ≥3 từ tiếng Việt có dấu (từ chứa ký tự có dấu/đ); (eq) `model_raw` ≥2 token và ≥60% token xuất hiện trong `equipment_name`; (phrase) chứa `không có`, từ `theo` đứng riêng, hoặc `các cỡ`.", ""] + \
     T(["tiêu chí", "số dòng identified", "% identified"], [("vn3: ≥3 từ có dấu", fmt(cnt_c["vn3"]), pct(cnt_c["vn3"], N_ID)), ("eq: trùng phần lớn equipment_name", fmt(cnt_c["eq"]), pct(cnt_c["eq"], N_ID)),
                                                          ("phrase: không có / theo / các cỡ", fmt(cnt_c["phrase"]), pct(cnt_c["phrase"], N_ID)), ("**hợp (loại ở kịch bản A+B+C)**", f"**{fmt(c_total)}**", pct(c_total, N_ID))]) + \
     ["", "30 ví dụ (chọn có seed; `C_examples.csv`), 12 đầu:", ""] + T(["tiêu chí", "equipment_name", "model_raw"], [(("+".join(flag_c[r])), det[r][1][:50], (det[r][3] or "")[:70]) for r in chosen[:12]]) + \
     ["", "## D. Tác động lên B0 và 30 mặt hàng đầu", "",
      "Kịch bản áp lần lượt: A (đổi `unit_compare` theo `A_unit_map.csv`), A+B (thêm đổi hãng theo cụm; ánh xạ đơn vị của A tính trước trên hãng gốc, không tính lại sau gộp hãng), A+B+C (thêm: dòng model mô tả bị loại khỏi identified). % dòng tính trên số dòng identified của chính kịch bản.", ""] + \
     T(["kịch bản", "dòng identified", "số key", "key 1 dòng", "key ≥10 (dòng, %)", "key ≥100 (dòng, %)"],
       [(r[0], fmt(r[1]), fmt(r[2]), fmt(r[3]), f"{fmt(r[4])} ({fmt(r[5])}; {pct(r[5], r[1])})", f"{fmt(r[6])} ({fmt(r[7])}; {pct(r[7], r[1])})") for r in dens]) + \
     ["", "Top 50 key theo kịch bản (đủ ở `D_b0_top50.csv`): tổng dòng của top 50 và số key trùng top 50 hiện tại:", ""] + \
     T(["kịch bản", "tổng dòng top 50", "số key trùng top 50 hiện tại"], [(n, fmt(t_sum[n]), len(t_sets[n] & t_sets["0_hien_tai"])) for n in tops]) + \
     ["", f"30 mặt hàng đầu của `product_split.csv` (30 tên khớp đúng bảng đã xuất; giai đoạn ≥ {PERIOD_FROM}; số key và số dòng key lớn nhất trong phạm vi tên + giai đoạn; đủ ở `D_top30_items.csv`). "
      f"Tổng số key của 30 mặt hàng: trước {fmt(sum_items[0])}, A {fmt(sum_items[1])}, A+B {fmt(sum_items[2])}, A+B+C {fmt(sum_items[3])}.", ""] + \
     T(["#", "mặt hàng", "key trước", "lớn nhất", "key A", "lớn nhất", "key A+B", "lớn nhất", "key A+B+C", "lớn nhất"], [(r[0], r[1][:34], *[fmt(x) for x in r[4:]]) for r in item_rows]) + \
     ["", "## Giới hạn", "",
      "- Tất cả là mô phỏng chưa soát tay. Giá trung vị gần nhau chưa chứng minh cùng sản phẩm (vd. bộ 2 chiếc giá bằng 2 lần chiếc sẽ bị từ chối, nhưng cái ≈ bộ có thể là sai tên đơn vị của hồ sơ); chỉ ≥2 dòng giá mỗi bên là bằng chứng mỏng.",
      "- B: tên chứa nhau + model chung vẫn có thể nối hai pháp nhân khác nhau (vd. công ty mẹ và công ty con); cụm 1 token sau chuẩn hóa dễ nhiễu. Cần soát `merge_review_v2.csv`.",
      "- C: tiêu chí là heuristic; `theo`, tên model tiếng Việt có dấu vẫn có thể là model thật. Mục C chưa quyết định loại; chỉ ở kịch bản A+B+C là giả định.",
      "- Kịch bản không chạy lại Silver và không kiểm tác động lên Gold, độ chính xác (chưa có mẫu soát), hay trạng thái `identity_tier` thật.", ""]
(OUT / "REPORT.md").write_text("\n".join(md), encoding="utf-8")
log("xong")
