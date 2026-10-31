"""Phần B — mô phỏng CHỈ ĐỌC thay đổi quy tắc xuất xứ (O1–O4).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/rules_tuning_v1/sim/origins_sim.py
Đọc Silver run 26/10 + config/origin_rules.json (chỉ đọc). Thay đổi áp lên BẢN SAO trong bộ nhớ:
- O4 (alias) dùng file config tạm trong thư mục sim/ (origin_rules_O4_tmp.json) nạp qua origins.RULES_PATH
  của tiến trình này; config gốc không bị sửa.
- O2 vá ORIGIN_RULES['review_pattern'] trong bộ nhớ.
- O1, O3 là lớp hậu xử lý trên kết quả engine (O1 chỉ xét các dòng đã tới bước review, tức không dính
  review_values/không ứng viên/conditional/scoped/multiple — đúng vị trí "trước bước review_terms").
Ghi: reports/rules_tuning_v1/sim/B_*.csv, B_summary.json.

Quy ước O1 (theo đặc tả): tách đoạn bằng cùng cơ chế origins._separators (segment_separator_pattern +
ranh giới xuống dòng, không tách bên trong tên nước); đoạn (bỏ ký tự đầu không phải chữ/số như '+', '-', '*')
bắt đầu bằng nhãn trong origin_labels; phần sau nhãn có đúng MỘT nước, không chứa conditional_terms hay
context_prefixes -> gán, rule origin_labeled_v1, status extracted_single.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from project_paths import project_root  # noqa: E402
import copy
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

import sys
ROOT = project_root()
sys.path.insert(0, str(ROOT / "src"))
from equipment_normalization import origins as O  # noqa: E402

OUT = ROOT / "reports" / "rules_tuning_v1" / "sim"
SEED = 20261026
CFG_PATH = ROOT / "config" / "origin_rules.json"
TMP_CFG = OUT / "origin_rules_O4_tmp.json"
STANDARDIZED = {"accepted", "mapped", "auto_corrected", "extracted_single"}
O2_TERMS = {"thiết bị", "vật tư", "công nghệ", "sản phẩm"}

con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(ROOT).as_posix()}/data/silver/equipments/**/*.parquet')")
TOTAL = con.execute("select count(*) from s").fetchone()[0]
status_total = dict(con.execute("select origin_status, count(*) from s group by 1").fetchall())
BASE_STD = sum(status_total.get(k, 0) for k in STANDARDIZED)


def write_csv(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {name}: {len(rows)} dòng")


def esc(text):
    return text.replace("\r", "\\r").replace("\n", "\\n")


def reason_category(reason):
    if reason is None:
        return "null"
    if reason.startswith("Điều kiện/phủ định/lựa chọn"):
        return "conditional_terms"
    if reason.startswith("Ngữ cảnh/mô tả cần kiểm tra"):
        return "review_terms"
    if reason.startswith("Có ứng viên nhưng cấu trúc"):
        return "structure"
    return "other"


# ---------------- nạp dữ liệu nền ----------------
O.RULES_PATH = CFG_PATH
O.load_rules()
BASE_CONFIG = copy.deepcopy(O.ORIGIN_RULES["config_snapshot"])
alias_markers = ("ch sec", "greece")
groups = con.execute("""select origin_raw, origin_status, origin_standard, origin_rule, origin_reason,
        origin_candidates, origin_matches, count(*) rows
        from s where origin_raw is not null and (origin_status in ('needs_review','multiple_candidates','extracted_single','auto_corrected')
           or lower(origin_raw) like '%ch sec%' or lower(origin_raw) like '%greece%')
        group by all""").fetchall()
COLS = ["raw", "status", "standard", "rule", "reason", "cands", "matches", "rows"]
G = [dict(zip(COLS, r)) for r in groups]
for g in G:
    g["cat"] = reason_category(g["reason"]) if g["status"] == "needs_review" else None
print("groups", len(G), "| rows", sum(g["rows"] for g in G))


# ---------------- tiện ích phân đoạn / O1 / O3 ----------------
def seg_spans(text, matches, original):
    offsets = O._normalized_with_offsets(original)[1]
    spans = [{"start": m["normalized_start"], "end": m["normalized_end"]} for m in matches]
    seps = O._separators(text, spans, False, O._line_separators(original, text, offsets))
    out, pos = [], 0
    for a, b in seps:
        out.append((pos, a))
        pos = b
    out.append((pos, len(text)))
    return [(a, b) for a, b in out if b > a]


def compile_labels():
    ctx = O.ORIGIN_RULES["context"]
    labels = sorted(ctx["origin_labels"], key=lambda x: (-len(x), x))
    return {
        "label": re.compile(r"(?:" + "|".join(re.escape(x) for x in labels) + r")(?!\w)"),
        "prefix": re.compile(O._phrase_pattern(ctx["context_prefixes"])),
    }


def o1_assign(original, matches):
    """Trả (standard, detail) hoặc (None, lý do)."""
    text, _ = O._normalized_with_offsets(original)
    pats = compile_labels()
    found = []
    for a, b in seg_spans(text, matches, original):
        seg = text[a:b]
        lead = 0
        while lead < len(seg) and not seg[lead].isalnum():
            lead += 1
        m = pats["label"].match(seg, lead)
        if not m:
            continue
        after_start = m.end()
        while after_start < b - a and seg[after_start] in " :":
            after_start += 1
        after_abs = a + after_start
        after_text = text[after_abs:b]
        if O.ORIGIN_RULES["conditional_pattern"].search(after_text) or pats["prefix"].search(after_text):
            found.append(("blocked", None))
            continue
        countries = {mt["origin_standard"] for mt in matches
                     if mt["normalized_start"] >= after_abs and mt["normalized_end"] <= b}
        found.append(("one" if len(countries) == 1 else "n=" + str(len(countries)), next(iter(countries)) if len(countries) == 1 else None))
    ones = {c for k, c in found if k == "one"}
    if len(ones) == 1:
        return next(iter(ones)), "labeled"
    if len(ones) > 1:
        return None, "conflict_labels"
    return None, "no_label_with_one_country" if found else "no_label_segment"


def o3_assign(original, cands, matches):
    sc = set(cands)
    for main, other in (("đài loan", "trung quốc"), ("hồng kông", "trung quốc")):
        if sc != {main, other}:
            continue
        text, _ = O._normalized_with_offsets(original)
        mains = [m for m in matches if m["origin_standard"] == main]
        others = [m for m in matches if m["origin_standard"] == other]
        ok = bool(mains) and bool(others)
        for o in others:
            prev = [m for m in mains if m["normalized_end"] <= o["normalized_start"]]
            if not prev:
                ok = False
                break
            gap = text[max(m["normalized_end"] for m in prev):o["normalized_start"]]
            if not (gap.strip(" ,;/|-–—(") == "" and gap.strip() != ""):
                ok = False
                break
        if ok:
            return main
    return None


# ---------------- engine biến thể ----------------
class FilteredReview:
    """O2: bỏ các từ review 'thiết bị'... khi nằm trong đoạn có organization_markers."""

    def __init__(self, base):
        self.base = base

    def finditer(self, text):
        org = O.ORIGIN_RULES["organization_pattern"]
        hits = list(self.base.finditer(text))
        for h in hits:
            if h.group() in O2_TERMS:
                seg_a = max([i + 1 for i in range(h.start()) if text[i] in ",.;/|-–—()"] or [0])
                seg_b = min([i for i in range(h.end(), len(text)) if text[i] in ",.;/|-–—()"] or [len(text)])
                if org.search(text[seg_a:seg_b]):
                    continue
            yield h


def set_engine(variant):
    cfg = copy.deepcopy(BASE_CONFIG)
    if "O4" in variant:
        cfg["aliases"]["ch sec"] = "séc"
        cfg["aliases"]["greece"] = "hy lạp"
        TMP_CFG.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
        O.RULES_PATH = TMP_CFG
    else:
        O.RULES_PATH = CFG_PATH
    O.load_rules()
    if "O2" in variant:
        O.ORIGIN_RULES["review_pattern"] = FilteredReview(O.ORIGIN_RULES["review_pattern"])


def run_engine(variant, subset):
    set_engine(variant)
    out = {}
    for g in subset:
        r = O.normalize_origin(g["raw"])
        out[g["raw"]] = {"status": r["origin_status"], "standard": r["origin_standard"], "rule": r["origin_rule"],
                         "reason": r["origin_reason"], "cands": r["origin_candidates"], "matches": r["origin_matches"]}
    return out


def base_view(g):
    return {"status": g["status"], "standard": g["standard"], "rule": g["rule"], "reason": g["reason"],
            "cands": json.loads(g["cands"]) if g["cands"] else [], "matches": json.loads(g["matches"]) if g["matches"] else []}


# ---------------- kiểm tra nền ----------------
rnd = random.Random(SEED)
sample = rnd.sample(G, min(15000, len(G)))
res = run_engine("base", sample)
bad = sum(1 for g in G if False)
mismatch = [g["raw"] for g in sample if (res[g["raw"]]["status"], res[g["raw"]]["standard"], res[g["raw"]]["rule"]) != (g["status"], g["standard"], g["rule"])]
summary = {"total_rows": TOTAL, "seed": SEED, "baseline_standardized_rows": BASE_STD,
           "baseline_coverage_pct": round(BASE_STD / TOTAL * 100, 4),
           "baseline_check": {"sampled_groups": len(sample), "mismatch_groups": len(mismatch), "mismatch_examples": [esc(x) for x in mismatch[:5]]},
           "status_rows": status_total}
print("baseline check", summary["baseline_check"])

# ---------------- chạy các kịch bản ----------------
REACH = lambda g: (g["status"] == "needs_review" and g["cat"] in ("review_terms", "structure"))
scen = {}  # name -> {raw: new view} (chỉ nhóm thay đổi hoặc được tính)

# O1
o1, o1_diff, o1_reason, o1_applied_other = {}, [], Counter(), []
for g in G:
    if g["status"] in ("needs_review", "extracted_single", "auto_corrected") and (REACH(g) or g["status"] in ("extracted_single", "auto_corrected")):
        std, why = o1_assign(g["raw"], json.loads(g["matches"]) if g["matches"] else [])
        o1_reason[(g["status"], g["cat"], why)] += g["rows"]
        if std is None:
            continue
        cands = json.loads(g["cands"]) if g["cands"] else []
        if g["status"] == "needs_review":
            if len(cands) == 1 and cands[0] != std or len(cands) != 1:
                o1_diff.append([esc(g["raw"]), g["rows"], g["standard"], "|".join(cands), std])
            o1[g["raw"]] = {"status": "extracted_single", "standard": std, "rule": "origin_labeled_v1"}
        else:
            if g["standard"] != std:
                o1_diff.append([esc(g["raw"]), g["rows"], g["standard"], "|".join(cands), std])
scen["O1"] = o1
# tiềm năng O1 cho multiple_candidates (không áp dụng; chỉ đo)
o1b_rows = 0
o1b_ex = []
for g in G:
    if g["status"] == "multiple_candidates":
        std, why = o1_assign(g["raw"], json.loads(g["matches"]))
        if std is not None:
            o1b_rows += g["rows"]
            if len(o1b_ex) < 10:
                o1b_ex.append([esc(g["raw"]), g["rows"], g["cands"], std])
summary["O1_multiple_potential_not_applied"] = {"rows": o1b_rows, "note": "multiple_candidates có đoạn nhãn xuất xứ với đúng 1 nước; không áp vì đặc tả đặt O1 trước bước review_terms (sau multiple)"}

# O2
sub_o2 = [g for g in G if g["status"] == "needs_review" and g["cat"] == "review_terms"]
r_o2 = run_engine("O2", sub_o2)
scen["O2"] = {g["raw"]: r_o2[g["raw"]] for g in sub_o2 if (r_o2[g["raw"]]["status"], r_o2[g["raw"]]["standard"]) != (g["status"], g["standard"])}

# O3
o3 = {}
for g in G:
    if g["status"] == "multiple_candidates":
        cands = json.loads(g["cands"])
        std = o3_assign(g["raw"], cands, json.loads(g["matches"]))
        if std:
            o3[g["raw"]] = {"status": "extracted_single", "standard": std, "rule": "origin_territory_paren_v1"}
scen["O3"] = o3

# O4
sub_o4 = [g for g in G if any(m in g["raw"].lower() for m in alias_markers)]
r_o4 = run_engine("O4", sub_o4)
scen["O4"] = {g["raw"]: r_o4[g["raw"]] for g in sub_o4 if (r_o4[g["raw"]]["status"], r_o4[g["raw"]]["standard"]) != (g["status"], g["standard"])}

# tổng hợp: engine O2+O4 trên hợp, rồi O1/O3 hậu xử lý
union = {g["raw"]: g for g in sub_o2}
union.update({g["raw"]: g for g in sub_o4})
r_comb = run_engine("O2O4", list(union.values()))
comb = {}
final_view = {}
for g in G:
    v = (r_comb.get(g["raw"]) if g["raw"] in r_comb else base_view(g))
    final_view[g["raw"]] = v
for g in G:
    v = final_view[g["raw"]]
    out = v
    # O3 trên multiple
    if v["status"] == "multiple_candidates":
        std = o3_assign(g["raw"], v["cands"], v["matches"])
        if std:
            out = {"status": "extracted_single", "standard": std, "rule": "origin_territory_paren_v1", "cands": v["cands"], "matches": v["matches"]}
    elif v["status"] == "needs_review" and reason_category(v["reason"]) in ("review_terms", "structure"):
        std, why = o1_assign(g["raw"], v["matches"])
        if std:
            out = {"status": "extracted_single", "standard": std, "rule": "origin_labeled_v1", "cands": v["cands"], "matches": v["matches"]}
    final_view[g["raw"]] = out
    if (out["status"], out["standard"]) != (g["status"], g["standard"]):
        comb[g["raw"]] = out
scen["COMBINED(O1-O4)"] = comb

# ---------------- báo cáo kịch bản ----------------
by_raw = {g["raw"]: g for g in G}
rows_sum, samples = [], []
rnd = random.Random(SEED)
for name, changes in scen.items():
    trans = Counter()
    for raw, nv in changes.items():
        g = by_raw[raw]
        if (g["status"], g["standard"]) != (nv["status"], nv["standard"]):
            trans[(g["status"], nv["status"])] += g["rows"]
    gain = sum(n for (a, b), n in trans.items() if b in STANDARDIZED and a not in STANDARDIZED)
    loss = sum(n for (a, b), n in trans.items() if a in STANDARDIZED and b not in STANDARDIZED)
    new_cov = BASE_STD + gain - loss
    rows_sum.append({"scenario": name, "rows_changed": sum(trans.values()), "rows_into_standardized": gain,
                     "rows_out_of_standardized": loss, "coverage_after_pct": round(new_cov / TOTAL * 100, 4),
                     "coverage_delta_pp": round((new_cov - BASE_STD) / TOTAL * 100, 4),
                     "transitions": "; ".join(f"{a}->{b}: {n}" for (a, b), n in trans.most_common())})
    keys = [raw for raw in changes if (by_raw[raw]["status"], by_raw[raw]["standard"]) != (changes[raw]["status"], changes[raw]["standard"])]
    n = 20 if name in ("O1", "COMBINED(O1-O4)") else 10
    for raw in rnd.sample(sorted(keys), min(n, len(keys))):
        g, nv = by_raw[raw], changes[raw]
        samples.append([name, esc(raw), g["rows"], f"{g['status']}/{g['standard']}", f"{nv['status']}/{nv['standard']}", nv.get("rule")])
    for (a, b), cnt in trans.items():
        pass
hdr = list(rows_sum[0].keys())
write_csv("B_scenarios_summary.csv", hdr, [[r[h] for h in hdr] for r in rows_sum])
write_csv("B_samples.csv", ["scenario", "origin_raw", "rows", "old(status/standard)", "new(status/standard)", "rule"], samples)
summary["scenarios"] = rows_sum
write_csv("B_O1_assigned_country_different_from_old.csv", ["origin_raw", "rows", "old_standard", "old_candidates", "o1_standard"], o1_diff)
summary["O1_different_country_count"] = len(o1_diff)
summary["O1_reach_breakdown"] = {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in sorted(o1_reason.items(), key=lambda x: -x[1])}
write_csv("B_O1_multiple_potential_examples.csv", ["origin_raw", "rows", "candidates", "o1_standard"], o1b_ex)

# O3 phân tách
o3_rows = Counter()
for raw, nv in o3.items():
    o3_rows[nv["standard"]] += by_raw[raw]["rows"]
summary["O3"] = dict(o3_rows)

# O4: monaco mẫu
mon = con.execute("select origin_raw, origin_status, count(*) from s where lower(origin_raw) like '%monaco%' group by 1,2 order by 3 desc, 1 limit 5").fetchall()
write_csv("B_O4_monaco_samples5.csv", ["origin_raw", "origin_status", "rows"], [[esc(r[0]), r[1], r[2]] for r in mon])

# ---------------- còn lại: structure sau O1–O4 ----------------
KEEP = set(O.ORIGIN_RULES["context"]["origin_labels"] + O.ORIGIN_RULES["context"]["review_terms"] +
           O.ORIGIN_RULES["context"]["organization_markers"] + O.ORIGIN_RULES["context"]["list_connectors"])
KEEP_RX = re.compile("|".join(re.escape(k) for k in sorted(KEEP, key=lambda x: -len(x))))


def signature(raw, matches):
    text, _ = O._normalized_with_offsets(raw)
    out, pos = [], 0
    for m in sorted(matches, key=lambda m: m["normalized_start"]):
        out.append(("T", text[pos:m["normalized_start"]]))
        out.append(("C", None))
        pos = m["normalized_end"]
    out.append(("T", text[pos:]))
    parts = []
    for kind, t in out:
        if kind == "C":
            parts.append("<C>")
            continue
        t = re.sub(r"\d+", "9", t)
        pieces, idx = [], 0
        for k in KEEP_RX.finditer(t):
            pieces.append(("w", t[idx:k.start()]))
            pieces.append(("k", k.group()))
            idx = k.end()
        pieces.append(("w", t[idx:]))
        for kk, tt in pieces:
            if kk == "k":
                parts.append(f" {tt} ")
            else:
                tt = re.sub(r"[^\W\d_]+", "w", tt)
                parts.append(re.sub(r"(?:w\s*)+", "w+", tt))
    sig = re.sub(r"\s+", " ", "".join(parts)).strip()
    return sig[:80]


sig_rows, sig_samples = Counter(), defaultdict(Counter)
remain_total = 0
remain_cat = Counter()
for g in G:
    v = final_view[g["raw"]]
    if v["status"] == "needs_review" and reason_category(v["reason"]) == "structure":
        remain_total += g["rows"]
        sg = signature(g["raw"], v["matches"])
        sig_rows[sg] += g["rows"]
        sig_samples[sg][g["raw"]] += g["rows"]
write_csv("B_remaining_structure_top10_signatures.csv", ["signature(<C>=nước, w=từ lạ, 9=số)", "rows", "sample1", "sample2", "sample3"],
          [[s_, n] + [esc(x) for x, _ in sig_samples[s_].most_common(3)] + [""] * (3 - len(sig_samples[s_].most_common(3))) for s_, n in sig_rows.most_common(10)])
write_csv("B_remaining_structure_top40_signatures.csv", ["signature", "rows"], sig_rows.most_common(40))
final_status = Counter()
for g in G:
    final_status[(final_view[g["raw"]]["status"], reason_category(final_view[g["raw"]]["reason"]) if final_view[g["raw"]]["status"] == "needs_review" and "reason" in final_view[g["raw"]] else None)] += g["rows"]
summary["remaining_structure"] = {"rows_before": sum(g["rows"] for g in G if g["status"] == "needs_review" and g["cat"] == "structure"),
                                  "rows_after_combined": remain_total, "distinct_signatures": len(sig_rows),
                                  "top10_signature_rows": sum(n for _, n in sig_rows.most_common(10))}
FORMS = [
    ("g7_g20_tag", lambda t, r: re.search(r"(?<!\w)g\s?(7|20)(?!\w)", t)),
    ("product_or_model_code_present", lambda t, r: re.search(r"(?<!\w)(?=[^\s]*\d)[^\s,;/|()]{3,}", t)),
    ("foreign_org_marker", lambda t, r: re.search(r"(?<!\w)(gmbh|inc|ltd|co|limited|corp|corporation|llc|spa|ag|kg|s\.?a|b\.?v)(?!\w)", t)),
    ("vietnamese_org_name", lambda t, r: re.search(r"công ty|tnhh|cổ phần|tổng công ty", t)),
    ("parenthesis", lambda t, r: "(" in t),
    ("multi_line", lambda t, r: ("\n" in r or "\r" in r)),
]
form_rows, form_flag_rows, form_samples = Counter(), Counter(), defaultdict(Counter)
for g in G:
    v = final_view[g["raw"]]
    if v["status"] == "needs_review" and reason_category(v["reason"]) == "structure":
        t = O._normalized_with_offsets(g["raw"])[0]
        flags = [name for name, fn in FORMS if fn(t, g["raw"])]
        for f_ in flags:
            form_flag_rows[f_] += g["rows"]
        primary = flags[0] if flags else ("short_other(<=40 ký tự)" if len(t) <= 40 else "long_other")
        form_rows[primary] += g["rows"]
        form_samples[primary][g["raw"]] += g["rows"]
write_csv("B_remaining_structure_forms.csv", ["primary_form(ưu tiên theo thứ tự)", "rows", "pct_of_remaining", "sample1", "sample2", "sample3"],
          [[k, n, round(n / remain_total * 100, 2)] + [esc(x)[:160] for x, _ in form_samples[k].most_common(3)] + [""] * (3 - len(form_samples[k].most_common(3)))
           for k, n in form_rows.most_common()])
write_csv("B_remaining_structure_form_flags_nonexclusive.csv", ["flag", "rows"], form_flag_rows.most_common())
summary["remaining_structure_forms"] = dict(form_rows)
remain_rt = sum(g["rows"] for g in G if final_view[g["raw"]]["status"] == "needs_review" and reason_category(final_view[g["raw"]].get("reason")) == "review_terms")
summary["remaining_review_terms_rows_after_combined"] = remain_rt

# khôi phục config gốc trong tiến trình
O.RULES_PATH = CFG_PATH
O.load_rules()
(OUT / "B_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print(json.dumps({k: summary[k] for k in ("baseline_check", "O1_different_country_count", "O3", "remaining_structure", "remaining_review_terms_rows_after_combined")}, ensure_ascii=False, indent=1))
for r in rows_sum:
    print(r["scenario"], r["rows_changed"], r["coverage_after_pct"], r["transitions"][:200])
print("done")
