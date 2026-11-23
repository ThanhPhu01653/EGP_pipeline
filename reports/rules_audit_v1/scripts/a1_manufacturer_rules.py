"""A1 (chỉ đọc): (1) dùng lại identity.manufacturer_key trên giá trị `manufacturer` phân biệt của Silver run mốc, kiểm tái hiện 100% key/trạng thái;
(2) đếm số dòng mỗi alias hãng và nguồn gốc alias; alias không còn xuất hiện (lỗi thời); (3) bỏ riêng từng mục trong identity_rules.json
(token pháp nhân, từ chung số ít, dấu OEM, cụm tham chiếu) rồi đếm số dòng đổi manufacturer_key/trạng thái.
Ghi: a1_alias_usage.csv, a1_alias_provenance.csv, a1_identity_ablation.csv, a1_summary.json."""
import copy
import csv
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from audit_common import *
from equipment_normalization import identity

con = connect()
mans = {}
for m, n, ni, k, st, rule in con.execute("""select manufacturer, count(*), count(*) filter (where identity_tier='identified'), any_value(manufacturer_key),
        any_value(manufacturer_status), any_value(manufacturer_rule) from s where manufacturer is not null group by manufacturer""").fetchall():
    mans[m] = (n, ni, k, st, rule)
print("giá trị manufacturer phân biệt:", len(mans), "| dòng:", sum(v[0] for v in mans.values()))

identity.load_rules()
BASE_CFG = read_json(identity.RULES_PATH)
ALIASES = dict(identity.IDENTITY_RULES["aliases"])


def run_all(raws):
    identity.manufacturer_key.cache_clear()
    out = {}
    for r in raws:
        d = identity.manufacturer_key(r)
        out[r] = (d["manufacturer_key"], d["manufacturer_status"], d["manufacturer_rule"])
    return out


# (1) tái hiện
base = run_all(mans)
bad = [(r, base[r][:2], mans[r][2:4]) for r in mans if (base[r][0], base[r][1]) != (mans[r][2], mans[r][3])]
print("không tái hiện được:", len(bad), bad[:3])
assert not bad, "mô phỏng không tái hiện Silver: dừng"

# (2) alias
identity.IDENTITY_RULES["aliases"] = {}
noalias = run_all(mans)
identity.IDENTITY_RULES["aliases"] = dict(ALIASES)
usage = {}
for r, (n, ni, k, st, rule) in mans.items():
    if rule == "manufacturer_alias_v1":
        src = noalias[r][0]
        u = usage.setdefault((src, k), [0, 0])
        u[0] += n
        u[1] += ni
v5 = {r["manufacturer_key"]: r["dai_dien"] for r in csv.DictReader(open(ROOT / "reports/identity_fix_sim/v5_rep/alias_map_v5.csv", encoding="utf-8-sig"))}
uf = {r["member_key"]: r["target"] for r in csv.DictReader(open(ROOT / "reports/identity_profile/alias_clusters.csv", encoding="utf-8-sig")) if r["is_target"] == "False"}
MANUAL = {"nhựa y tế vn", "cố phần nhựa y tế việt nam mpv", "nhựa y tế viêt nam", "cycp nhựa y tế việt nam", "nhựa y tế việt nam công ty cổ phần nhựa y tế việt nam"}


def prov(key, tgt):
    if key in v5:
        return "cum_v4b_v5_union_find" + ("" if v5[key] == tgt else "_dich_doi")
    if key in MANUAL:
        return "tay_union_find_MANUAL_ALIASES"
    if key in uf:
        return "cum_v15_union_find_rank"
    return "tay_khac_hoac_goc_v14"


rows = []
for key, tgt in sorted(ALIASES.items()):
    n, ni = usage.get((key, tgt), (0, 0))
    rows.append((key, tgt, prov(key, tgt), n, ni, "stale" if n == 0 else ""))
write_csv("a1_alias_usage.csv", ["alias_nguon", "alias_dich", "nguon_goc", "so_dong", "so_dong_identified", "ghi_chu"], rows)
agg = defaultdict(lambda: [0, 0, 0, 0])
for key, tgt, p, n, ni, g in rows:
    a = agg[p]
    a[0] += 1
    a[1] += n
    a[2] += ni
    a[3] += 1 if n == 0 else 0
write_csv("a1_alias_provenance.csv", ["nguon_goc", "so_alias", "so_dong", "so_dong_identified", "so_alias_khong_con_dong"], [(p, *v) for p, v in sorted(agg.items())])
alias_rows = sum(v[0] for v in usage.values())
check_silver = con.execute("select count(*) from s where manufacturer_rule='manufacturer_alias_v1'").fetchone()[0]
print("dòng áp alias:", alias_rows, "| Silver:", check_silver)
assert alias_rows == check_silver

# (3) bỏ riêng từng mục của identity_rules.json
tmp = Path(tempfile.mkdtemp())
orig_path = identity.RULES_PATH


def ablate(group, item):
    cfg = copy.deepcopy(BASE_CFG)
    left = [x for x in cfg[group] if x != item]
    empty = not left
    cfg[group] = left or [item]                    # danh sách không được rỗng: nạp bản đầy đủ rồi vô hiệu hóa mục duy nhất sau khi nạp
    p = tmp / "identity_rules.json"
    p.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    identity.RULES_PATH = p
    identity.load_rules()
    if empty and group == "legal_entity_phrases":
        identity.IDENTITY_RULES["phrase_patterns"] = []
    identity.IDENTITY_RULES["aliases"] = dict(ALIASES)
    squash = lambda t: t.casefold().replace(" ", "").replace(".", "")
    key = squash(item)
    cand = [r for r in mans if key in squash(r)]
    res = run_all(cand)
    ch = [(r, base[r], res[r]) for r in cand if res[r][:2] != base[r][:2]]
    return len(cand), len(ch), sum(mans[r][0] for r, _, _ in ch), sum(mans[r][1] for r, _, _ in ch), ch[:2]


abl = []
for group in ("legal_entity_tokens_latin_suffix", "legal_entity_tokens_vn_both_ends", "legal_entity_phrases", "singular_common_words", "oem_markers", "reference_phrases"):
    for item in BASE_CFG[group]:
        ncand, nch, rows_, rows_i, ex = ablate(group, item)
        abl.append((group, item, ncand, nch, rows_, rows_i, " || ".join(f"{r[:40]} => {b[0]}/{b[1]} -> {a[0]}/{a[1]}" for r, b, a in ex)))
identity.RULES_PATH = orig_path
identity.load_rules()
write_csv("a1_identity_ablation.csv", ["nhom", "muc", "so_gia_tri_thu", "so_gia_tri_doi", "so_dong_doi", "so_dong_identified_doi", "vi_du"], abl)
json.dump({"distinct_manufacturer": len(mans), "rows_alias": alias_rows, "aliases_config": len(ALIASES), "stale_aliases": sum(1 for r in rows if r[3] == 0)},
          open(OUT / "a1_summary.json", "w"), ensure_ascii=False, indent=1)
print(Counter(r[2] for r in rows))
