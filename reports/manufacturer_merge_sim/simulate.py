"""Mô phỏng gộp hãng giống nhau có bằng chứng model chung. CHỈ ĐỌC Silver run 20261031_222552_210629.

Không sửa src/config/dữ liệu; mọi gộp chỉ nằm trong bộ nhớ. Tiếp reports/key_fragmentation/ (B0, B4).
Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/manufacturer_merge_sim/simulate.py

Các bước:
 1. Cặp hãng accepted có rapidfuzz fuzz.ratio >= 90 (cùng cách làm B4, phải ra 9.671 cặp).
 2. Giữ cặp có >= 1 model_loose chung (trong dòng identified của hai hãng); bỏ model is_generic
    (model_loose có >= 3 manufacturer_key khác nhau, đúng định nghĩa src/gold_load.py) và model dài < 4 ký tự.
 3. Union-Find (cùng kiểu reports/identity_profile/union_find_aliases.py) gom cặp thành cụm.
 4. Mô phỏng B0: thay manufacturer_key bằng đại diện cụm (hãng nhiều dòng identified nhất), đếm lại key.
 5. merge_review.csv: 30 cụm lớn nhất + 30 cụm ngẫu nhiên (seed cố định).
"""
import csv
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
from rapidfuzz import fuzz, process  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/manufacturer_merge_sim"
SILVER_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
CUTOFF = 90
GENERIC_MIN_BRANDS = 3     # như gold_load.GENERIC_MODEL_MIN_MANUFACTURERS
MIN_MODEL_LEN = 4
SEED = 20261112
T0 = time.time()


def log(m):
    print(f"[{time.time() - T0:6.1f}s] {m}", flush=True)


def fmt(n):
    return f"{n:,}".replace(",", ".")


def pct(a, b):
    return f"{100.0 * a / b:.2f}%".replace(".", ",")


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
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=2")
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
runs = [r[0] for r in con.execute("select distinct transform_run_id from s").fetchall()]
if runs != [RUN]:
    raise SystemExit(f"DỪNG: Silver không chỉ có run {RUN}: {runs}")
q = lambda sql, *a: con.execute(sql, list(a)).fetchall()
n_all = q("select count(*) from s")[0][0]
con.execute("""create table idr as select manufacturer_key mk, model_loose ml, unit_compare uc, comparison_key ck
               from s where identity_tier = 'identified'""")
n_id = q("select count(*) from idr")[0][0]
log(f"Silver {fmt(n_all)} dòng; identified {fmt(n_id)}")

# ---- 1. cặp hãng ratio >= 90 (cùng tập hãng và cách tính với B4 của analyze.py)
brands = q("""select manufacturer_key, count(*) from s where manufacturer_status = 'accepted' and manufacturer_key is not null
              group by 1 order by 1""")
keys = [b[0] for b in brands]
rows_all = {b[0]: b[1] for b in brands}
rows_idn = dict(q("select mk, count(*) from idr group by 1"))
pairs = []
CH = 1500
for a in range(0, len(keys), CH):
    m = process.cdist(keys[a:a + CH], keys[a:], scorer=fuzz.ratio, dtype=np.float32, score_cutoff=CUTOFF, workers=2)
    ii, jj = np.nonzero(m)
    for i, j in zip(ii, jj):
        if a + int(j) > a + int(i):
            pairs.append((float(m[i, j]), keys[a + int(i)], keys[a + int(j)]))
log(f"{len(keys)} hãng accepted; {len(pairs)} cặp ratio >= {CUTOFF}")

# ---- 2. model chung
model_brands = defaultdict(set)      # model_loose -> các hãng (toàn identified)
brand_models = defaultdict(set)
for mk, ml in q("select distinct mk, ml from idr where mk is not null and ml is not null"):
    model_brands[ml].add(mk)
    brand_models[mk].add(ml)
generic = {ml for ml, bs in model_brands.items() if len(bs) >= GENERIC_MIN_BRANDS}
log(f"model_loose: {len(model_brands)}; is_generic (>= {GENERIC_MIN_BRANDS} hãng): {len(generic)}")

kept, stat = [], {"chung_bat_ky": 0}
for sc, a, b in pairs:
    common = brand_models.get(a, set()) & brand_models.get(b, set())
    if common:
        stat["chung_bat_ky"] += 1
    ok = sorted(m for m in common if m not in generic and len(m) >= MIN_MODEL_LEN)
    if ok:
        kept.append((sc, a, b, ok))
