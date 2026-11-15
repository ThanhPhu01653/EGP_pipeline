"""[v4b] Mô phỏng 3 sửa định danh (B siết bằng chứng, C chỉ gắn cờ) (A đơn vị đếm, B gộp hãng chứa nhau, C model dạng mô tả). CHỈ ĐỌC Silver run 20261031_222552_210629.

Mô phỏng trong bộ nhớ; không sửa src/config/dữ liệu. Chỉ báo số, không phải quy tắc đã duyệt.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_fix_sim/v4b/simulate_v4b.py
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
OUT = ROOT / "reports/identity_fix_sim/v4b"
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


# Địa danh giữ nguyên cụm từ (không tách thành token đơn: "an phú", "bình an", "gia hưng" là tên công ty, không phải địa danh)
PLACE_PHRASES = [p.strip() for p in """hangzhou, shenzhen, suzhou, shanghai, beijing, guangzhou, ningbo, wuhan, nanjing, tianjin, wenzhou, huaian, xiamen, dongguan, foshan, hefei, jinan, qingdao,
dalian, shenyang, harbin, chongqing, chengdu, changzhou, wuxi, nantong, yangzhou, zhuhai, zhongshan, taizhou, jiaxing, shaoxing, jinhua, huzhou, yiwu, yancheng, xuzhou,
lianyungang, changsha, zhengzhou, xian, kunming, fuzhou, quanzhou, shantou, weihai, yantai, zibo, weifang, linyi, tangshan, shijiazhuang, baoding, langfang, nanchang,
guiyang, nanning, taiyuan, hohhot, urumqi, lanzhou, xining, yinchuan, lhasa, hainan, haikou, sanya, jiangsu, zhejiang, guangdong, shandong, hebei, henan, hubei, hunan,
fujian, sichuan, yunnan, anhui, jiangxi, shanxi, shaanxi, liaoning, jilin, heilongjiang, guangxi, guizhou, gansu, qinghai, ningxia, xinjiang, tibet, mongolia, taiwan,
taipei, kaohsiung, hongkong, hong kong, macau, macao, china, prc, pudong, minhang, songjiang, jiading, baoshan, longgang, nanshan, futian, luohu, pingshan, yuhang, xiaoshan,
trung quốc, thượng hải, bắc kinh, quảng châu, thâm quyến, hàng châu, tô châu, thiên tân, vũ hán, nam kinh, hồng kông,
việt nam, vietnam, viet nam, hà nội, hanoi, hồ chí minh, ho chi minh, sài gòn, saigon, hải phòng, đà nẵng, cần thơ, huế, bắc ninh, bắc giang, hải dương, hưng yên, nam định,
thái bình, ninh bình, hà nam, vĩnh phúc, phú thọ, thái nguyên, lạng sơn, quảng ninh, quảng nam, quảng ngãi, bình định, phú yên, khánh hòa, nha trang, đồng nai, bình dương,
long an, tiền giang, bến tre, vĩnh long, đồng tháp, an giang, kiên giang, cà mau, bạc liêu, sóc trăng, trà vinh, hậu giang, tây ninh, bình phước, bà rịa vũng tàu, vũng tàu,
lâm đồng, đắk lắk, đắc lắc, gia lai, kon tum, nghệ an, hà tĩnh, thanh hóa, quảng bình, quảng trị, thừa thiên huế, lào cai, yên bái, tuyên quang, hòa bình, sơn la,
điện biên, lai châu, cao bằng, bắc kạn, hà giang""".replace("\n", " ").split(",") if p.strip()]
PLACE_TOKS = [tuple(p.split()) for p in PLACE_PHRASES]

# ============================ B v4b: v3 + verdict tay + luật a (tên trần) + luật b (dấu hiệu) + luật gia công ============================
# Không ghi config. Verdict tay ưu tiên hơn luật a, b: luật a, b chỉ áp cho cụm v3 CHƯA soát tay.
PHRASES = ["trang thiết bị y tế", "thiết bị y tế", "vật tư y tế", "dược phẩm", "vtyt", "y tế"]
LEGAL = {"cpdp", "ctcp", "cp", "tnhh", "phàn", "phân"}
RX_JUNK = re.compile(r"làm từ|chất liệu|tên nhà sản xuất|tờ khai|tkhq|số đăng ký|đăng ký lưu hành|giấy phép|gpnk|\bsđk\b|\d{8,}")
MAX_KEY_LEN = 80
MIN_MODEL_LEN_V3 = 5
REVIEW = ROOT / "reports/identity_fix_sim/v3/merge_review_v3.csv"

# --- luật a (sửa): chỉ chặn TÊN TRẦN: key là đúng một địa danh, hoặc nằm trong danh sách từ chung cố định ---
PLACE_SET = {p for p in PLACE_PHRASES}
FIXED_GENERIC = {"prime", "biotech", "demo", "suture", "sản xuất thương mại"}


def is_blocked_a(key):
    return key in PLACE_SET or key in FIXED_GENERIC


# --- luật b (sửa): chỉ dùng dấu hiệu tên ghép/gia công ---
COMPOUND_TOKENS = {"csh", "nsx", "oem", "cho", "hoặc"}
COMPOUND_PHRASES = ("hãng sản xuất", "chủ sở hữu")


def is_compound_marker(key):
    t = key.split()
    return any(x in COMPOUND_TOKENS for x in t) or any(p in key for p in COMPOUND_PHRASES)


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
elig = {ml for ml in model_brands if len(ml) >= MIN_MODEL_LEN_V3 and any(ch.isdigit() for ch in ml) and ml not in generic and ml not in c_models}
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
EDGES = []
for (a, b), ms in pair_models.items():
    ta, tb = set(norm[a]), set(norm[b])
    if ta <= tb or tb <= ta:
        EDGES.append((a, b, sorted(ms)))


def components(edges):
    uf = UnionFind()
    for a, b, _ in edges:
        uf.union(a, b)
    mem = defaultdict(set)
    for k in list(uf.parent):
        mem[uf.find(k)].add(k)
    return [frozenset(m) for m in mem.values() if len(m) > 1]


rep_of = lambda c: sorted(c, key=lambda k: (-rows_idn[k], k))[0]
V3 = components(EDGES)
V3_sorted = sorted(V3, key=lambda c: (-sum(rows_idn[k] for k in c), rep_of(c)))
cid_v3 = {k: i for i, c in enumerate(V3_sorted, 1) for k in c}
assert len(V3) == 1112, f"v3 không tái hiện: {len(V3)}"
owner_v3 = {k: c for c in V3 for k in c}

# --- đọc verdict tay ---
RX_NAME = re.compile(r"^(.*) \(([\d.]+)\)$")
review = list(csv.DictReader(open(REVIEW, encoding="utf-8-sig", newline="")))
assert len(review) == 363 and all(r["verdict"] in ("dong_y", "tach", "loai_ten") for r in review), "verdict chưa điền đủ 363 dòng"
rev_cluster = {}       # cluster_id (v3) -> (cụm frozenset, verdict, dòng review)
unmatched = []
for r in review:
    names = frozenset(RX_NAME.match(x.strip()).group(1) for x in r["ten_hang (so_dong_identified)"].split(" || "))
    c = owner_v3.get(next(iter(names)))
    if c is None or c != names:
        unmatched.append(r["cluster_id"])
        continue
    rev_cluster[c] = (int(r["cluster_id"]), r["verdict"], r)
assert not unmatched, f"cụm review không khớp cụm v3: {unmatched[:5]}"
assert all(cid_v3[rep_of(c)] == v[0] for c, v in rev_cluster.items()), "cluster_id review lệch cách đánh số v3"
log(f"v4b: {len(V3)} cụm v3; {len(rev_cluster)} cụm đã soát tay; {len(V3) - len(rev_cluster)} cụm chưa soát")


def parse_exclusions(members, field):
    """Tên cần tách/loại trong một cụm. Khớp đúng key trước; nếu không có và không phải '(trần)' thì khớp chuỗi con trong CÁC THÀNH VIÊN của cụm."""
    out, notes = set(), []
    for raw in [x.strip() for x in field.split(";") if x.strip()]:
        tran = "(trần)" in raw
        name = re.sub(r"\(.*?\)", "", raw).strip()
        if name.startswith("tên ghép "):
            name = name[len("tên ghép "):].strip()
        if name in members:
            out.add(name)
            notes.append((raw, "dung_key", [name]))
            continue
        if tran:
            notes.append((raw, "KHONG_TIM_THAY", []))
            continue
        hit = sorted(m for m in members if name in m)
        out.update(hit)
        notes.append((raw, "chuoi_con" if hit else "KHONG_TIM_THAY", hit))
    return out, notes


manual_excl = {}        # key -> cluster_id v3
manual_rows = []
for c, (cid, verdict, r) in rev_cluster.items():
    if verdict in ("tach", "loai_ten"):
        ex, notes = parse_exclusions(c, r["ten_can_tach_hoac_loai"])
        for k in ex:
            manual_excl[k] = cid
        for raw, how, hit in notes:
            manual_rows.append((cid, verdict, raw, how, " || ".join(f"{k} ({rows_idn[k]})" for k in hit), sum(rows_idn[k] for k in hit), r["nguon_verdict"]))
write_csv("manual_exclusions.csv", ["cluster_id_v3", "verdict", "muc_trong_ten_can_tach_hoac_loai", "cach_khop", "key_bi_tach", "so_dong", "nguon_verdict"], sorted(manual_rows, key=lambda x: (x[0], x[2])))
unresolved = [m for m in manual_rows if m[3] == "KHONG_TIM_THAY"]
log(f"manual: {len(manual_excl)} key bị tách/loại; mục không khớp được: {len(unresolved)}")

blocked_a = {k for k in rows_idn if is_blocked_a(k)}
marker = {k for k in rows_idn if is_compound_marker(k)}
# Đối chiếu: hàm trong src/equipment_normalization/identity_fixes.py (dùng ở Silver) cho kết quả y hệt mô phỏng
from equipment_normalization import identity_fixes as _fx  # noqa: E402
assert PLACE_SET == set(_fx.PLACE_NAMES) and FIXED_GENERIC == set(_fx.FIXED_GENERIC_NAMES)
assert blocked_a == {k for k in rows_idn if _fx.is_bare_name(k)} and marker == {k for k in rows_idn if _fx.is_compound_name(k)}
_mo_ta_rows = {rid for rid, m, eq in q("select rid, model_raw, eq from idr") if _fx.is_model_mo_ta(m, eq)}
assert _mo_ta_rows == set(flag_c), "is_model_mo_ta lệch cờ C của mô phỏng"


def build(use_a=True, use_b=True, use_manual=True):
    """Trả về (danh sách cụm, thông tin). Cụm đã soát tay: áp verdict tay, KHÔNG áp luật a, b. Cụm chưa soát: áp luật a, b."""
    edges_of = defaultdict(list)
    for a, b, ms in EDGES:
        edges_of[owner_v3[a]].append((a, b, ms))
    out, removed_ab, changed_ab, changed_manual = [], defaultdict(list), [], []
    for c in V3:
        edges = edges_of[c]
        if c in rev_cluster:
            if use_manual and rev_cluster[c][1] in ("tach", "loai_ten"):
                ex = {k for k in c if k in manual_excl}
                edges = [e for e in edges if e[0] not in ex and e[1] not in ex]
                new = components(edges)
                out += new
                if set(new) != {c}:
                    changed_manual.append(c)
            else:
                out.append(c)
        else:
            drop = set()
            if use_a:
                drop |= {k for k in c if k in blocked_a}
            if use_b:
                drop |= {k for k in c if k in marker}
            if drop:
                edges = [e for e in edges if e[0] not in drop and e[1] not in drop]
                new = components(edges)
                out += new
                for k in drop:
                    removed_ab[k] = c
                if set(new) != {c}:
                    changed_ab.append(c)
            else:
                out.append(c)
    return out, {"removed_ab": removed_ab, "changed_ab": changed_ab, "changed_manual": changed_manual}


def to_map(clusters):
    return {k: rep_of(c) for c in clusters for k in c if k != rep_of(c)}


VAR = {"v3": (False, False, False), "v3+tay": (False, False, True), "v3+a+b (không tay)": (True, True, False), "v3+tay+a": (True, False, True),
       "v3+tay+b": (False, True, True), "v4b = v3+tay+a+b": (True, True, True)}
res = {}
for name, (ua, ub, um) in VAR.items():
    cl, info = build(ua, ub, um)
    res[name] = {"clusters": cl, "map": to_map(cl), "info": info}
    res[name]["rows_changed"] = sum(rows_idn[k] for k in res[name]["map"])
    log(f"{name}: {len(cl)} cụm; {len(res[name]['map'])} hãng đổi tên; {res[name]['rows_changed']} dòng đổi hãng; cụm v3 bị đổi do a/b: {len(info['changed_ab'])}; do tay: {len(info['changed_manual'])}")
assert len(res["v3"]["clusters"]) == 1112 and res["v3"]["rows_changed"] == 89177
F = res["v4b = v3+tay+a+b"]
tay = res["v3+tay"]
ra = res["v3+tay+a"]["info"]["changed_ab"]
rb = res["v3+tay+b"]["info"]["changed_ab"]
rab = F["info"]["changed_ab"]
set_before = {frozenset(c) for c in tay["clusters"]}
# số cụm v3 bị đổi do luật a+b = cụm chưa soát có thay đổi; ngoài ra số cụm bị đổi do verdict tay
n_manual_changed = len(F["info"]["changed_manual"])
n_ab_changed = len(rab)

_reviewed_keys = {k for c in rev_cluster for k in c}
assert set(_fx.build_alias_clusters([(a, b) for a, b, _ in EDGES], _reviewed_keys, set(manual_excl))) == set(F["clusters"]), "build_alias_clusters lệch mô phỏng"
_OLD_RULE = {"location_phrases": ()}   # luật chọn đại diện cũ (trước 15/11): chỉ nhiều dòng nhất
assert {k: _fx.choose_representative(c, rows_idn, _OLD_RULE) for c in F["clusters"] for k in c if k != _fx.choose_representative(c, rows_idn, _OLD_RULE)} == F["map"]
# --- key bị luật a, b tác động: bị loại khỏi cạnh trong cụm chưa soát tay ---
removed = F["info"]["removed_ab"]
rows_a = [(k, rows_idn[k], cid_v3[k], "luat_a_ten_tran" if k in blocked_a else "", "luat_b_dau_hieu" if k in marker else "") for k in removed]
rows_a.sort(key=lambda r: -r[1])
write_csv("rule_ab_affected_keys.csv", ["manufacturer_key", "so_dong_identified", "cum_v3", "luat_a", "luat_b"], rows_a)
write_csv("rule_a_blocked_keys.csv", ["manufacturer_key", "so_dong_identified", "trong_cum_v3_chua_soat", "cum_v3", "ly_do"],
          sorted([(k, rows_idn[k], "yes" if k in owner_v3 and owner_v3[k] not in rev_cluster else ("trong_cum_da_soat" if k in owner_v3 else "khong_trong_cum_v3"),
                   cid_v3.get(k, ""), "dia_danh" if k in PLACE_SET else "tu_chung_co_dinh") for k in blocked_a], key=lambda r: -r[1]))
# so sánh: key lớn bị tác động
big_aff = [r for r in rows_a if r[1] >= 1000]
# key đổi đại diện so với v3 do a/b (so v3+tay với v4b)
allk = set(tay["map"]) | set(F["map"])
chg_map = [k for k in allk if tay["map"].get(k, k) != F["map"].get(k, k)]
big_map = [(k, rows_idn[k]) for k in chg_map if rows_idn[k] >= 1000]
rows_chg_ab = sum(rows_idn[k] for k in chg_map)
log(f"key bị luật a/b loại khỏi cạnh: {len(removed)}; ≥1000 dòng: {len(big_aff)}; key đổi đại diện do a/b: {len(chg_map)} ({rows_chg_ab} dòng), ≥1000 dòng: {len(big_map)}")

# --- danh sách cụm đổi ---
new_of = {k: i for i, c in enumerate(F["clusters"]) for k in c}


def desc(c):
    return " || ".join(f"{k} ({rows_idn[k]})" for k in sorted(c, key=lambda k: (-rows_idn[k], k)))


chg_rows = []
for c in rab:
    parts = defaultdict(list)
    for k in c:
        parts[new_of.get(k, -1)].append(k)
    cause = []
    ca = [k for k in c if k in removed and k in blocked_a]
    cb = [k for k in c if k in removed and k in marker]
    if ca:
        cause.append("luat_a: " + "; ".join(ca[:5]))
    if cb:
        cause.append("luat_b: " + "; ".join(cb[:5]))
    d_rows = sum(rows_idn[k] for k in c if tay["map"].get(k, k) != F["map"].get(k, k))
    chg_rows.append((cid_v3[rep_of(c)], len(c), sum(rows_idn[k] for k in c), d_rows, " | ".join(cause), desc(c),
                     " ## ".join(" / ".join(f"{k} ({rows_idn[k]})" for k in sorted(v, key=lambda k: -rows_idn[k])[:4]) + (" [đứng riêng]" if p == -1 else "") for p, v in parts.items())))
chg_rows.sort(key=lambda r: -r[3])
write_csv("rule_ab_changed_clusters.csv", ["cum_v3", "so_ten_v3", "dong_v3", "dong_doi_dai_dien", "nguyen_nhan", "ten_v3 (so_dong)", "cac_manh_sau_a_b"], chg_rows)
man_rows = []
for c in F["info"]["changed_manual"]:
    cid, verdict, r = rev_cluster[c]
    parts = defaultdict(list)
    for k in c:
        parts[new_of.get(k, -1)].append(k)
    man_rows.append((cid, verdict, len(c), sum(rows_idn[k] for k in c), desc(c), " ## ".join(" / ".join(f"{k} ({rows_idn[k]})" for k in sorted(v, key=lambda k: -rows_idn[k])[:4]) + (" [đứng riêng]" if p == -1 else "") for p, v in parts.items())))
write_csv("manual_changed_clusters.csv", ["cum_v3", "verdict", "so_ten_v3", "dong_v3", "ten_v3 (so_dong)", "cac_manh_sau_tay"], sorted(man_rows, key=lambda r: -r[3]))
write_csv("B_clusters_v4b.csv", ["cum", "so_ten", "so_dong_identified", "ten_hang (so_dong)"],
          [(i, len(c), sum(rows_idn[k] for k in c), desc(c)) for i, c in enumerate(sorted(F["clusters"], key=lambda c: (-sum(rows_idn[k] for k in c), rep_of(c))), 1)])
write_csv("alias_map_v4b.csv", ["manufacturer_key", "dai_dien", "so_dong_identified"], sorted([(k, v, rows_idn[k]) for k, v in F["map"].items()], key=lambda r: (-r[2], r[0])))
# thông tin: cụm đã soát dong_y có chứa tên trần bị chặn hoặc tên ghép dấu hiệu (verdict tay ưu tiên nên vẫn gộp)
dy_blocked = [(cid_v3[rep_of(c)], k) for c, v in rev_cluster.items() if v[1] == "dong_y" for k in c if k in blocked_a or k in marker]
write_csv("info_dong_y_clusters_with_blocked_or_compound.csv", ["cum_v3", "manufacturer_key", "so_dong_identified", "loai"],
          [(cid, k, rows_idn[k], ("luat_a " if k in blocked_a else "") + ("luat_b" if k in marker else "")) for cid, k in dy_blocked])

# kiểm tra cụ thể
chk_sg = (new_of.get("nhựa y tế sài gòn") is not None and new_of.get("nhựa y tế sài gòn") == new_of.get("nhựa y tế việt nam"))

# --- tác động B0 ---
con.execute("create table mapA(mk varchar, ml varchar, u varchar, r varchar)")
con.executemany("insert into mapA values (?, ?, ?, ?)", [(a, b, c, d) for (a, b, c), d in unit_map.items()])
for tag, name in (("v3", "v3"), ("v4b", "v4b = v3+tay+a+b"), ("tay", "v3+tay")):
    con.execute(f"create table mapB_{tag}(k varchar, r varchar)")
    con.executemany(f"insert into mapB_{tag} values (?, ?)", list(res[name]["map"].items()))
con.execute("""create table sc as select i.rid, i.eq, i.pub, i.mk mk0, i.ml, i.uc uc0, coalesce(a.r, i.uc) uc_a, coalesce(b3.r, i.mk) mk_v3, coalesce(bt.r, i.mk) mk_tay, coalesce(b4.r, i.mk) mk_v4b
    from idr i left join mapA a on a.mk = i.mk and a.ml = i.ml and a.u = i.uc left join mapB_v3 b3 on b3.k = i.mk left join mapB_tay bt on bt.k = i.mk left join mapB_v4b b4 on b4.k = i.mk""")
SCEN = [("0_hien_tai", "mk0", "uc0"), ("A", "mk0", "uc_a"), ("A+B_v3", "mk_v3", "uc_a"), ("A+B_v3+tay", "mk_tay", "uc_a"), ("A+B_v4b (tay + luật a, b)", "mk_v4b", "uc_a")]
dens, tops = [], {}
for name, mkc, ucc in SCEN:
    con.execute(f"create or replace table sz as select {mkc} k1, ml k2, {ucc} k3, count(*) n from sc group by 1, 2, 3")
    nk = q("select count(*) from sz")[0][0]
    row = [name, N_ID, nk, q("select count(*) from sz where n = 1")[0][0]]
    for th in (10, 100):
        k, r = q(f"select count(*), coalesce(sum(n), 0) from sz where n >= {th}")[0]
        row += [k, r]
    dens.append(row)
    tops[name] = q("select k1, k2, k3, n from sz order by n desc, k1, k2, k3 limit 50")
write_csv("D_b0_density.csv", ["kich_ban", "dong_identified", "so_key", "key_1_dong", "key_ge10", "dong_ge10", "key_ge100", "dong_ge100"], dens)
write_csv("D_b0_top50.csv", ["kich_ban", "rank", "manufacturer_key", "model_loose", "unit_compare", "so_dong"], [(n, rk, a, b, c, v) for n in tops for rk, (a, b, c, v) in enumerate(tops[n], 1)])
fin = dens[-1]
pct_ge10 = 100.0 * fin[5] / fin[1]
gate = {"cum_v3_doi_do_a_b": (n_ab_changed, 60, n_ab_changed > 60), "pct_dong_key_ge10": (round(pct_ge10, 2), 45.0, pct_ge10 < 45.0),
        "key_ge1000_bi_tac_dong": (len(big_aff) + len(big_map), 0, bool(big_aff or big_map))}
gate_stop = any(v[2] for v in gate.values())
write_csv("gate_check.csv", ["dieu_kien", "gia_tri", "nguong", "vi_pham"], [(k, v[0], v[1], v[2]) for k, v in gate.items()])
log(f"CỔNG: {gate} → {'DỪNG' if gate_stop else 'QUA'}")

# ============================ REPORT.md ============================
T = lambda h, rows: ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
d_v3 = dens[2]
cnt_v = defaultdict(int)
for r in review:
    cnt_v[r["verdict"]] += 1
md = ["# v4b — v3 + verdict tay + luật a (tên trần) + luật b (dấu hiệu) + luật gia công (mô phỏng, chỉ đọc)", "",
      f"Nguồn: Silver run `{RUN}` ({fmt(N_ALL)} dòng; identified {fmt(N_ID)}; {fmt(dens[0][2])} `comparison_key`). Script `reports/identity_fix_sim/v4b/simulate_v4b.py`. Mô phỏng trong bộ nhớ; bước này **không ghi config**. "
      "Biến thể `v3` tái hiện đúng 1.112 cụm / 89.177 dòng (assert).", "",
      "## Đầu vào và quy tắc", "",
      f"- `v3/merge_review_v3.csv`: 363 dòng, verdict `dong_y` {cnt_v['dong_y']}, `tach` {cnt_v['tach']}, `loai_ten` {cnt_v['loai_ten']}; nguồn: " + ", ".join(f"{k} {v}" for k, v in sorted({x: sum(1 for r in review if r['nguon_verdict'] == x) for x in {r['nguon_verdict'] for r in review}}.items())) +
      ". Cả 363 cụm khớp đúng cụm v3 (so theo tên) và đúng cách đánh số `cluster_id`.",
      "- `tach` và `loai_ten` xử lý giống nhau: tên trong `ten_can_tach_hoac_loai` rời cụm, đứng riêng, không làm bí danh và không làm cầu nối. Tên khớp đúng key trước; nếu không có và không có ghi chú `(trần)` thì khớp chuỗi con trong các thành viên của cụm (vd `npa de mexico` → mọi key có chuỗi này; `tên ghép huaian helen`). Chi tiết từng mục: `manual_exclusions.csv` (mục không khớp được: " + str(len(unresolved)) + ").",
      "- **Verdict tay ưu tiên hơn luật a, b**: luật a, b chỉ áp cho 749 cụm v3 chưa soát tay (363 cụm đã soát giữ theo verdict). Cụm `dong_y` giữ nguyên như v3.",
      f"- **Luật a (sửa)**: chỉ chặn tên trần: key là đúng một địa danh (cụm từ tên tỉnh/thành Trung Quốc, Việt Nam; {len(PLACE_SET)} cụm) hoặc thuộc {{{', '.join(sorted(FIXED_GENERIC))}}}. Không chặn dạng ngành + địa danh (`dược vật tư y tế hải dương`...).",
      "- **Luật b (sửa)**: chỉ dùng dấu hiệu `csh`, `nsx`, `hãng sản xuất`, `chủ sở hữu`, `oem`, `cho`, `hoặc` (bỏ tiêu chí \"chứa tên hai cụm\").",
      "- **Luật gia công (chốt 15/11)**: công ty con cùng chủ sở hữu thì gộp (B. Braun–Aesculap, Abbott–St. Jude); tên ghép gia công \"A sản xuất cho B\" đứng riêng (không gộp vào A, không gộp vào B); tên trần của mỗi hãng vẫn ở cụm của hãng đó. Trong mô phỏng: tên ghép (dấu hiệu) bị loại khỏi mọi cạnh trong cụm chưa soát.", "",
      "## Kết quả", ""] + T(["biến thể", "số cụm", "hãng đổi tên", "dòng đổi hãng", "cụm v3 bị đổi do verdict tay", "cụm v3 bị đổi do luật a, b (chưa soát)"],
                         [(n, fmt(len(res[n]["clusters"])), fmt(len(res[n]["map"])), fmt(res[n]["rows_changed"]), len(res[n]["info"]["changed_manual"]), len(res[n]["info"]["changed_ab"])) for n in res]) + \
     ["", f"**v4b**: {fmt(len(F['clusters']))} cụm; {fmt(len(F['map']))} hãng đổi tên; **{fmt(F['rows_changed'])} dòng đổi hãng** ({pct(F['rows_changed'], N_ID)}); **{n_ab_changed} cụm v3 bị đổi do luật a+b** (luật a riêng: {len(ra)}; luật b riêng: {len(rb)}); {n_manual_changed} cụm v3 bị đổi do verdict tay.",
      f"`nhựa y tế sài gòn` chung cụm với `nhựa y tế việt nam`: {'CÓ' if chk_sg else 'không'}.", "",
      "### B0", ""] + T(["kịch bản", "số key", "key 1 dòng", "key ≥10 (dòng; %)", "key ≥100 (dòng; %)"],
                        [(r[0], fmt(r[2]), fmt(r[3]), f"{fmt(r[4])} ({fmt(r[5])}; {pct(r[5], r[1])})", f"{fmt(r[6])} ({fmt(r[7])}; {pct(r[7], r[1])})") for r in dens]) + \
     ["", "### Key bị luật a chặn (tên trần)", "",
      f"Toàn Silver identified có {len(blocked_a)} key thuộc luật a ({fmt(sum(rows_idn[k] for k in blocked_a))} dòng); {len([k for k in blocked_a if k in owner_v3 and owner_v3[k] not in rev_cluster])} nằm trong cụm v3 chưa soát (bị loại khỏi cạnh). Đủ danh sách: `rule_a_blocked_keys.csv`. Key nằm trong cụm chưa soát:", ""] + \
     T(["key", "dòng", "cụm v3", "lý do"], [(k, fmt(rows_idn[k]), cid_v3[k], "địa danh" if k in PLACE_SET else "từ chung cố định") for k in sorted((k for k in blocked_a if k in owner_v3 and owner_v3[k] not in rev_cluster), key=lambda k: -rows_idn[k])]) + \
     ["", f"### Key bị luật b (tên ghép dấu hiệu) tách khỏi cụm chưa soát: {len([k for k in removed if k in marker])} key", "", "Đủ danh sách cùng luật a: `rule_ab_affected_keys.csv`. 15 key nhiều dòng nhất:", ""] + \
     T(["key", "dòng", "cụm v3"], [(k[:100], fmt(n), c) for k, n, c, la, lb in [r for r in rows_a if r[4]][:15]]) + \
     ["", "### Cụm v3 chưa soát bị đổi bởi luật a, b (10 cụm đổi nhiều dòng nhất)", "", "Đủ: `rule_ab_changed_clusters.csv`.", ""] + \
     T(["cụm v3", "số tên", "dòng đổi", "nguyên nhân", "tên (dòng)"], [(r[0], r[1], fmt(r[3]), r[4][:80], r[5][:110]) for r in chg_rows[:10]]) + \
     ["", "### Cổng dừng", ""] + T(["điều kiện", "giá trị", "ngưỡng dừng", "vi phạm"], [
         ("số cụm v3 bị đổi do luật a+b", n_ab_changed, "> 60", "CÓ" if gate["cum_v3_doi_do_a_b"][2] else "không"),
         ("% dòng ở key ≥10", f"{pct_ge10:.2f}%".replace(".", ","), "< 45%", "CÓ" if gate["pct_dong_key_ge10"][2] else "không"),
         ("key ≥1.000 dòng bị luật a/b tác động (bị loại khỏi cạnh hoặc đổi đại diện)", f"{len(big_aff)} bị loại khỏi cạnh; {len(big_map)} đổi đại diện", "≥ 1", "CÓ" if gate["key_ge1000_bi_tac_dong"][2] else "không")]) + \
     [f"", f"Kết luận cổng: **{'DỪNG: có điều kiện vi phạm' if gate_stop else 'QUA'}**. Số dòng đổi đại diện do luật a, b so với v3+tay: {fmt(rows_chg_ab)} ({len(chg_map)} key).",
      "", "## Thông tin thêm", "",
      f"- {len(dy_blocked)} key trong cụm đã soát `dong_y` thuộc tên trần/dấu hiệu tên ghép; do verdict tay ưu tiên nên vẫn gộp như v3 (`info_dong_y_clusters_with_blocked_or_compound.csv`). Nếu chủ dự án muốn luật gia công áp cả vào các cụm này thì cần quyết định riêng.",
      "- Bí danh cuối cùng (key → đại diện) của v4b: `alias_map_v4b.csv` (chưa ghi vào config).", "",
      "## Giới hạn", "",
      "- Mô phỏng chưa kiểm tay phần luật a, b (cụm chưa soát). Khớp chuỗi con cho mục `ten_can_tach_hoac_loai` không có key đúng là suy luận; xem `manual_exclusions.csv`.",
      "- Chưa ghi config, chưa chạy Silver/Gold mẫu/test trong bước này.", ""]
(OUT / "REPORT.md").write_text("\n".join(md), encoding="utf-8")
log("xong")
