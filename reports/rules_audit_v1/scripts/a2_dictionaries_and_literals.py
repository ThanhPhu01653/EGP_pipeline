"""A2 (chỉ đọc): đếm số dòng khớp của từ điển (đơn vị, xuất xứ, placeholder model, địa danh, dấu hiệu ghép) và bỏ riêng từng dạng ghép rời / xử lý chữ İ.
Ghi: a2_units.csv, a2_origins.csv, a2_model.csv, a2_place_names.csv, a2_code_literals.csv, a2_summary.json."""
import json
import re
import unicodedata
from collections import Counter

from audit_common import *
from equipment_normalization import identity, identity_fixes as fx

con = connect()
summary = {}
total = con.execute("select count(*) from s").fetchone()[0]
summary["total_rows"] = total

# ---- đơn vị ----
ur = read_json(ROOT / "config" / "units_rules.json")
rows = con.execute("select lower(trim(unit)), unit_status, count(*) from s where unit is not null group by 1, 2").fetchall()
by_status = Counter()
alias_rows = Counter()
for u, st, n in rows:
    by_status[st] += n
    if st == "mapped" and u in ur["unit_aliases"]:
        alias_rows[u] += n
acc_rows = dict(con.execute("select unit_standard, count(*) from s where unit_status='accepted' group by 1").fetchall())
out = [("unit_aliases", k, v, alias_rows.get(k.lower(), 0)) for k, v in ur["unit_aliases"].items()]
out += [("accepted_units", k, "", acc_rows.get(k, 0)) for k in ur["accepted_units"]]
out += [("trang_thai", k, "", v) for k, v in by_status.items()]
for col in ("unit_rule", "packaging_status", "packaging_rule"):
    for k, n in con.execute(f"select {col}, count(*) from s group by 1").fetchall():
        out.append((col, k, "", n))
write_csv("a2_units.csv", ["nhom", "muc", "dich", "so_dong"], out)
summary["unit_status"] = dict(by_status)
summary["unit_aliases_rows"] = sum(alias_rows.values())
summary["unit_aliases_zero_rows"] = [k for k in ur["unit_aliases"] if alias_rows.get(k.lower(), 0) == 0]
summary["accepted_units_zero_rows"] = [k for k in ur["accepted_units"] if acc_rows.get(k, 0) == 0]

# ---- xuất xứ ----
orr = read_json(ROOT / "config" / "origin_rules.json")
std_rows = dict(con.execute("select origin_standard, count(*) from s where origin_standard is not null group by 1").fetchall())
raw_rows = dict(con.execute("select lower(trim(origin_raw)), count(*) from s where origin_raw is not null group by 1").fetchall())
out = [("accepted", k, "", std_rows.get(k, 0)) for k in orr["accepted"]]
out += [("aliases", k, v, raw_rows.get(k, 0)) for k, v in orr["aliases"].items()]
out += [("review_values", k, "", raw_rows.get(k, 0)) for k in orr["review_values"]]
for col in ("origin_status", "origin_rule"):
    for k, n in con.execute(f"select {col}, count(*) from s group by 1").fetchall():
        out.append((col, k, "", n))
write_csv("a2_origins.csv", ["nhom", "muc", "dich", "so_dong"], out)
terr = con.execute("select count(*) from s where origin_rule='origin_territory_paren_v1'").fetchone()[0]
summary["origin_territory_rule_rows"] = terr
summary["origin_territory_rules_config"] = orr["candidate_rules"]["territory_rules"]
summary["origin_accepted_zero_rows"] = [k for k in orr["accepted"] if std_rows.get(k, 0) == 0]
summary["origin_alias_zero_exact_rows"] = [k for k in orr["aliases"] if raw_rows.get(k, 0) == 0]

# ---- model: placeholder, model_mo_ta ----
ir = read_json(ROOT / "config" / "identity_rules.json")
ph = []
PH = set(ir["model_placeholders"])
for m, n, nid in con.execute("""select lower(trim(model)) m, count(*), count(*) filter (where manufacturer_status='accepted' and unit_status in ('accepted','mapped','package_parsed'))
                    from s where model_status='placeholder' group by 1""").fetchall():
    ph.append((m, "model_placeholder_v1" if " ".join(m.split()) in PH else "model_reference_v1", n, nid))
out = [(m, rule, n, nid) for m, rule, n, nid in sorted(ph, key=lambda r: -r[2])]
write_csv("a2_model.csv", ["model_chuan_hoa", "luat", "so_dong", "so_dong_se_doi_tier_neu_bo_placeholder"], out)
summary["placeholder_config"] = ir["model_placeholders"]
summary["placeholder_rows_by_rule"] = Counter()
for m, rule, n, nid in ph:
    summary["placeholder_rows_by_rule"][rule] += n
