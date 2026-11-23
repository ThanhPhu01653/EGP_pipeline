"""M4, M5, M6 (chỉ đọc).
M4: token cuối của key (trước alias) có khoảng cách sửa <= 1 so với một token pháp nhân dài >= 5 ký tự -> M4_candidates.csv.
M5: viết tắt 2-6 chữ in hoa trong ngoặc; bỏ ngoặc mà key trùng một key đã có -> hàng chờ duyệt alias, KHÔNG tự gộp -> M5_candidates.csv.
M6: cụm tham chiếu chỉ tính là 'câu tham chiếu' khi phần còn lại (bỏ cụm, từ nối, tên nước, số, token chung theo tần suất) không còn token riêng -> M6_result.json, M6_cases.csv."""
import csv
import json
import re
from collections import Counter

from rapidfuzz.distance import Levenshtein

from audit_common import *
from equipment_normalization import identity

con = connect()
identity.load_rules()
R = identity.IDENTITY_RULES
ALIASES = dict(R["aliases"])
cfg = read_json(ROOT / "config" / "identity_rules.json")
orr = read_json(ROOT / "config" / "origin_rules.json")

mans = {m: (n, ni) for m, n, ni in con.execute("select manufacturer, count(*), count(*) filter (where identity_tier='identified') from s where manufacturer is not null group by 1").fetchall()}
raws = {m: n for m, n in con.execute("select manufacturer_raw, count(*) from s where manufacturer_raw is not null group by 1").fetchall()}
keys_final = {k: n for k, n in con.execute("select manufacturer_key, count(*) from s where manufacturer_key is not null group by 1").fetchall()}

# ---------------- M4 ----------------
legal_long = sorted({t for t in cfg["legal_entity_tokens_latin_suffix"] + cfg["legal_entity_tokens_vn_both_ends"] if " " not in t and len(t) >= 5})
R["aliases"] = {}
identity.manufacturer_key.cache_clear()
pre = {}
for m in mans:
    d = identity.manufacturer_key(m)
    if d["manufacturer_status"] == "accepted" and d["manufacturer_key"]:
        pre[m] = d["manufacturer_key"]
R["aliases"] = ALIASES
identity.manufacturer_key.cache_clear()
key_rows = Counter()
key_rows_i = Counter()
for m, k in pre.items():
    key_rows[k] += mans[m][0]
    key_rows_i[k] += mans[m][1]
m4 = []
for k, n in key_rows.items():
    toks = k.split()
    if len(toks) < 2:
        continue
    last = toks[-1]
    if last in R["latin_tokens"] or len(last) < 4:
        continue
    for L in legal_long:
        if last != L and abs(len(last) - len(L)) <= 1 and Levenshtein.distance(last, L) <= 1:
            m4.append((k, last, L, n, key_rows_i[k], k in ALIASES, ALIASES.get(k, ""), " ".join(toks[:-1]) in key_rows))
            break
m4.sort(key=lambda r: -r[3])
write_csv("M4_candidates.csv", ["key_truoc_alias", "token_cuoi", "token_phap_nhan_gan_nhat", "so_dong", "so_dong_identified", "da_co_alias", "alias_dich", "key_bo_token_da_ton_tai"], m4)

# ---------------- M5 ----------------
RX = re.compile(r"\(\s*([A-ZĐ]{2,6})\s*\)")
existing = set(keys_final)
m5 = []
for raw, n in raws.items():
    mm = RX.search(raw)
    if not mm:
        continue
    kw = identity.manufacturer_key(raw)
    if kw["manufacturer_status"] != "accepted":
        continue
    wo = identity.manufacturer_key(RX.sub(" ", raw))
    if wo["manufacturer_status"] != "accepted" or not wo["manufacturer_key"]:
        continue
    k1, k2 = kw["manufacturer_key"], wo["manufacturer_key"]
    if k1 != k2 and k2 in existing:
        m5.append((k1, k2, mm.group(1), n, keys_final.get(k2, 0), k1 in ALIASES or k1 == k2, raw[:80]))
agg = {}
for k1, k2, ab, n, tn, al, ex in m5:
    a = agg.setdefault((k1, k2), [ab, 0, tn, al, ex])
    a[1] += n
rows5 = sorted(((k1, k2, v[0], v[1], v[2], v[3], v[4]) for (k1, k2), v in agg.items()), key=lambda r: -r[3])
write_csv("M5_candidates.csv", ["key_co_viet_tat", "key_khi_bo_ngoac", "viet_tat", "so_dong", "so_dong_key_dich", "da_la_alias_hoac_cung_key", "vi_du_goc"], rows5)
all_abbr = sum(1 for raw in raws if RX.search(raw))

