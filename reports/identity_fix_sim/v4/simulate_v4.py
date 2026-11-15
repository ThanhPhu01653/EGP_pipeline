"""[v4] Mô phỏng 3 sửa định danh (B siết bằng chứng, C chỉ gắn cờ) (A đơn vị đếm, B gộp hãng chứa nhau, C model dạng mô tả). CHỈ ĐỌC Silver run 20261031_222552_210629.

Mô phỏng trong bộ nhớ; không sửa src/config/dữ liệu. Chỉ báo số, không phải quy tắc đã duyệt.
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_fix_sim/v4/simulate_v4.py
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
OUT = ROOT / "reports/identity_fix_sim/v4"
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


# ============================ B v4: v3 + luật a (danh sách chặn) + luật b (tên ghép không làm cầu nối) ============================
# Không ghi config. Chỉ mô phỏng; so sánh bốn biến thể: v3, v3+a, v3+b, v3+a+b.
PHRASES = ["trang thiết bị y tế", "thiết bị y tế", "vật tư y tế", "dược phẩm", "vtyt", "y tế"]
LEGAL = {"cpdp", "ctcp", "cp", "tnhh", "phàn", "phân"}
RX_JUNK = re.compile(r"làm từ|chất liệu|tên nhà sản xuất|tờ khai|tkhq|số đăng ký|đăng ký lưu hành|giấy phép|gpnk|\bsđk\b|\d{8,}")
MAX_KEY_LEN = 80
MIN_MODEL_LEN_V3 = 5

# --- luật a: tên hãng chỉ gồm địa danh hoặc từ chung (mọi token của key thuộc danh sách) ---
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
GENERIC = """prime suture sutures demo sản xuất thương mại dịch vụ và the of and for medical medic health healthcare care group international intl industrial industry industries
trading trade import export company co ltd limited corp corporation inc llc gmbh sa srl pvt pte sdn bhd factory manufacturing manufacture manufacturer technology tech
science scientific pharma pharmaceutical pharmaceuticals surgical instrument instruments equipment device devices products product supplies supply systems system
plastic plastics global new công ty cổ phần trách nhiệm hữu hạn tnhh cp ctcp cpdp thiết bị vật tư dược phẩm kỹ thuật công nghệ đầu tư xuất nhập khẩu tổng hợp
hãng nhà máy cơ sở xưởng chi nhánh sản phẩm phân phối bio biotech labs laboratory laboratories lab y tế vtyt""".split()
GENERIC_SET = set(GENERIC)


def is_blocked_a(key):
    """Key chỉ gồm (cụm) địa danh và/hoặc từ chung; phủ toàn bộ token bằng quy hoạch động."""
    t = tuple(key.split())
    if not t:
        return False
    ok = [False] * (len(t) + 1)
    ok[len(t)] = True
    for i in range(len(t) - 1, -1, -1):
        if t[i] in GENERIC_SET and ok[i + 1]:
            ok[i] = True
            continue
        for ph in PLACE_TOKS:
            if t[i:i + len(ph)] == ph and ok[i + len(ph)]:
                ok[i] = True
                break
    return ok[0]


# --- luật b: tên ghép hai hãng ---
COMPOUND_TOKENS = {"csh", "nsx", "oem", "cho"}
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
EDGES = []        # (a, b, models) cạnh v3: chứa nhau trực tiếp + model chung hợp lệ
for (a, b), ms in pair_models.items():
    ta, tb = set(norm[a]), set(norm[b])
    if ta <= tb or tb <= ta:
        EDGES.append((a, b, sorted(ms)))
blocked_a = {k for k in rows_idn if is_blocked_a(k)}
marker = {k for k in rows_idn if is_compound_marker(k)}
log(f"v4: cạnh v3 {len(EDGES)}; key bị chặn luật a: {len(blocked_a)} ({fmt(sum(rows_idn[k] for k in blocked_a))} dòng); key tên ghép theo dấu hiệu (luật b): {len(marker)}")


def union_clusters(edges):
    uf = UnionFind()
    for a, b, _ in edges:
        uf.union(a, b)
    mem = defaultdict(set)
    for k in list(uf.parent):
        mem[uf.find(k)].add(k)
    return [frozenset(m) for m in mem.values()]


def find_compound_by_names(core_clusters, exclude):
    """Key chứa trọn tên (key thành viên) của >=2 cụm lõi khác nhau ở hai vị trí token KHÔNG chồng nhau (trừ chính nó và các key đã là tên ghép).
    Hai tên chồng nhau (vd 'abbott' và 'abbott ireland') chỉ là tên lồng nhau, không phải hai hãng riêng biệt."""
    by_first = defaultdict(list)
    owner = {}
    for ci, c in enumerate(core_clusters):
        for n in c:
            if n in exclude or len(n.split()) == 0:
                continue
            by_first[n.split()[0]].append(n)
            owner[n] = ci
    found = {}
    for k in rows_idn:
        t = k.split()
        hits = []                       # (bắt đầu, kết thúc, cụm)
        for pos, w in enumerate(t):
            for n in by_first.get(w, ()):
                if n == k:
                    continue
                nt = n.split()
                if t[pos:pos + len(nt)] == nt:
                    hits.append((pos, pos + len(nt), owner[n]))
        ok = False
        for i, h1 in enumerate(hits):
            for h2 in hits[i + 1:]:
                if h1[2] != h2[2] and (h1[1] <= h2[0] or h2[1] <= h1[0]):
                    ok = True
                    break
            if ok:
                break
        if ok:
            found[k] = sorted({h[2] for h in hits})
    return found


def build(use_a, use_b, names=True):
    """Trả về (clusters:list[frozenset], info). info ghi key bị chặn/tên ghép tác động."""
    edges = list(EDGES)
    dropped_a = []
    if use_a:
        kept = []
        for e in edges:
            if e[0] in blocked_a or e[1] in blocked_a:
                dropped_a.append(e)
            else:
                kept.append(e)
        edges = kept
    compound = {}
    if use_b:
        # bước 1: cụm lõi bỏ các key tên ghép theo dấu hiệu; bước 2: tìm key chứa trọn tên hai cụm lõi
        mk_edges = [e for e in edges if e[0] not in marker and e[1] not in marker]
        core = union_clusters(mk_edges)
        by_names = find_compound_by_names(core, exclude=(marker | blocked_a) if use_a else marker) if names else {}
        compound = {k: "dau_hieu" for k in marker}
        for k in by_names:
            compound.setdefault(k, "chua_ten_2_cum")
        base_edges = [e for e in edges if e[0] not in compound and e[1] not in compound]
        base = union_clusters(base_edges)
        owner = {n: i for i, c in enumerate(base) for n in c}
        # key tên ghép chỉ được gắn vào MỘT cụm (cụm có nhiều model chung nhất với nó), không nối hai cụm
        attach = defaultdict(lambda: defaultdict(int))
        dropped_b = []
        for a, b, ms in edges:
            if a in compound and b in compound:
                dropped_b.append((a, b, ms))
                continue
            if a in compound or b in compound:
                k, o = (a, b) if a in compound else (b, a)
                if o in owner:
                    attach[k][owner[o]] += len(ms)
                else:
                    dropped_b.append((a, b, ms))
        clusters = [set(c) for c in base]
        n_multi = 0
        for k, d in attach.items():
            best = max(d, key=lambda i: (d[i], sum(rows_idn[n] for n in clusters[i]), -i))
            clusters[best].add(k)
            if len(d) >= 2:
                n_multi += 1
                dropped_b += [(k, "cụm " + str(i), d[i]) for i in d if i != best]
        return [frozenset(c) for c in clusters if len(c) > 1], {"dropped_a": dropped_a, "compound": compound, "dropped_b": dropped_b, "n_multi": n_multi}
    return union_clusters(edges), {"dropped_a": dropped_a, "compound": compound, "dropped_b": [], "n_multi": 0}


def rep_of(c):
    return sorted(c, key=lambda k: (-rows_idn[k], k))[0]


def to_map(clusters):
    return {k: rep_of(c) for c in clusters for k in c if k != rep_of(c)}


VARIANTS = {"v3": (False, False, True), "v3+a": (True, False, True), "v3+b": (False, True, True), "v3+a+b": (True, True, True), "v3+a+b(chỉ dấu hiệu i)": (True, True, False)}
res = {}
for name, (ua, ub, nm) in VARIANTS.items():
    cl, info = build(ua, ub, nm)
    res[name] = {"clusters": cl, "map": to_map(cl), "info": info}
    res[name]["rows_changed"] = sum(rows_idn[k] for k in res[name]["map"])
    log(f"{name}: {len(cl)} cụm; {len(res[name]['map'])} hãng đổi tên; {res[name]['rows_changed']} dòng đổi hãng")
base3 = res["v3"]
set_v3 = set(base3["clusters"])
# kiểm tra: biến thể v3 trong v4 phải khớp mô phỏng v3 đã chạy (1.112 cụm; 89.177 dòng; 1.760 hãng)
assert len(base3["clusters"]) == 1112 and base3["rows_changed"] == 89177 and len(base3["map"]) == 1760, "v3 không tái hiện được"


def changed_clusters(newv):
    sn = set(res[newv]["clusters"])
    return [c for c in base3["clusters"] if c not in sn]


rows_stat = []
for name in ("v3+a", "v3+b", "v3+a+b", "v3+a+b(chỉ dấu hiệu i)"):
    ch = changed_clusters(name)
    # dòng đổi hãng so với v3: key có đại diện khác nhau giữa v3 và biến thể
    allk = set(base3["map"]) | set(res[name]["map"])
    diff_rows = sum(rows_idn[k] for k in allk if base3["map"].get(k, k) != res[name]["map"].get(k, k))
    rows_stat.append((name, len(res[name]["clusters"]), len(res[name]["map"]), res[name]["rows_changed"], len(ch), sum(sum(rows_idn[k] for k in c) for c in ch), diff_rows))
write_csv("rule_ab_summary.csv", ["bien_the", "so_cum", "so_hang_doi_ten", "so_dong_doi_hang", "so_cum_v3_bi_doi", "tong_dong_cua_cum_v3_bi_doi", "so_dong_doi_dai_dien_so_voi_v3"], rows_stat)

# --- chi tiết luật a: key bị chặn đang nằm trong cụm v3 nào
cid_v3 = {k: i for i, c in enumerate(sorted(base3["clusters"], key=lambda c: (-sum(rows_idn[k] for k in c), rep_of(c))), 1) for k in c}
write_csv("rule_a_blocked_keys.csv", ["manufacturer_key", "so_dong_identified", "cum_v3", "ten_trong_cum_v3", "ly_do"],
          sorted([(k, rows_idn[k], cid_v3.get(k, ""), "yes" if k in cid_v3 else "",
                   ("tu_chung" if all(x in GENERIC_SET for x in k.split()) else "dia_danh/dia_danh+tu_chung"))
                  for k in blocked_a if k in cid_v3], key=lambda r: -r[1]))
write_csv("rule_b_compound_keys.csv", ["manufacturer_key", "so_dong_identified", "loai", "cum_v3"],
          sorted([(k, rows_idn[k], v, cid_v3.get(k, "")) for k, v in res["v3+b"]["info"]["compound"].items() if k in cid_v3], key=lambda r: -r[1]))

# --- 30 cụm v3 đổi nhiều dòng nhất (a+b), kèm cụm mới tương ứng
mp_old, mp_new = base3["map"], res["v3+a+b"]["map"]
new_of = {k: i for i, c in enumerate(res["v3+a+b"]["clusters"]) for k in c}
a_keys, b_keys = blocked_a, set(res["v3+a+b"]["info"]["compound"])
top = []
for c in base3["clusters"]:
    r_changed = sum(rows_idn[k] for k in c if mp_old.get(k, k) != mp_new.get(k, k))
    if r_changed == 0 and c in set(res["v3+a+b"]["clusters"]):
        continue
    parts = defaultdict(list)
    for k in c:
        parts[new_of.get(k, -1)].append(k)
    cause = []
    ca = [k for k in c if k in a_keys]
    cb = [k for k in c if k in b_keys and k not in a_keys]
    if ca:
        cause.append("luat_a: " + "; ".join(ca[:4]))
    if cb:
        cause.append("luat_b: " + "; ".join(cb[:4]))
    top.append((r_changed, c, parts, cause))
top.sort(key=lambda t: (-t[0], rep_of(t[1])))
cid_sorted = cid_v3
write_csv("rule_ab_changed_clusters.csv", ["cum_v3", "so_ten_v3", "dong_v3", "dong_doi_dai_dien", "so_manh_moi", "nguyen_nhan", "ten_v3 (so_dong)", "cac_manh_moi"],
          [(cid_sorted[rep_of(c)], len(c), sum(rows_idn[k] for k in c), r, len([p for p in parts if p != -1]) + (1 if -1 in parts else 0), " | ".join(cause),
            " || ".join(f"{k} ({rows_idn[k]})" for k in sorted(c, key=lambda k: -rows_idn[k])),
            " ## ".join(" / ".join(sorted(v, key=lambda k: -rows_idn[k])[:4]) + (" [không còn trong cụm nào]" if p == -1 else "") for p, v in parts.items()))
           for r, c, parts, cause in top])
top30 = top[:30]
write_csv("rule_ab_top30_changes.csv", ["hang", "cum_v3", "so_ten_v3", "dong_v3", "dong_doi_dai_dien", "nguyen_nhan", "ten_v3 (so_dong)", "cac_manh_moi_sau_a_b", "verdict", "ghi_chu"],
          [(i, cid_sorted[rep_of(c)], len(c), sum(rows_idn[k] for k in c), r, " | ".join(cause),
            " || ".join(f"{k} ({rows_idn[k]})" for k in sorted(c, key=lambda k: -rows_idn[k])),
            " ## ".join(" / ".join(f"{k} ({rows_idn[k]})" for k in sorted(v, key=lambda k: -rows_idn[k])[:4]) + (" [không còn trong cụm nào]" if p == -1 else "") for p, v in parts.items()), "", "")
           for i, (r, c, parts, cause) in enumerate(top30, 1)])

# --- cụm nghi nối chuỗi trên kết quả a+b
edge_models = {frozenset((a, b)): ms for a, b, ms in EDGES}


def contains(a, b):
    ta, tb = set(norm[a]), set(norm[b])
    return ta <= tb or tb <= ta


def chain_flag(c):
    names = sorted(c, key=lambda k: (-rows_idn[k], k))
    lit = 0
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            if frozenset((x, y)) not in edge_models and not contains(x, y) and not (brand_elig[x] & brand_elig[y]):
                lit += 1
    return lit


sus = {n: sum(1 for c in res[n]["clusters"] if chain_flag(c)) for n in res}
write_csv("B_clusters_v4.csv", ["cum", "so_ten", "so_dong_identified", "cum_nghi_noi_chuoi", "ten_hang (so_dong)"],
          [(i, len(c), sum(rows_idn[k] for k in c), "co" if chain_flag(c) else "", " || ".join(f"{k} ({rows_idn[k]})" for k in sorted(c, key=lambda k: (-rows_idn[k], k))))
           for i, c in enumerate(sorted(res["v3+a+b"]["clusters"], key=lambda c: (-sum(rows_idn[k] for k in c), rep_of(c))), 1)])
# kiểm tra cụ thể
chk = {}
for pair in (("nhựa y tế sài gòn", "nhựa y tế việt nam"),):
    chk[pair] = {n: (pair[0] in {k for c in res[n]["clusters"] for k in c if pair[1] in c and pair[0] in c}) for n in res}

# --- tác động B0 (A + B v4)
con.execute("create table mapA(mk varchar, ml varchar, u varchar, r varchar)")
con.executemany("insert into mapA values (?, ?, ?, ?)", [(a, b, c, d) for (a, b, c), d in unit_map.items()])
for name in ("v3", "v3+a+b"):
    tb = "mapB_" + name.replace("+", "_")
    con.execute(f"create table {tb}(k varchar, r varchar)")
    con.executemany(f"insert into {tb} values (?, ?)", list(res[name]["map"].items()))
con.execute("""create table sc as select i.rid, i.mk mk0, i.ml, i.uc uc0, coalesce(a.r, i.uc) uc_a, coalesce(b3.r, i.mk) mk_v3, coalesce(b4.r, i.mk) mk_v4
    from idr i left join mapA a on a.mk = i.mk and a.ml = i.ml and a.u = i.uc left join mapB_v3 b3 on b3.k = i.mk left join mapB_v3_a_b b4 on b4.k = i.mk""")
SCEN = [("0_hien_tai", "mk0", "uc0"), ("A", "mk0", "uc_a"), ("A+B_v3", "mk_v3", "uc_a"), ("A+B_v4 (luật a, b)", "mk_v4", "uc_a")]
dens = []
for name, mkc, ucc in SCEN:
    con.execute(f"create or replace table sz as select {mkc} k1, ml k2, {ucc} k3, count(*) n from sc group by 1, 2, 3")
    nk = q("select count(*) from sz")[0][0]
    row = [name, N_ID, nk, q("select count(*) from sz where n = 1")[0][0]]
    for th in (10, 100):
        k, r = q(f"select count(*), coalesce(sum(n), 0) from sz where n >= {th}")[0]
        row += [k, r]
    dens.append(row)
write_csv("D_b0_density.csv", ["kich_ban", "dong_identified", "so_key", "key_1_dong", "key_ge10", "dong_ge10", "key_ge100", "dong_ge100"], dens)

# ============================ REPORT.md ============================
T = lambda h, rows: ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
ra = res["v3+a"]["info"]
rb = res["v3+b"]["info"]
n_a_in_clusters = len([k for k in blocked_a if k in cid_v3])
n_comp_in_clusters = len([k for k in rb["compound"] if k in cid_v3])
md = ["# v4 — luật chung a (danh sách chặn) và b (tên ghép không làm cầu nối) trên mô phỏng v3 (chỉ đọc)", "",
      f"Nguồn: Silver run `{RUN}` ({fmt(N_ALL)} dòng; identified {fmt(N_ID)}). Script `reports/identity_fix_sim/v4/simulate_v4.py`, seed {SEED}. Mô phỏng trong bộ nhớ; **chưa ghi config, chưa chạy Silver, chưa nạp Gold**. "
      "Biến thể `v3` trong script tái hiện đúng mô phỏng v3 (assert: 1.112 cụm; 1.760 hãng đổi tên; 89.177 dòng). A và C giữ nguyên (xem `v3/REPORT.md`).", "",
      "## Quy ước về `verdict` (chủ dự án chốt 12/11)", "",
      "- File chuẩn: `reports/identity_fix_sim/v3/merge_review_v3.csv` (cột `verdict` do chủ dự án điền: `dong_y` | `tach` | `loai_ten`; cột `ten_can_tach_hoac_loai` chép từ bản gợi ý). Bản trong `reports/rules_tuning_v1/Claude outputs/` chỉ tham khảo, không dùng làm đầu vào.",
      "- **verdict: Phú Thanh duyệt; 325 cụm dong_y duyệt theo nhóm dựa trên gợi ý** (dòng có `verdict` trống mà `goi_y_verdict` = `dong_y` coi là `dong_y`).",
      "- Trạng thái lúc ghi báo cáo: cột `verdict` **vẫn trống ở cả 363 dòng**; chưa có cụm nào được áp. Bước ghi config và chạy Silver chờ chủ dự án điền xong `verdict`.", "",
      "## Luật a: danh sách chặn", "",
      f"Một key hãng mà **mọi token** thuộc danh sách địa danh (cụm từ tên tỉnh/thành Trung Quốc, Việt Nam; {len(PLACE_PHRASES)} cụm) hoặc từ chung ({len(GENERIC_SET)} token: `prime`, `suture`, `demo`, `sản xuất thương mại`, `medical`, `group`...) thì không được làm bí danh và không được làm cầu nối (cạnh có key đó bị bỏ). "
      f"Danh sách nằm trong `simulate_v4.py` (`PLACE_PHRASES`, `GENERIC`). Địa danh khớp theo cụm từ, không theo token đơn (\"an phú\", \"bình an\", \"gia hưng\" là tên công ty, không bị chặn).", "",
      f"- Key bị chặn trong toàn Silver identified: {fmt(len(blocked_a))} key ({fmt(sum(rows_idn[k] for k in blocked_a))} dòng); trong đó nằm trong cụm v3: **{n_a_in_clusters} key** (`rule_a_blocked_keys.csv`).",
      f"- Cạnh bị bỏ: {len(ra['dropped_a'])}. **Cụm v3 bị đổi chỉ do luật a: {fmt(rows_stat[0][4])}** ({fmt(rows_stat[0][5])} dòng thuộc các cụm đó); số cụm sau: {fmt(rows_stat[0][1])}; dòng đổi hãng {fmt(rows_stat[0][3])} (v3: {fmt(base3['rows_changed'])}).", "",
      "## Luật b: tên ghép không làm cầu nối", "",
      "Key là tên ghép nếu (i) có token `csh`, `nsx`, `oem`, `cho` hoặc cụm `hãng sản xuất`, `chủ sở hữu`; hoặc (ii) chứa trọn tên (key thành viên) của ≥2 cụm lõi khác nhau ở hai vị trí không chồng nhau (tên lồng nhau như `abbott` và `abbott ireland` không tính). Tên ghép **không nối hai cụm**: mỗi tên ghép chỉ được gắn vào một cụm (cụm có nhiều model chung hợp lệ nhất với nó); cạnh sang cụm khác và cạnh giữa hai tên ghép bị bỏ. "
      "Dấu `cho` đúng như yêu cầu (token riêng); có thể bắt nhầm tên thật chứa `cho`, cần soát.", "",
      f"- Key tên ghép: {fmt(len(rb['compound']))} (dấu hiệu: {fmt(len(marker))}; chứa 2 cụm: {fmt(len(rb['compound']) - len(marker))}); nằm trong cụm v3: **{n_comp_in_clusters} key** (`rule_b_compound_keys.csv`). Tên ghép bị gắn vào ≥2 cụm trong v3 và phải chọn một: {rb['n_multi']}.",
      f"- **Cụm v3 bị đổi chỉ do luật b: {fmt(rows_stat[1][4])}** ({fmt(rows_stat[1][5])} dòng); số cụm sau: {fmt(rows_stat[1][1])}; dòng đổi hãng {fmt(rows_stat[1][3])}.", "",
      "## Tổng hợp", ""] + T(["biến thể", "số cụm", "hãng đổi tên", "dòng đổi hãng", "cụm v3 bị đổi", "dòng của cụm v3 bị đổi", "dòng đổi đại diện so v3", "cụm nghi nối chuỗi"],
                          [("v3 (gốc)", fmt(len(base3["clusters"])), fmt(len(base3["map"])), fmt(base3["rows_changed"]), 0, 0, 0, sus["v3"])] +
                          [(r[0], fmt(r[1]), fmt(r[2]), fmt(r[3]), fmt(r[4]), fmt(r[5]), fmt(r[6]), sus[r[0]]) for r in rows_stat]) + \
     ["", "Dòng cuối là biến thể tham khảo: luật b chỉ dùng dấu hiệu (i), bỏ tiêu chí (ii) \"chứa trọn tên hai cụm\" (tiêu chí (ii) nhiễu hơn: xem top 30). Không dùng làm kết quả chính.", "", "Kiểm tra `nhựa y tế sài gòn` và `nhựa y tế việt nam`: cùng cụm ở " + ", ".join(f"{n}: {'có' if v else 'không'}" for n, v in list(chk.values())[0].items()) + ".", "",
      "## 30 cụm v3 đổi nhiều dòng nhất (v3 → v3+a+b)", "",
      "`dong_doi_dai_dien` = số dòng identified có hãng đại diện khác nhau giữa v3 và v3+a+b (không phải tổng dòng của cụm). Đủ cột và chỗ điền `verdict`, `ghi_chu`: `rule_ab_top30_changes.csv`; mọi cụm bị đổi: `rule_ab_changed_clusters.csv`.", ""] + \
     T(["#", "cụm v3", "tên (dòng) trong v3", "dòng đổi", "nguyên nhân", "mảnh mới"],
       [(i, cid_sorted[rep_of(c)], " / ".join(f"{k} ({rows_idn[k]})" for k in sorted(c, key=lambda k: -rows_idn[k])[:3]) + (f" … ({len(c)} tên)" if len(c) > 3 else ""), fmt(r), " | ".join(cause)[:70],
         " ## ".join(" / ".join(sorted(v, key=lambda k: -rows_idn[k])[:2]) + (" [rời cụm]" if p == -1 else "") for p, v in parts.items())[:150]) for i, (r, c, parts, cause) in enumerate(top30, 1)]) + \
     ["", "## Tác động B0 (A + B với luật a, b)", ""] + \
     T(["kịch bản", "số key", "key 1 dòng", "key ≥10 (dòng; %)", "key ≥100 (dòng; %)"], [(r[0], fmt(r[2]), fmt(r[3]), f"{fmt(r[4])} ({fmt(r[5])}; {pct(r[5], r[1])})", f"{fmt(r[6])} ({fmt(r[7])}; {pct(r[7], r[1])})") for r in dens]) + \
     ["", "## Giới hạn", "",
      "- Danh sách chặn là heuristic do tôi soạn từ tên tỉnh/thành và từ chung phổ biến; có thể thiếu hoặc chặn thừa (xem `rule_a_blocked_keys.csv`). Luật b với token `cho` có thể bắt nhầm.",
      "- Chưa soát tay; cụm v3 đã được chủ dự án duyệt theo nhóm sẽ bị luật a, b ảnh hưởng nên cần đối chiếu 30 cụm đầu trước khi ghi config.",
      "- Chưa ghi config, chưa chạy lại Silver, chưa chạy `gold_load.py --sample 24`, chưa chạy `report_facts` và test sau thay đổi (không có thay đổi mã/config trong bước này).", ""]
(OUT / "REPORT.md").write_text("\n".join(md), encoding="utf-8")
log("xong")