kept_brands = {x for _, a, b, _ in kept for x in (a, b)}
pair_rows_a = sum(rows_all.get(x, 0) for x in kept_brands)
pair_rows_id = sum(rows_idn.get(x, 0) for x in kept_brands)
log(f"cặp có model chung bất kỳ: {stat['chung_bat_ky']}; cặp giữ: {len(kept)}; hãng: {len(kept_brands)}")

# ---- 3. Union-Find
uf = UnionFind()
for _, a, b, _ in kept:
    uf.union(a, b)
members = defaultdict(set)
for k in list(uf.parent):
    members[uf.find(k)].add(k)
cluster_models = defaultdict(set)
for _, a, b, ms in kept:
    cluster_models[uf.find(a)].update(ms)
clusters = []
for root, ms in members.items():
    names = sorted(ms, key=lambda k: (-rows_idn.get(k, 0), k))
    # model chung của cụm: model (không generic, dài >= 4) có mặt ở >= 2 tên trong cụm
    cnt = defaultdict(int)
    for k in names:
        for m in brand_models.get(k, ()):
            if m not in generic and len(m) >= MIN_MODEL_LEN:
                cnt[m] += 1
    shared = sorted((m for m, c in cnt.items() if c >= 2), key=lambda m: (-cnt[m], m))
    clusters.append({"names": names, "rep": names[0], "rows_all": sum(rows_all.get(k, 0) for k in names),
                     "rows_id": sum(rows_idn.get(k, 0) for k in names), "shared": shared})
clusters.sort(key=lambda c: (-c["rows_all"], c["rep"]))
for i, c in enumerate(clusters, 1):
    c["id"] = i
sizes = [len(c["names"]) for c in clusters]
log(f"{len(clusters)} cụm; cỡ lớn nhất {max(sizes)}")
write_csv("clusters.csv", ["cluster_id", "names_n", "rows_all", "rows_identified", "shared_models_n", "shared_models_examples", "names_with_rows"],
          [(c["id"], len(c["names"]), c["rows_all"], c["rows_id"], len(c["shared"]), "; ".join(c["shared"][:5]),
            " || ".join(f"{k} ({rows_all.get(k, 0)})" for k in c["names"])) for c in clusters])
cid_of = {k: c["id"] for c in clusters for k in c["names"]}
write_csv("kept_pairs.csv", ["ratio", "key_a", "rows_a", "key_b", "rows_b", "shared_models_n", "shared_models_examples", "cluster_id"],
          [(round(sc, 2), a, rows_all[a], b, rows_all[b], len(ms), "; ".join(ms[:5]),
            cid_of[a]) for sc, a, b, ms in sorted(kept, key=lambda p: -p[0])])

# ---- 4. mô phỏng B0
rep = {}
for c in clusters:
    for k in c["names"]:
        rep[k] = c["rep"]
con.execute("create table remap(k varchar, r varchar)")
con.executemany("insert into remap values (?, ?)", list(rep.items()))
con.execute("""create table sim as select coalesce(r.r, i.mk) mk, i.ml, i.uc from idr i left join remap r on r.k = i.mk""")
con.execute("create table sizes_old as select count(*) n from idr group by mk, ml, uc")
con.execute("create table sizes_new as select count(*) n from sim group by mk, ml, uc")


def density(tbl):
    nk = q(f"select count(*) from {tbl}")[0][0]
    out = [nk]
    for th in (10, 100):
        k, r = q(f"select count(*), coalesce(sum(n), 0) from {tbl} where n >= {th}")[0]
        out += [k, r]
    k1 = q(f"select count(*) from {tbl} where n = 1")[0][0]
    return out, k1


old, old1 = density("sizes_old")
new, new1 = density("sizes_new")
assert old[0] == q("select count(distinct ck) from idr")[0][0], "key cũ không khớp comparison_key trong Silver"
rows_changed = q("select count(*) from idr i join remap r on r.k = i.mk where r.r <> r.k")[0][0]
write_csv("B0_before_after.csv", ["scenario", "keys", "keys_size1", "keys_ge10", "rows_ge10", "pct_rows_ge10", "keys_ge100", "rows_ge100", "pct_rows_ge100"],
          [("K0 hiện tại", old[0], old1, old[1], old[2], round(100 * old[2] / n_id, 2), old[3], old[4], round(100 * old[4] / n_id, 2)),
           ("sau gộp toàn bộ cụm", new[0], new1, new[1], new[2], round(100 * new[2] / n_id, 2), new[3], new[4], round(100 * new[4] / n_id, 2))])