# ---------------- M6 ----------------
phrases = cfg["reference_phrases"]
known = ["Hilbro-Pakistan / Mua tại Việt Nam", "Harris/ Mua tại Việt Nam", "Micare (Mua tại Việt Nam)", "Hãng sản xuất: Omron Xuất xứ: Việt Nam Mua tại Việt Nam"]
adv = [r for r in raws if "mua tại" in r.casefold() and "advantech" in r.casefold()]
known += adv[:1]
tok_freq = Counter()
for k in keys_final:
    for t in set(k.split()):
        tok_freq[t] += 1
countries = set(R["country_names"])
connectors = set(orr["candidate_rules"]["list_connectors"]) | {"tại", "theo", "của", "và", "các", "cho", "với", "là", "có", "không"}
country_tokens = {t for c in countries for t in c.split()}


def residual(text, phs, n_generic):
    t = identity._alnum_text(text)
    for ph in sorted(phs, key=len, reverse=True):
        t = re.sub(rf"(?<!\w){re.escape(ph)}(?!\w)", " ", t)
    toks = [x for x in t.split() if x not in connectors and x not in country_tokens and not x.isdigit() and tok_freq.get(x, 0) < n_generic]
    return toks


def m6_is_reference(text, phs, n_generic):
    t = identity._alnum_text(text)
    if not any(re.search(rf"(?<!\w){re.escape(ph)}(?!\w)", t) for ph in phs):
        return False
    return not residual(text, phs, n_generic)


vals = {}
for col in ("manufacturer", "model"):
    for v, n in con.execute(f"select {col}, count(*) from s where {col} is not null group by 1").fetchall():
        vals[(col, v)] = n
res = {}
cases = []
for n_generic in (100, 200, 500):
    cur_flag = {(c, v): n for (c, v), n in vals.items() if identity._reference_phrase(identity._clean_text(v)) is not None}
    m6_flag = {(c, v): n for (c, v), n in cur_flag.items() if m6_is_reference(v, phrases, n_generic)}
    unflag = {kv: n for kv, n in cur_flag.items() if kv not in m6_flag}
    phs2 = phrases + ["mua tại"]
    with_mt = {(c, v): n for (c, v), n in vals.items() if m6_is_reference(v, phs2, n_generic)}
    mt_all = {(c, v): n for (c, v), n in vals.items() if "mua tại" in v.casefold()}
    mt_flag = {kv: n for kv, n in with_mt.items() if kv in mt_all}
    known_flagged = [k for k in known if m6_is_reference(k, phs2, n_generic)]
    res[n_generic] = {"hien_tai_gia_tri_bi_gan_tham_chieu": len(cur_flag), "hien_tai_dong": sum(cur_flag.values()),
                      "M6_van_gan": len(m6_flag), "M6_van_gan_dong": sum(m6_flag.values()),
                      "M6_bo_gan_vi_con_token_rieng": len(unflag), "M6_bo_gan_dong": sum(unflag.values()),
                      "co_mua_tai_gia_tri": len(mt_all), "co_mua_tai_dong": sum(mt_all.values()), "mua_tai_M6_gan_tham_chieu": len(mt_flag), "mua_tai_M6_gan_dong": sum(mt_flag.values()),
                      "5_vi_du_da_biet_bi_gan_nham_khi_them_mua_tai": known_flagged}
    if n_generic == 200:
        for (c, v), n in sorted(unflag.items(), key=lambda kv: -kv[1])[:60]:
            cases.append((c, v[:100], n, "hien_tai_gan_tham_chieu_M6_bo_gan", " ".join(residual(v, phrases, n_generic))[:60]))
        for (c, v), n in sorted(mt_flag.items(), key=lambda kv: -kv[1])[:30]:
            cases.append((c, v[:100], n, "co_mua_tai_M6_gan_tham_chieu", " ".join(residual(v, phs2, n_generic))[:60]))
write_csv("M6_cases.csv", ["cot", "gia_tri", "so_dong", "loai", "token_rieng_con_lai"], cases)
res["5_vi_du"] = known
json.dump(res, open(OUT / "M6_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"M4_so_key": len(m4), "M4_so_dong": sum(r[3] for r in m4), "M4_da_co_alias": sum(1 for r in m4 if r[5]), "legal_long": legal_long,
           "M5_so_cap": len(rows5), "M5_so_dong": sum(r[3] for r in rows5), "M5_da_la_alias": sum(1 for r in rows5 if r[5]), "so_gia_tri_co_viet_tat_trong_ngoac": all_abbr},
          open(OUT / "M4_M5_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res[200], ensure_ascii=False, indent=1)[:1800])
print({"M4": len(m4), "M5": len(rows5)})
