"""Đo độ 'gắt' của comparison_key (CHỈ ĐỌC Silver run 20261031_112520_812384), chỉ dòng identified.
Chạy: cd /project && .venv-docker/bin/python reports/key_strictness/key_strictness.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random, statistics, itertools
from collections import Counter, defaultdict
from pathlib import Path
import duckdb
OUT = project_root() / "reports/key_strictness"; RUN = None; SEED = 20261031
con = duckdb.connect()
con.execute(f"create view raw as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
_n, RUN = con.execute("select count(distinct transform_run_id), min(transform_run_id) from raw").fetchone(); assert _n == 1
con.execute("""create table i as select source_id, year(published_date) y, manufacturer_key mk, model_match_key mm, unit_compare uc, comparison_key ck,
  equipment_name nm, unit_price p, regexp_replace(model_match_key, '[^\\p{L}\\p{N}]', '', 'g') loose from raw where identity_tier='identified'""")
N = con.execute("select count(*) from i").fetchone()[0]
pct = lambda a, b: round(100 * a / b, 2) if b else None
def w(name, hdr, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        cw = csv.writer(f); cw.writerow(hdr); cw.writerows(rows)
S = {"run": RUN, "identified_rows": N}
BK = "case when n=1 then '1' when n=2 then '2' when n<=4 then '3-4' when n<=9 then '5-9' else '>=10' end"
ORDER = ["1", "2", "3-4", "5-9", ">=10"]
# ---- 1 ----
def dist(where_year=None):
    q = f"select {BK} b, count(*) keys, sum(n) rows_ from (select ck, count(*) n from i {where_year or ''} group by ck) group by 1"
    d = {b: (k, int(r)) for b, k, r in con.execute(q).fetchall()}
    tk = sum(v[0] for v in d.values()); tr = sum(v[1] for v in d.values())
    return [[b, d.get(b, (0, 0))[0], pct(d.get(b, (0, 0))[0], tk), d.get(b, (0, 0))[1], pct(d.get(b, (0, 0))[1], tr)] for b in ORDER], tk, tr
rows1 = []
r, tk, tr = dist(); S["tong_key"] = tk; S["toan_ky"] = {x[0]: x[1:] for x in r}
rows1 += [["toàn kỳ"] + x for x in r]
for y in sorted(v[0] for v in con.execute("select distinct y from i").fetchall()):
    r, tk, tr = dist(f"where y={y}"); rows1 += [[str(y) + " (key tính trong riêng năm đó)"] + x for x in r]
w("1_phan_bo_dong_moi_key.csv", ["pham_vi", "so_dong_trong_key", "so_key", "pct_key", "so_dong", "pct_dong"], rows1)
# ---- 2 ----
con.execute("""create table m as select i.*, n from i join (select ck, count(*) n from i group by ck) k using (ck)""")
PAT = {"co_dau_phay_hoac_cham_phay": "mm like '%,%' or mm like '%;%'", "co_dau_gach_cheo": "mm like '%/%'", "co_chu_den": "mm like '% đến %'", "co_xx": "mm like '%xx%'",
       "nhieu_token_co_chu_so (>=2 token)": "len(list_filter(string_split(mm,' '), lambda x: regexp_matches(x,'[0-9]'))) >= 2"}
rows2 = []
con.execute("create table lk as select *, (" + ") or (".join(f"({v})" for v in PAT.values()) + ") is true as is_list from m")
for k, v in PAT.items():
    a, b, c = con.execute(f"select count(*), count(*) filter (where n=1), count(distinct ck) from m where ({v}) is true").fetchone()
    rows2.append([k, a, pct(a, N), b, pct(b, a)])
a, b = con.execute("select count(*), count(*) filter (where n=1) from lk where is_list").fetchone()
c, d = con.execute("select count(*), count(*) filter (where n=1) from lk where not is_list").fetchone()
rows2.append(["HỢP (dạng danh sách/khoảng bất kỳ)", a, pct(a, N), b, pct(b, a)]); rows2.append(["PHẦN CÒN LẠI", c, pct(c, N), d, pct(d, c)])
w("2a_model_dang_danh_sach.csv", ["mau", "so_dong_identified", "pct_tren_identified", "so_dong_trong_key_1_dong", "pct_trong_key_1_dong"], rows2)
S["model_list"] = {"rows": a, "pct": pct(a, N), "in_key1_pct": pct(b, a), "rest_rows": c, "rest_in_key1_pct": pct(d, c)}
ex = con.execute("select source_id, mk, mm, uc, n, nm from lk where is_list order by source_id").fetchall()
rng = random.Random(SEED); w("2b_20_vi_du.csv", ["id", "manufacturer_key", "model_match_key", "unit_compare", "so_dong_trong_key", "tenThietBi"], rng.sample(ex, 20))
# ---- 3 ----
sk = con.execute("select count(distinct ck) from i").fetchone()[0]
lk_ = con.execute("select count(*) from (select distinct mk, loose, uc from i where loose<>'')").fetchone()[0]
S["key_chat"] = sk; S["key_long"] = lk_; S["key_gop_them"] = sk - lk_
mv = con.execute("""with a as (select ck, count(*) ns from i group by ck), b as (select mk, loose, uc, count(*) nl from i where loose<>'' group by 1,2,3)
  select count(*), count(distinct i.ck) from i join a using (ck) join b on i.mk=b.mk and i.loose=b.loose and i.uc=b.uc where a.ns<=2 and b.nl>=3""").fetchone()
S["dong_chuyen_tu_key_1_2_sang_key_ge3"] = mv[0]; S["pct_tren_identified"] = pct(mv[0], N)
S["key_chat_1_2_dong_chuyen"] = mv[1]
mv2 = con.execute("""with a as (select ck, count(*) ns from i group by ck), b as (select mk, loose, uc, count(*) nl from i where loose<>'' group by 1,2,3)
  select a.ns, count(*) from i join a using (ck) join b on i.mk=b.mk and i.loose=b.loose and i.uc=b.uc where a.ns<=2 and b.nl>=3 group by 1""").fetchall()
S["chi_tiet_chuyen_theo_kich_thuoc_key_cu"] = dict(mv2)
S["dong_loose_rong"] = con.execute("select count(*) from i where loose=''").fetchone()[0]
# cặp model khác nhau, cùng hãng, cùng unit_compare, cùng loose
agg = con.execute("""select mk, loose, uc, mm, count(*) n, median(p) filter (where p>0) med, mode(nm) name from i where loose<>'' group by 1,2,3,4""").fetchall()
grp = defaultdict(list)
for mk, lo, uc, mm, n, med, nm in agg: grp[(mk, lo, uc)].append((mm, n, med, nm))
multi = {k: v for k, v in grp.items() if len(v) > 1}
S["nhom_loose_co_>=2_model_khac_nhau"] = len(multi); S["so_model_thuoc_cac_nhom_do"] = sum(len(v) for v in multi.values())
pairs = []; skipped = 0
for (mk, lo, uc), v in multi.items():
    if len(v) > 20: skipped += 1; continue
    for a, b in itertools.combinations(v, 2):
        if a[2] and b[2] and a[2] > 0 and b[2] > 0:
            r = max(a[2], b[2]) / min(a[2], b[2]); pairs.append((r, mk, uc, a, b))
S["cap_model_khac_nhau"] = len(pairs); S["nhom_>20_model_bo_qua"] = skipped
rs = sorted(p[0] for p in pairs)
if rs:
    qq = lambda p: rs[min(len(rs) - 1, int(p * len(rs)))]
    S["ty_le_gia_max/min"] = {"trung_vi": qq(.5), "p25": qq(.25), "p75": qq(.75), "p90": qq(.9)}
    bins = [("1–1,1", 1, 1.1), ("1,1–1,25", 1.1, 1.25), ("1,25–2", 1.25, 2), ("2–5", 2, 5), ("5–10", 5, 10), (">=10", 10, 1e30)]
    w("3a_phan_bo_ty_le_gia.csv", ["khoang_ty_le_max/min", "so_cap", "pct"], [[n, sum(1 for x in rs if lo <= x < hi), pct(sum(1 for x in rs if lo <= x < hi), len(rs))] for n, lo, hi in bins])
rng = random.Random(SEED); smp = rng.sample(pairs, min(20, len(pairs)))
w("3b_20_cap_mau.csv", ["manufacturer_key", "unit_compare", "model_A", "n_A", "trung_vi_gia_A", "ten_A", "model_B", "n_B", "trung_vi_gia_B", "ten_B", "ty_le_max/min"],
  [[mk, uc, a[0], a[1], float(a[2]), a[3], b[0], b[1], float(b[2]), b[3], round(r, 3)] for r, mk, uc, a, b in smp])
# cặp mang nhiều dòng nhất (để thấy nhóm lớn) 
big = sorted(pairs, key=lambda p: -(p[3][1] + p[4][1]))[:20]
w("3c_20_cap_nhieu_dong_nhat.csv", ["manufacturer_key", "unit_compare", "model_A", "n_A", "trung_vi_gia_A", "ten_A", "model_B", "n_B", "trung_vi_gia_B", "ten_B", "ty_le_max/min"],
  [[mk, uc, a[0], a[1], float(a[2]), a[3], b[0], b[1], float(b[2]), b[3], round(r, 3)] for r, mk, uc, a, b in big])
# ---- 4 ----
g4 = con.execute("""select mk, mm, list_sort(list(distinct uc)) us, count(*) n from i group by mk, mm having count(distinct uc) > 1""").fetchall()
S["nhom_hang_model_nhieu_unit_compare"] = len(g4); S["dong_trong_cac_nhom_do"] = sum(x[3] for x in g4)
S["pct_dong_identified"] = pct(S["dong_trong_cac_nhom_do"], N); S["tong_nhom_hang_model"] = con.execute("select count(*) from (select 1 from i group by mk, mm)").fetchone()[0]
cb = defaultdict(lambda: [0, 0])
for mk, mm, us, n in g4: cb[" | ".join(us)][0] += 1; cb[" | ".join(us)][1] += n
w("4_top20_to_hop_don_vi.csv", ["to_hop_unit_compare", "so_nhom_hang_model", "so_dong"], [[k, v[0], v[1]] for k, v in sorted(cb.items(), key=lambda x: -x[1][0])[:20]])
S["so_to_hop_don_vi_khac_nhau"] = len(cb)
S["so_unit_compare_moi_nhom"] = dict(Counter(len(x[2]) for x in g4))
json.dump(S, open(OUT / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