top_old = q("select mk, ml, uc, count(*) n from idr group by 1, 2, 3 order by n desc, 1, 2, 3 limit 50")
top_new = q("""select mk, ml, uc, count(*) n, mode(old_mk) from (select coalesce(r.r, i.mk) mk, i.ml, i.uc, i.mk old_mk
               from idr i left join remap r on r.k = i.mk) group by 1, 2, 3 order by n desc, 1, 2, 3 limit 50""")
old_n = {(a, b, c): n for a, b, c, n in q("select mk, ml, uc, count(*) from idr group by 1, 2, 3")}
rows_top = []
for rk, (mk, ml, uc, n, _) in enumerate(top_new, 1):
    rows_top.append((rk, mk, ml, uc, n, old_n.get((mk, ml, uc), 0), n - old_n.get((mk, ml, uc), 0)))
write_csv("B0_top50_after_merge.csv", ["rank", "manufacturer_key_rep", "model_loose", "unit_compare", "rows_after", "rows_before_same_key", "rows_gained"], rows_top)
top50_old_sum = sum(r[3] for r in top_old)
top50_new_sum = sum(r[3] for r in top_new)
top_new_keys = {(r[0], r[1], r[2]) for r in top_new}
top_old_keys = {(r[0], r[1], r[2]) for r in top_old}
overlap = len(top_new_keys & top_old_keys)
n_gain = sum(1 for r in rows_top if r[6] > 0)

# ---- 5. merge_review.csv
rnd = random.Random(SEED)
largest = clusters[:30]
rest = clusters[30:]
random_pick = sorted(rnd.sample(rest, 30), key=lambda c: c["id"])


def flags(c):
    f = []
    if len(c["names"]) > 5:
        f.append("cụm >5 tên")
    first = c["rep"].split()[0] if c["rep"].split() else ""
    if any((k.split() or [""])[0] != first for k in c["names"]):
        f.append("từ đầu khác nhau")
    if len(c["shared"]) == 1:
        f.append("chỉ 1 model chung")
    return "; ".join(f)


review = []
for grp, lst in (("lớn nhất", largest), ("ngẫu nhiên", random_pick)):
    for c in lst:
        review.append((grp, c["id"], len(c["names"]), " || ".join(f"{k} ({fmt(rows_all.get(k, 0))})" for k in c["names"]),
                       c["rows_all"], c["rows_id"], len(c["shared"]), "; ".join(c["shared"][:5]), flags(c), "", ""))
write_csv("merge_review.csv", ["nhom_mau", "cluster_id", "so_ten", "ten_hang (so_dong)", "so_dong", "so_dong_identified", "so_model_chung",
                               "vi_du_model_chung", "dau_hieu_may", "verdict", "ghi_chu"], review)

# ---- REPORT.md
size_dist = defaultdict(int)
for s_ in sizes:
    size_dist[s_ if s_ < 6 else 6] += 1