summary["placeholder_rows_by_rule"] = dict(summary["placeholder_rows_by_rule"])
summary["placeholder_value_rows"] = {m: n for m, rule, n, nid in ph if rule == "model_placeholder_v1"}
pairs = con.execute("select model_raw, equipment_name, count(*) from s where model_raw is not null group by 1, 2").fetchall()
br = Counter()
flagged_total = 0
for model_raw, name, n in pairs:
    if not fx.is_model_mo_ta(model_raw, name):
        continue
    flagged_total += n
    low = model_raw.casefold()
    b1 = sum(1 for w in fx._RX_WORD.findall(low) if any(ch in fx._VN_CHARS for ch in w)) >= 3
    tm = fx._tokens(model_raw)
    b2 = len(tm) >= 2 and isinstance(name, str) and sum(1 for t in tm if t in set(fx._tokens(name))) / len(tm) >= 0.6
    b3 = bool(fx._RX_PHRASE.search(low))
    br["co_dau_>=3_tu" if b1 else ("trung_ten_>=60%" if b2 else "khong_co/theo/cac_co")] += n
summary["model_mo_ta_rows"] = flagged_total
summary["model_mo_ta_by_first_matching_branch"] = dict(br)
silver_flag = con.execute("select count(*) from s where model_mo_ta").fetchone()[0]
summary["model_mo_ta_rows_silver"] = silver_flag
assert flagged_total == silver_flag, (flagged_total, silver_flag)

# ---- địa danh trần, từ chung cố định, dấu hiệu ghép ----
keys = con.execute("select manufacturer_key, count(*), count(*) filter (where identity_tier='identified') from s where manufacturer_key is not null group by 1").fetchall()
kd = {k: (n, ni) for k, n, ni in keys}
out = []
for name in sorted(fx.PLACE_NAMES | fx.FIXED_GENERIC_NAMES):
    n, ni = kd.get(name, (0, 0))
    out.append(("PLACE_NAMES" if name in fx.PLACE_NAMES else "FIXED_GENERIC_NAMES", name, n, ni))
write_csv("a2_place_names.csv", ["tap", "key", "so_dong", "so_dong_identified"], out)
place_rows = sum(r[2] for r in out if r[0] == "PLACE_NAMES")
summary["place_names_total"] = len(fx.PLACE_NAMES)
summary["place_names_with_rows"] = sum(1 for r in out if r[0] == "PLACE_NAMES" and r[2] > 0)
summary["place_names_rows"] = place_rows
summary["fixed_generic"] = {r[1]: r[2] for r in out if r[0] == "FIXED_GENERIC_NAMES"}
comp = []
for k, (n, ni) in kd.items():
    if fx.is_compound_name(k):
        comp.append((k, n, ni))
comp.sort(key=lambda r: -r[1])
write_csv("a2_code_literals.csv", ["compound_key", "so_dong", "so_dong_identified"], comp)
summary["compound_keys"] = len(comp)
summary["compound_rows"] = sum(r[1] for r in comp)

# ---- dạng ghép rời, chữ İ ----
mans = dict(con.execute("select manufacturer, count(*) from s where manufacturer is not null group by 1").fetchall())
identity.load_rules()


def run(raws):
    identity.manufacturer_key.cache_clear()
    return {r: identity.manufacturer_key(r)["manufacturer_key"] for r in raws}


base = run(mans)
sep_out = []
saved = dict(identity._SEPARATED_FORMS)
for form in list(saved):
    identity._SEPARATED_FORMS.pop(form)
    res = run(mans)
    ch = [r for r in mans if res[r] != base[r]]
    sep_out.append((" ".join(form), saved[form], len(ch), sum(mans[r] for r in ch)))
    identity._SEPARATED_FORMS[form] = saved[form]
write_csv("a2_separated_forms.csv", ["dang_roi", "dang_lien", "so_gia_tri_doi", "so_dong_doi"], sep_out)
# chữ İ: bỏ xử lý riêng (chỉ casefold)
cand = [r for r in mans if "İ" in r or "i\u0307" in r.lower() or "I\u0307" in r]
orig_clean = identity._clean_text
identity._clean_text = lambda t: " ".join(unicodedata.normalize("NFC", t.translate(identity._INVISIBLE_CHARS)).casefold().split())
res = {}
identity.manufacturer_key.cache_clear()
for r in cand:
    res[r] = identity.manufacturer_key(r)["manufacturer_key"]
identity._clean_text = orig_clean
identity.manufacturer_key.cache_clear()
chg = [r for r in cand if res[r] != base[r]]
summary["chu_I_cham"] = {"gia_tri_chua_I_cham": len(cand), "dong": sum(mans[r] for r in cand), "gia_tri_doi_key_neu_bo_xu_ly_rieng": len(chg), "dong_doi": sum(mans[r] for r in chg),
                         "vi_du": [(r[:50], base[r], res[r]) for r in chg[:3]]}
# xử lý İ có nằm trong hàm gấp chung không: _clean_text là hàm dùng chung cho mọi giá trị, thay "İ" -> "I" cố định + bỏ U+0307 sau chữ i
summary["clean_text_has_special_case_I_dot"] = True
json.dump(summary, open(OUT / "a2_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: summary[k] for k in summary if k not in ("placeholder_value_rows", "origin_alias_zero_exact_rows", "unit_aliases_zero_rows")}, ensure_ascii=False, default=str)[:3000])
