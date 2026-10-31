"""Mô phỏng gán nhóm hàng 2 cấp (CHỈ ĐỌC Silver). Dùng product_group_rules_draft.json.
Chạy: cd /project && .venv-docker/bin/python reports/product_group_sim/sim.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = project_root() / "reports/product_group_sim"; RUN = "20261031_112520_812384"; SEED = 20261031
R = json.load(open(OUT / "product_group_rules_draft.json", encoding="utf-8"))
TONE = [("oá", "óa"), ("oà", "òa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"), ("oé", "óe"), ("oè", "òe"), ("uý", "úy"), ("uỳ", "ùy"), ("uỷ", "ủy"), ("uỹ", "ũy"), ("uỵ", "ụy")]
def norm(s):
    s = unicodedata.normalize("NFC", (s or "").casefold())
    for a, b in TONE: s = s.replace(a, b)
    return s
def toks(s): return tuple(re.findall(r"[^\W_]+", norm(s)))
GROUPS = R["groups"]; PRIO = {g: i for i, g in enumerate(R["priority_tie_break"])}
PH = defaultdict(list)       # token-tuple -> [group]
for g, lst in R["keywords"].items():
    for p in lst:
        t = toks(p)
        if t and g not in PH[t]: PH[t].append(g)
START = {g: [toks(p) for p in lst] for g, lst in R["keyword_start_only"].items()}
MAXN = max(len(t) for t in PH)
N09 = "Vật tư y tế / N09"; PXN = "Vật tư, vật phẩm khác / Vật tư phòng xét nghiệm"; LK = "Vật tư, vật phẩm khác / Linh kiện, phụ kiện máy"
def kw_match(name, only=None):
    """-> (group, phrase) hoặc (None, None). Cụm dài nhất thắng; hòa theo priority."""
    t = toks(name)
    best = None
    for n in range(min(MAXN, len(t)), 0, -1):
        for i in range(len(t) - n + 1):
            gs = PH.get(t[i:i + n])
            if gs:
                for g in gs:
                    if only and g not in only: continue
                    sc = (n, sum(map(len, t[i:i + n])), -PRIO[g])
                    if best is None or sc > best[0]: best = (sc, g, " ".join(t[i:i + n]))
        if best and best[0][0] == n: break    # đã có khớp ở độ dài lớn nhất
    if best: return best[1], best[2]
    for g, starts in START.items():
        for p in starts:
            if t[:len(p)] == p: return g, "^" + " ".join(p)
    return None, None
HS4 = R["hs_certain_hs4"]; HS6 = R["hs_certain_hs6"]; COND = {k: v["group"] for k, v in R["hs_conditional_hs4"].items()}
def hs_group(hs4, hs6, name):
    """-> (group, rule) theo maHs hợp lệ; None nếu mơ hồ/ngoài khung"""
    if hs6 and hs6 in HS6: return HS6[hs6], "hs6"
    if hs4 in HS4:
        g = HS4[hs4]
        if g == LK:
            k, _ = kw_match(name, only={N09})
            if k: return N09, "hs4+n09"
        return g, "hs4"
    if hs4 in COND:
        k, _ = kw_match(name, only={PXN})
        if k: return COND[hs4], "hs4_cond"
    return None, None
if __name__ == "__main__":
    con = duckdb.connect()
    con.execute(f"create view raw as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
    assert con.execute("select count(distinct transform_run_id), min(transform_run_id) from raw").fetchone() == (1, RUN)
    con.execute(r"""create table h as select source_id, equipment_name, comparison_key, identity_tier, year(published_date) y, hs_code_raw,
      lower(regexp_replace(coalesce(hs_code_raw,''), '[\s.\-]', '', 'g')) n from raw""")
    # định nghĩa maHs hợp lệ: đúng reports/hs_survey/hs_survey.py
    con.execute(r"""alter table h add column hs_ok boolean; update h set hs_ok = regexp_matches(n,'^\d{4}(\d{2}(\d{2}(\d{2})?)?)?x*$') and substr(n,1,2) between '01' and '97'""")
    rows = con.execute("select source_id, equipment_name, comparison_key, identity_tier, y, hs_ok, case when hs_ok then regexp_replace(n,'x+$','') end from h").fetchall()
    cache = {}
    def kcached(name):
        if name not in cache: cache[name] = kw_match(name) if name else (None, None)
        return cache[name]
    res = []
    for sid, name, ck, tier, y, ok, dig in rows:
        hs4 = dig[:4] if dig else None; hs6 = dig[:6] if dig and len(dig) >= 6 else None
        g = src = rule = None
        if ok:
            g, rule = hs_group(hs4, hs6, name)
            if g: src = "hs"
        if not g:
            g, ph = kcached(name)
            if g: src, rule = "keyword", ph
        res.append([sid, name, ck, tier, y, hs4 if ok else None, g, src, rule])
    # bước 3: đa số trong comparison_key (>= 60% các dòng đã gán bước 1-2)
    cnt = defaultdict(Counter)
    for r in res:
        if r[2] and r[6]: cnt[r[2]][r[6]] += 1
    maj = {}
    for ck, c in cnt.items():
        g, n = c.most_common(1)[0]; tot = sum(c.values())
        if n / tot >= R["key_majority_threshold"]: maj[ck] = (g, n, tot)
    for r in res:
        if not r[6] and r[2] in maj: r[6] = maj[r[2]][0]; r[7] = "key_majority"; r[8] = f"{maj[r[2]][1]}/{maj[r[2]][2]}"
    UNC = "Vật tư, vật phẩm khác / Chưa phân loại"
    for r in res:
        if not r[6]: r[6] = UNC; r[7] = "chua_phan_loai"
    import pyarrow as pa, pyarrow.parquet as pq
    cols = list(zip(*res))
    names = ["source_id", "equipment_name", "comparison_key", "identity_tier", "year", "hs4_hop_le", "nhom", "source", "rule_detail"]
    tbl = pa.table({n: list(c) for n, c in zip(names, cols)})
    tbl = tbl.append_column("l1", pa.array([GROUPS[g]["l1"] for g in tbl["nhom"].to_pylist()])).append_column("l2", pa.array([GROUPS[g]["l2"] for g in tbl["nhom"].to_pylist()]))
    pq.write_table(tbl, OUT / "assignments.parquet", compression="zstd")
    print("rows", len(res), Counter(r[7] for r in res))
