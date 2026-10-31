"""Khảo sát CHỈ ĐỌC để tối ưu config/units_rules.json và config/origin_rules.json.

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/rules_tuning_v1/survey.py
Đọc: data/silver/equipments/**/*.parquet (run 26/10), config/*.json (chỉ đọc).
Ghi: reports/rules_tuning_v1/*.csv, summary.json. Không sửa config, code, dữ liệu.

Lưu ý phương pháp:
- Đơn vị nhóm theo cột `unit` (đã clean_text: NFC, chữ thường, gộp khoảng trắng) vì đó là
  đầu vào của units.py; `unit_raw_example` là một giá trị raw tiêu biểu.
- "Cứu được" (rescuable) = số dòng unmapped/needs_review có manufacturer_status='accepted'
  và model_status='present' -> sẽ lên identity_tier 'identified' NẾU đơn vị chuẩn hóa được.
  Đây là CẬN TRÊN, không phải dự báo.
- Xuất xứ nhóm theo `origin_raw` (đúng đầu vào của origins.py, giữ \\r\\n).
- B5 dùng danh sách tên nước tiếng Anh viết tay trong file này (biến REF),
  KHÔNG phải config; chỉ để gợi ý ứng viên.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv
import json
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

ROOT = project_root()
OUT = ROOT / "reports" / "rules_tuning_v1"
SILVER = ROOT / "data" / "silver" / "equipments"
UNITS = json.loads((ROOT / "config/units_rules.json").read_bytes().decode("utf-8-sig"))
ORIGINS = json.loads((ROOT / "config/origin_rules.json").read_bytes().decode("utf-8-sig"))

con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(SILVER).as_posix()}/**/*.parquet')")
q = lambda sql, *a: con.execute(sql, list(a)).fetchall()
summary = {}


def write_csv(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {name}: {len(rows)} dòng")


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def strip_accents(text):
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


TOTAL = q("select count(*) from s")[0][0]
summary["total_rows"] = TOTAL
RESCUE = "count(*) filter (where manufacturer_status='accepted' and model_status='present')"

# ================= A. ĐƠN VỊ =================
print("A1")
rows = q(f"""select unit, min(unit_raw), count(*), {RESCUE}
             from s where unit_status='unmapped' group by unit order by 3 desc, 1""")
total_unmapped = sum(r[2] for r in rows)
total_unmapped_rescue = sum(r[3] for r in rows)
write_csv("A1_unit_unmapped_top100.csv",
          ["unit(clean)", "unit_raw_example", "rows", "rows_identity_rescuable(accepted+present)"],
          [list(r) for r in rows[:100]])
top100 = rows[:100]
summary["A1"] = {
    "unmapped_rows": total_unmapped, "unmapped_distinct_values": len(rows),
    "rescuable_rows_all_unmapped": total_unmapped_rescue,
    "top100_rows": sum(r[2] for r in top100), "top100_rescuable_rows": sum(r[3] for r in top100),
}

print("A2")
names_sql = """select unit, equipment_name, count(*) c from s where unit = ? group by 1,2 order by 3 desc, 2 limit 3"""
nr = q(f"""select unit, min(unit_raw), count(*), {RESCUE} from s where unit_status='needs_review'
           group by unit order by 3 desc, 1""")
nr_map = {r[0]: r for r in nr}


def sample_names(unit):
    return " || ".join(f"{n} ({c})" for _, n, c in q(names_sql, unit))


review_units = UNITS["review_units"]
write_csv("A2_unit_needs_review_top30.csv",
          ["unit(clean)", "unit_raw_example", "rows", "rows_identity_rescuable", "top3_equipment_names"],
          [[r[0], r[1], r[2], r[3], sample_names(r[0])] for r in nr[:30]])
all_rows = []
for unit in review_units:
    r = nr_map.get(unit)
    all_rows.append([unit, r[2] if r else 0, r[3] if r else 0, sample_names(unit) if r else ""])
write_csv("A2_review_units_all.csv",
          ["review_unit", "rows", "rows_identity_rescuable", "top3_equipment_names"], all_rows)
summary["A2"] = {
    "needs_review_rows": sum(r[2] for r in nr), "needs_review_distinct": len(nr),
    "needs_review_rescuable_rows": sum(r[3] for r in nr),
    "review_units_in_config": review_units,
    "needs_review_values_not_in_review_units": [r[0] for r in nr if r[0] not in review_units][:20],
}

print("A3")
ALLOWED_PKG = {"chai", "lọ", "can", "hộp", "túi", "gói"}
ALLOWED_CU = {"ml", "lít", "test", "tests", "cái", "đôi"}
rows = q(f"""select unit, min(unit_raw), first(unit_status), first(packaging_status), count(*), {RESCUE}
             from s where regexp_matches(unit, '\\d') and packaging_status <> 'parsed'
             group by unit order by 5 desc, 1""")
NUM = re.compile(r"\d[\d.,]*")


def classify(text):
    has_paren = "(" in text or ")" in text
    plain = re.sub(r"[()]", " ", text)
    nums = list(NUM.finditer(plain))
    prefix = plain[: nums[0].start()].strip(" /:-x*") if nums else plain
    after = plain[nums[0].end():].strip(" /:-)") if nums else ""
    multi = len(nums) > 1 or bool(re.search(r"\d\s*[x*×]\s*\d", plain))
    cu = re.sub(r"\s+", " ", after).strip()
    flags = {
        "has_paren": has_paren, "multi_number": multi, "no_package_prefix": prefix == "",
        "package_unknown": prefix != "" and prefix not in ALLOWED_PKG,
        "content_unit_unknown": prefix in ALLOWED_PKG and cu not in ALLOWED_CU,
    }
    if flags["no_package_prefix"]:
        primary = "no_package_prefix"
    elif flags["package_unknown"]:
        primary = "package_unknown"
    elif flags["multi_number"]:
        primary = "multi_number"
    elif flags["content_unit_unknown"]:
        primary = "content_unit_unknown"
    elif has_paren:
        primary = "paren_format_only"
    else:
        primary = "other"
    return primary, flags, prefix, cu


cat_rows, cat_vals = Counter(), Counter()
pkg_words, cu_words, flag_rows = Counter(), Counter(), Counter()
detail = []
for unit, raw, ustatus, pstatus, n, resc in rows:
    primary, flags, prefix, cu = classify(unit)
    cat_rows[primary] += n
    cat_vals[primary] += 1
    for k, v in flags.items():
        if v:
            flag_rows[k] += n
    if flags["package_unknown"]:
        pkg_words[prefix] += n
    if flags["content_unit_unknown"]:
        cu_words[cu] += n
    detail.append([unit, raw, ustatus, pstatus, n, resc, primary,
                   "|".join(k for k, v in flags.items() if v), prefix, cu])
write_csv("A3_packaging_top50.csv",
          ["unit(clean)", "unit_raw_example", "unit_status", "packaging_status", "rows",
           "rows_identity_rescuable", "primary_category", "flags", "package_word", "content_part"],
          detail[:50])
write_csv("A3_packaging_category_totals.csv", ["primary_category", "distinct_values", "rows"],
          [[k, cat_vals[k], cat_rows[k]] for k, _ in cat_rows.most_common()])
write_csv("A3_package_words_unknown_top30.csv", ["package_word", "rows"], pkg_words.most_common(30))
write_csv("A3_content_units_unknown_top30.csv", ["content_part(after number)", "rows"], cu_words.most_common(30))
summary["A3"] = {
    "rows_with_digit_not_parsed": sum(r[4] for r in rows), "distinct_values": len(rows),
    "primary_category_rows": dict(cat_rows), "flag_rows_multi_label": dict(flag_rows),
    "by_unit_status": dict(q("""select unit_status, count(*) from s
        where regexp_matches(unit,'\\d') and packaging_status <> 'parsed' group by 1""")),
    "by_packaging_status": dict(q("""select packaging_status, count(*) from s
        where regexp_matches(unit,'\\d') and packaging_status <> 'parsed' group by 1""")),
    "note": "Cột unit_status cho thấy dòng đã có unit_standard (accepted/mapped) hay chưa; packaging độc lập với identity_tier.",
}

print("A4")
accepted = set(UNITS["accepted_units"])
a4 = []
for key, target in UNITS["unit_aliases"].items():
    if target not in accepted:
        n = q("select count(*) from s where unit_status='mapped' and unit=?", key)[0][0]
        ident = q("select count(*) from s where unit=? and identity_tier='identified'", key)[0][0]
        a4.append([key, target, n, ident])
standard_rows = q("""select unit_standard, count(*), count(*) filter (where identity_tier='identified')
                     from s where unit_status='mapped' group by 1 order by 2 desc""")
extra = [[u, n, i] for u, n, i in standard_rows if u not in accepted]
write_csv("A4_alias_targets_not_in_accepted.csv",
          ["alias_key", "alias_target", "rows_mapped(by this key)", "rows_identified"], a4)
write_csv("A4_mapped_unit_standard_not_in_accepted.csv",
          ["unit_standard", "rows_mapped", "rows_identified"], extra)
summary["A4"] = {"aliases_total": len(UNITS["unit_aliases"]),
                 "alias_targets_not_in_accepted": [a[:2] for a in a4],
                 "rows": sum(a[2] for a in a4), "rows_identified": sum(a[3] for a in a4)}

print("A5")
con.execute("""create temp table g as
  select manufacturer_key mk, model_match_key mm, unit_standard u,
         median(cast(unit_price as double)) p, count(*) n
  from s where identity_tier='identified' and unit_price > 0
  group by 1,2,3""")
con.execute("""create temp table pairs as
  select a.u ua, b.u ub, a.p/b.p ratio, a.n na, b.n nb
  from g a join g b on a.mk=b.mk and a.mm=b.mm and a.u < b.u""")
pr = q("""select ua, ub, count(*) groups, median(ratio), quantile_cont(ratio,0.25), quantile_cont(ratio,0.75),
          sum(na), sum(nb) from pairs group by 1,2 order by 3 desc, 1, 2 limit 30""")
write_csv("A5_unit_pairs_top30.csv",
          ["unit_A", "unit_B", "groups", "median_ratio_priceA/priceB", "q25_ratio", "q75_ratio",
           "rows_A_in_groups", "rows_B_in_groups"],
          [[r[0], r[1], r[2], round(r[3], 4), round(r[4], 4), round(r[5], 4), r[6], r[7]] for r in pr])
summary["A5"] = {
    "groups_total(identified, price>0)": q("select count(*) from (select 1 from g group by mk, mm)")[0][0],
    "groups_with_2plus_units": q("select count(*) from (select 1 from g group by mk, mm having count(*)>1)")[0][0],
    "method": "median(giá) mỗi (hãng, model, đơn vị) rồi tỷ lệ A/B trong cùng nhóm; lấy trung vị tỷ lệ qua các nhóm. "
              "A<B theo thứ tự chữ cái. Nhóm model chung (nhiều công ty) không bị loại.",
}

# ================= B. XUẤT XỨ =================
print("B")
REVIEW_TERMS = ORIGINS["candidate_rules"]["review_terms"]
COND_TERMS = ORIGINS["candidate_rules"]["conditional_terms"]
status_rows = dict(q("select origin_status, count(*) from s group by 1"))
summary["B_status_rows"] = status_rows


def reason_category(reason):
    if reason is None:
        return "null"
    if reason.startswith("Điều kiện/phủ định/lựa chọn"):
        return "conditional_terms"
    if reason.startswith("Ngữ cảnh/mô tả cần kiểm tra"):
        return "review_terms"
    if reason.startswith("Có ứng viên nhưng cấu trúc"):
        return "candidate_but_structure_not_simple"
    review_reasons = set(ORIGINS["review_values"].values())
    if any(part in review_reasons for part in reason.split("; ")):
        return "review_values(config)"
    return "other"


g = q("""select origin_raw, origin_status, origin_candidates, origin_reason, count(*)
         from s where origin_status in ('needs_review','unmapped','multiple_candidates')
         group by 1,2,3,4""")
# B1: theo nhóm lý do
cat = Counter()
cat_cand = defaultdict(Counter)
term_rows, term_samples = Counter(), defaultdict(Counter)
cond_rows, cond_samples = Counter(), defaultdict(Counter)
reviewval_rows = Counter()
for raw, status, cands, reason, n in g:
    if status != "needs_review":
        continue
    c = reason_category(reason)
    cat[c] += n
    k = len(json.loads(cands)) if cands else 0
    cat_cand[c]["0" if k == 0 else "1" if k == 1 else "2+"] += n
    if c == "review_terms":
        for t in dict.fromkeys(x.strip() for x in reason.split(":", 1)[1].split(",")):
            term_rows[t] += n
            term_samples[t][raw] += n
    elif c == "conditional_terms":
        for t in dict.fromkeys(x.strip() for x in reason.split(":", 1)[1].split(",")):
            cond_rows[t] += n
            cond_samples[t][raw] += n
    elif c == "review_values(config)":
        for part in dict.fromkeys(reason.split("; ")):
            reviewval_rows[part] += n
total_nr = sum(cat.values())
write_csv("B1_needs_review_by_reason.csv",
          ["reason_category", "rows", "pct_of_needs_review", "rows_0_candidates", "rows_1_candidate", "rows_2plus_candidates"],
          [[k, v, round(v / total_nr * 100, 4), cat_cand[k]["0"], cat_cand[k]["1"], cat_cand[k]["2+"]]
           for k, v in cat.most_common()])
write_csv("B1_review_values_config_reasons.csv", ["reason(review_values)", "rows"], reviewval_rows.most_common())
top_terms = term_rows.most_common(20)
write_csv("B1_review_terms_top20.csv", ["review_term", "rows(row đếm 1 lần/từ)", "distinct_raw_values"],
          [[t, n, len(term_samples[t])] for t, n in top_terms])
write_csv("B1_review_terms_samples.csv", ["review_term", "sample_origin_raw", "rows"],
          [[t, v.replace("\r", "\\r").replace("\n", "\\n"), c]
           for t, _ in top_terms for v, c in term_samples[t].most_common(5)])
write_csv("B1_conditional_terms_top20.csv", ["conditional_term", "rows", "sample_origin_raw(top1)"],
          [[t, n, cond_samples[t].most_common(1)[0][0].replace("\r", "\\r").replace("\n", "\\n")]
           for t, n in cond_rows.most_common(20)])
summary["B1"] = {"needs_review_rows": total_nr, "by_reason_category": dict(cat),
                 "review_term_rows_total(a row counted once per term)": sum(term_rows.values()),
                 "note": "Chỉ dòng đi vào nhánh review_terms (không dính conditional/scope/multiple) được tính cho từ review_terms; "
                         "dòng có nhiều từ được tính ở mỗi từ nên tổng theo từ >= số dòng."}

# B2: needs_review có đúng 1 ứng viên
one = Counter()
one_meta = {}
for raw, status, cands, reason, n in g:
    if status == "needs_review" and cands and len(json.loads(cands)) == 1:
        one[raw] += n
        one_meta[raw] = (json.loads(cands)[0], reason_category(reason), reason)
write_csv("B2_needs_review_single_candidate_top50.csv",
          ["origin_raw", "rows", "candidate", "reason_category", "reason"],
          [[r.replace("\r", "\\r").replace("\n", "\\n"), n, one_meta[r][0], one_meta[r][1], one_meta[r][2]]
           for r, n in one.most_common(50)])
by_cat_one = Counter()
for r, n in one.items():
    by_cat_one[one_meta[r][1]] += n
summary["B2"] = {"needs_review_single_candidate_rows": sum(one.values()), "distinct_values": len(one),
                 "by_reason_category": dict(by_cat_one), "top50_rows": sum(n for _, n in one.most_common(50))}

# B3: unmapped
un = Counter()
for raw, status, cands, reason, n in g:
    if status == "unmapped":
        un[raw] += n
write_csv("B3_unmapped_top50.csv", ["origin_raw", "rows"],
          [[r.replace("\r", "\\r").replace("\n", "\\n"), n] for r, n in un.most_common(50)])
summary["B3"] = {"unmapped_rows": sum(un.values()), "distinct_values": len(un), "top50_rows": sum(n for _, n in un.most_common(50))}

# B4: multiple_candidates
mc = Counter()
mc_c = {}
pair_counts = Counter()
for raw, status, cands, reason, n in g:
    if status == "multiple_candidates":
        mc[raw] += n
        cl = json.loads(cands)
        mc_c[raw] = cl
        sc = set(cl)
        if {"đài loan", "trung quốc"} <= sc:
            pair_counts["đài loan + trung quốc (chứa cả hai)"] += n
            if sc == {"đài loan", "trung quốc"}:
                pair_counts["đài loan + trung quốc (đúng hai nước)"] += n
        if {"hồng kông", "trung quốc"} <= sc:
            pair_counts["hồng kông + trung quốc (chứa cả hai)"] += n
            if sc == {"hồng kông", "trung quốc"}:
                pair_counts["hồng kông + trung quốc (đúng hai nước)"] += n
write_csv("B4_multiple_candidates_top30.csv", ["origin_raw", "rows", "candidates"],
          [[r.replace("\r", "\\r").replace("\n", "\\n"), n, " | ".join(mc_c[r])] for r, n in mc.most_common(30)])
write_csv("B4_taiwan_hongkong_china_counts.csv", ["pattern", "rows"], sorted(pair_counts.items()))
summary["B4"] = {"multiple_candidates_rows": sum(mc.values()), "distinct_values": len(mc),
                 "pair_counts": dict(pair_counts), "top30_rows": sum(n for _, n in mc.most_common(30))}

# B5: tên nước tiếng Anh/không dấu chưa có trong aliases (unmapped + needs_review)
REF = set("""afghanistan albania algeria andorra angola argentina armenia australia austria azerbaijan bahamas bahrain bangladesh barbados belarus belgium belize benin bhutan bolivia bosnia botswana brazil brunei bulgaria burma cambodia cameroon canada chad chile china colombia congo croatia cuba cyprus czechia denmark ecuador egypt estonia ethiopia fiji finland france georgia germany ghana greece guatemala haiti honduras hungary iceland india indonesia iran iraq ireland israel italy jamaica japan jordan kazakhstan kenya korea kuwait laos latvia lebanon liberia libya liechtenstein lithuania luxembourg macau madagascar malaysia maldives malta mexico moldova monaco mongolia montenegro morocco myanmar namibia nepal netherlands holland nigeria norway oman pakistan panama paraguay peru philippines poland portugal qatar romania russia rwanda senegal serbia singapore slovakia slovenia somalia spain sudan sweden switzerland syria taiwan tanzania thailand tunisia turkey uganda ukraine uruguay uzbekistan venezuela vietnam yemen zambia zimbabwe england scotland wales usa uk uae""".split())
REF |= {"new zealand", "south africa", "south korea", "north korea", "hong kong", "sri lanka", "united states",
        "united kingdom", "costa rica", "saudi arabia", "czech republic", "dominican republic", "el salvador",
        "puerto rico", "slovak republic", "great britain", "republic of korea", "united arab emirates"}
# tên chuẩn đã nhận diện (dùng cùng từ điển origins.py)
import sys
sys.path.insert(0, str(ROOT / "src"))
from equipment_normalization import origins as origin_module
origin_module.load_rules()
recognized = set(origin_module.ORIGIN_RULES["names"]) | set(ORIGINS["review_values"])
ref_en = {r for r in REF if r not in recognized}
# dạng không dấu của tên/alias tiếng Việt đã có -> ứng viên "chưa dấu"
unaccented, short_forms = {}, {}
for name in origin_module.ORIGIN_RULES["names"]:
    plain = strip_accents(name)
    if plain != name and plain not in recognized:
        # dạng không dấu <= 3 ký tự (y, bi, uc, ao, my, lao...) trùng quá nhiều từ thường -> tách riêng
        (short_forms if len(plain) <= 3 else unaccented).setdefault(plain, name)
ref_all = {**{r: ("english", None) for r in ref_en}, **{p: ("unaccented_vi", t) for p, t in unaccented.items()},
           **{p: ("short_unaccented_ambiguous", t) for p, t in short_forms.items()}}
cand_patterns = {k: re.compile(r"(?<![\w])" + re.escape(k) + r"(?![\w])") for k in ref_all}
b5_rows, b5_samples, b5_kind = Counter(), defaultdict(Counter), {}
for raw, status, cands, reason, n in g:
    if status not in ("unmapped", "needs_review"):
        continue
    text = norm(raw)
    for key, pat in cand_patterns.items():
        if pat.search(text):
            b5_rows[(key, status)] += n
            b5_samples[key][raw] += n
            b5_kind[key] = ref_all[key]
agg = Counter()
for (key, status), n in b5_rows.items():
    agg[key] += n
out, short_out = [], []
for key, n in agg.most_common():
    if b5_kind[key][0] == "short_unaccented_ambiguous":
        short_out.append([key, b5_kind[key][1], n, b5_rows.get((key, "unmapped"), 0), b5_rows.get((key, "needs_review"), 0),
                          " || ".join(f"{v.replace(chr(13), '').replace(chr(10), '/')} ({c})" for v, c in b5_samples[key].most_common(3))])
for key, n in [kv for kv in agg.most_common() if b5_kind[kv[0]][0] != "short_unaccented_ambiguous"][:30]:
    kind, target = b5_kind[key]
    out.append([key, kind, target or "", n, b5_rows.get((key, "unmapped"), 0), b5_rows.get((key, "needs_review"), 0),
                " || ".join(f"{v.replace(chr(13), '').replace(chr(10), '/')} ({c})" for v, c in b5_samples[key].most_common(3))])
write_csv("B5_country_like_not_in_aliases_top30.csv",
          ["string", "kind", "unaccented_of", "rows_total", "rows_unmapped", "rows_needs_review", "top3_origin_raw"], out)
write_csv("B5_short_unaccented_forms_ambiguous.csv",
          ["string", "unaccented_of", "rows_total", "rows_unmapped", "rows_needs_review", "top3_origin_raw"], short_out)
summary["B5"] = {"short_forms_excluded_from_top30": [r[0] for r in short_out],"reference_english_names": len(ref_en), "unaccented_forms": len(unaccented),
                 "distinct_matched_strings(không gồm dạng ngắn)": len(out), "rows_matched_sum(có thể đếm trùng, không gồm dạng ngắn)": sum(r[3] for r in out),
                 "note": "Danh sách tham chiếu tiếng Anh viết tay trong survey.py, không phải config; khớp theo cụm nguyên từ, "
                         "dạng không dấu ngắn (my, duc, anh...) có thể nhầm với từ khác."}

(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