T = lambda h, rows: ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
md = [f"# Mô phỏng gộp hãng có bằng chứng model chung (chỉ đọc)", "",
      f"Nguồn: Silver run `{RUN}` ({fmt(n_all)} dòng; identified {fmt(n_id)}; {fmt(old[0])} `comparison_key`). Sinh bởi `reports/manufacturer_merge_sim/simulate.py`. "
      "Không sửa `src/`, `config/`, dữ liệu; gộp chỉ ở bộ nhớ. Tiếp `reports/key_fragmentation/` (B0, B4). Đây là mô phỏng, **chưa** là quyết định gộp: mọi cụm cần chủ dự án soát (`merge_review.csv`).", "",
      "## 1. Lọc cặp hãng", "",
      f"- Xuất phát: {fmt(len(pairs))}... xem dưới.".replace(f"{fmt(len(pairs))}... xem dưới.", f"{fmt(len(pairs))} cặp `manufacturer_key` accepted có `fuzz.ratio` ≥ {CUTOFF} (cùng cách B4; B4 báo 9.671)."),
      f"- Có ≥1 `model_loose` chung (dòng identified), chưa lọc: {fmt(stat['chung_bat_ky'])} cặp.",
      f"- `model_loose` is_generic (≥{GENERIC_MIN_BRANDS} `manufacturer_key` khác nhau, đúng định nghĩa `gold_load.is_generic_model`, tính trên dòng identified): {fmt(len(generic))}/{fmt(len(model_brands))} model.",
      f"- Giữ cặp còn ≥1 model chung sau khi bỏ is_generic và model dài <{MIN_MODEL_LEN} ký tự: **{fmt(len(kept))} cặp** ({pct(len(kept), len(pairs))} số cặp xuất phát).",
      f"- Số hãng ở hai phía của các cặp giữ: {fmt(len(kept_brands))}; tổng **{fmt(pair_rows_a)} dòng Silver** (trong đó {fmt(pair_rows_id)} dòng identified; mỗi hãng tính một lần).", "",
      "## 2. Cụm Union-Find", "",
      f"- {fmt(len(clusters))} cụm; số tên mỗi cụm: " + ", ".join(f"{('≥6' if k == 6 else k)} tên: {fmt(v)}" for k, v in sorted(size_dist.items())) + f"; lớn nhất {max(sizes)} tên.",
      "- Tên đại diện = hãng có nhiều dòng identified nhất trong cụm (quy ước của mô phỏng).",
      "- Danh sách đủ: `clusters.csv` (tên + số dòng, số model chung, ví dụ). Cặp giữ: `kept_pairs.csv`.", "", "10 cụm nhiều dòng nhất:", ""] + \
     T(["#", "số tên", "dòng", "model chung", "ví dụ model chung", "tên đại diện"],
       [(c["id"], len(c["names"]), fmt(c["rows_all"]), fmt(len(c["shared"])), "; ".join(c["shared"][:3]), c["rep"][:60]) for c in clusters[:10]]) + \
     ["", "## 3. Mô phỏng B0 nếu gộp toàn bộ cụm", "",
      f"Gộp đổi `manufacturer_key` của {fmt(rows_changed)} dòng identified ({pct(rows_changed, n_id)}) sang tên đại diện; `comparison_key` mới = đại diện|model_loose|unit_compare.", ""] + \
     T(["", "số key", "key 1 dòng", "≥10 lượt (key / % dòng)", "≥100 lượt (key / % dòng)"],
       [("hiện tại", fmt(old[0]), fmt(old1), f"{fmt(old[1])} / {pct(old[2], n_id)}", f"{fmt(old[3])} / {pct(old[4], n_id)}"),
        ("sau gộp", fmt(new[0]), fmt(new1), f"{fmt(new[1])} / {pct(new[2], n_id)}", f"{fmt(new[3])} / {pct(new[4], n_id)}")]) + \
     ["", f"Số key giảm {fmt(old[0] - new[0])} ({pct(old[0] - new[0], old[0])}). Top 50 key: tổng dòng {fmt(top50_old_sum)} → {fmt(top50_new_sum)}; "
      f"{overlap}/50 key giống top 50 cũ; {n_gain}/50 key tăng dòng. Đủ 50 ở `B0_top50_after_merge.csv`.", "", "10 key đầu sau gộp:", ""] + \
     T(["#", "hãng (đại diện)", "model_loose", "đơn vị", "dòng sau", "dòng trước", "tăng"], [(r[0], r[1][:40], r[2][:30], r[3], r[4], r[5], r[6]) for r in rows_top[:10]]) + \
     ["", "## 4. File soát tay", "",
      "`merge_review.csv`: 30 cụm lớn nhất theo số dòng + 30 cụm ngẫu nhiên (`random.Random(" + str(SEED) + ")`, lấy từ các cụm còn lại). Cột `verdict` và `ghi_chu` để trống cho chủ dự án; "
      "`dau_hieu_may` chỉ là cờ tự động (cụm >5 tên, từ đầu khác nhau, chỉ 1 model chung), không phải kết luận.", "",
      "## 5. Giới hạn", "",
      "- Model chung là bằng chứng gợi ý, chưa chứng minh cùng hãng: hai công ty khác nhau có thể dùng mã model giống nhau (đặc biệt model ngắn hoặc kiểu số cỡ); đã bỏ model is_generic và <4 ký tự nhưng chưa soát tay.",
      "- Union-Find bắc cầu: A~B, B~C thì gộp cả ba dù A và C có thể không giống nhau; cụm lớn cần soát đầu tiên.",
      "- `fuzz.ratio` chuẩn theo ký tự; không bắt hãng đảo từ. Chỉ xét hãng `accepted`; không xét dòng pending/unidentified.",
      "- Mô phỏng chỉ đổi key trong bộ nhớ; chưa kiểm tác động lên Gold, độ chính xác (chưa có mẫu soát), hay `unit_compare` sau gộp.", ""]
(OUT / "REPORT.md").write_text("\n".join(md), encoding="utf-8")
log("xong")
