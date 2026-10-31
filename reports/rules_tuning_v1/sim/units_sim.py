"""Phần A — mô phỏng CHỈ ĐỌC thay đổi quy tắc đơn vị (U1–U7).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/rules_tuning_v1/sim/units_sim.py
Đọc Silver run 26/10 và config/units_rules.json (chỉ đọc). Thay đổi quy tắc chỉ áp lên BẢN SAO
trong bộ nhớ (vá biến toàn cục của module units trong tiến trình này); không ghi config/code/dữ liệu.
Ghi: reports/rules_tuning_v1/sim/A_*.csv, A_summary.json.

Thiết kế:
- Mô phỏng chạy lại đúng units.normalize_unit_fields cho từng giá trị `unit` (đã clean) khác nhau,
  rồi hậu xử lý U1 (packaging parsed -> unit_standard = package, coi là đã chuẩn hóa, 'đơn vị so sánh').
- Kiểm tra nền: kết quả mô phỏng không thay đổi phải trùng cột Silver (unit_status, unit_standard,
  packaging_status) trên mọi giá trị; số lệch ghi trong A_summary.json.
- identified (mô phỏng) = manufacturer_status accepted + model_status present + đơn vị đã chuẩn hóa.
- comparison_key trước = (manufacturer_key, model_match_key, unit_standard) hiện tại;
  sau = (manufacturer_key, model_match_key, đơn vị so sánh mới).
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
import statistics
from collections import defaultdict
from pathlib import Path

import duckdb
import pandas as pd

import sys
ROOT = project_root()
sys.path.insert(0, str(ROOT / "src"))
from equipment_normalization import units as U  # noqa: E402

OUT = ROOT / "reports" / "rules_tuning_v1" / "sim"
SEED = 20261026
random.seed(SEED)

con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(ROOT).as_posix()}/data/silver/equipments/**/*.parquet')")
TOTAL = con.execute("select count(*) from s").fetchone()[0]
U.load_rules()
BASE = {
    "aliases": dict(U.UNIT_ALIASES), "review": set(U.REVIEW_UNITS), "invalid": set(U.INVALID_UNITS),
    "accepted": set(U.ACCEPTED_UNITS), "pattern": U.PROFILE_RULES["packaging_pattern"],
    "u1": False, "content_map": {"tests": "test"},
}
BASE_PATTERN_TEXT = BASE["pattern"]


def write_csv(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {name}: {len(rows)} dòng")


# ---------- dữ liệu nguồn ----------
units_df = con.execute("""select unit, min(unit_raw) unit_raw, first(unit_status) unit_status,
        first(unit_standard) unit_standard, first(packaging_status) packaging_status, count(*) rows
        from s where unit is not null group by unit""").df()
nulls = con.execute("select count(*) from s where unit is null").fetchone()[0]
groups_df = con.execute("""select unit, manufacturer_key mk, model_match_key mm, count(*) rows
        from s where manufacturer_status='accepted' and model_status='present' and unit is not null
        group by 1,2,3""").df()
unit_rows = dict(zip(units_df["unit"], units_df["rows"]))
print("distinct units", len(units_df), "| null unit rows", nulls, "| groups", len(groups_df))

# ---------- engine mô phỏng ----------
EXTRA_PACKAGES = ["bộ", "bình", "thùng"]
EXTRA_CONTENT = ["g", "l", "viên", "đĩa", "gam", "chiếc", "kg", "lọ", "miếng"]
EXTENDED_PATTERN = (
    r"(?P<package>chai|lọ|can|hộp|túi|gói|" + "|".join(EXTRA_PACKAGES) + r")"
    r"(?:\s*/\s*|\s*(?P<paren>\()\s*|\s+)(?P<amount>[1-9][0-9]*)\s*"
    r"(?P<content_unit>ml|lít|tests?|cái|đôi|" + "|".join(EXTRA_CONTENT) + r")(?(paren)\s*\))"
)


def apply_cfg(cfg):
    U.UNIT_ALIASES = cfg["aliases"]
    U.REVIEW_UNITS = cfg["review"]
    U.INVALID_UNITS = cfg["invalid"]
    U.ACCEPTED_UNITS = cfg["accepted"]
    U.PACKAGING_PATTERN = re.compile(cfg["pattern"])


def run_engine(cfg):
    """Trả dict unit -> (status, std, packaging_status, cmp_unit, normalized, pk_text)."""
    apply_cfg(cfg)
    out = {}
    for unit in units_df["unit"]:
        res = U.normalize_unit_fields(unit)
        status, std = res["unit_status"], res["unit_standard"]
        pstatus = res["packaging_status"]
        cmp_unit, pk_text = std, None
        if pstatus == "parsed":
            content = cfg["content_map"].get(res["package_content_unit"], res["package_content_unit"])
            pk_text = f"{res['package_unit']} {res['package_content_amount']} {content}"
            if cfg["u1"]:
                std, status, cmp_unit = res["package_unit"], "package_parsed", pk_text
        normalized = status in ("accepted", "mapped", "package_parsed")
        out[unit] = (status, std, pstatus, cmp_unit, normalized, pk_text)
    return out


def make_cfgs():
    cfgs = {"baseline": copy.deepcopy(BASE)}
    c = copy.deepcopy(BASE)  # U1
    for k in ("hộp/100 tests", "hộp (100 test)"):
        c["aliases"].pop(k)
    c["u1"] = True
    cfgs["U1"] = c
    c = copy.deepcopy(BASE)  # U2 riêng: chỉ mở rộng pattern
    c["pattern"] = EXTENDED_PATTERN
    c["content_map"] = {"tests": "test", "l": "lít", "gam": "g"}
    cfgs["U2"] = c
    c = copy.deepcopy(cfgs["U1"])  # U1+U2
    c["pattern"] = EXTENDED_PATTERN
    c["content_map"] = {"tests": "test", "l": "lít", "gam": "g"}
    cfgs["U1+U2"] = c
    c = copy.deepcopy(BASE)  # U3: alias + gỡ khỏi review (review chạy trước alias)
    c["aliases"].update({"cai": "cái", "vĩ": "vỉ"})
    c["review"] -= {"cai", "vĩ"}
    cfgs["U3"] = c
    c = copy.deepcopy(BASE)  # U4
    c["accepted"] |= {"con", "lá", "hàm", "răng"}
    c["review"] -= {"con", "lá", "hàm", "răng"}
    cfgs["U4"] = c
    c = copy.deepcopy(BASE)  # U5
    c["aliases"]["chiếc"] = "cái"
    c["accepted"].discard("chiếc")
    c["content_map"] = {"tests": "test", "chiếc": "cái"}
    cfgs["U5"] = c
    for a, b in (("đôi", "cặp"), ("tập", "xấp"), ("tập", "tệp"), ("xấp", "tệp"), ("cuộn", "khoanh"), ("tờ", "tấm")):
        c = copy.deepcopy(BASE)
        c["aliases"][b] = a
        c["accepted"].discard(b)
        cfgs[f"U6:{a}~{b}"] = c
    # tổng hợp U1+U2+U3+U5 (không gồm U4, U6)
    c = copy.deepcopy(cfgs["U1+U2"])
    c["aliases"].update({"cai": "cái", "vĩ": "vỉ", "chiếc": "cái"})
    c["review"] -= {"cai", "vĩ"}
    c["accepted"].discard("chiếc")
    c["content_map"] = {"tests": "test", "l": "lít", "gam": "g", "chiếc": "cái"}
    cfgs["COMBINED(U1+U2+U3+U5)"] = c
    return cfgs


def evaluate(name, sim, base_sim):
    status_changed = pack_changed = 0
    changed_units = []
    for unit, (st, std, ps, cu, norm, _) in sim.items():
        b = base_sim[unit]
        if st != b[0] or std != b[1]:
            status_changed += unit_rows[unit]
            changed_units.append(unit)
        if ps != b[2]:
            pack_changed += unit_rows[unit]
    g = groups_df
    new_norm = g["unit"].map(lambda x: sim[x][4])
    old_norm = g["unit"].map(lambda x: base_sim[x][4])
    new_cmp = g["unit"].map(lambda x: sim[x][3])
    old_std = g["unit"].map(lambda x: base_sim[x][1])
    identified_new = int(g.loc[new_norm, "rows"].sum())
    identified_old = int(g.loc[old_norm, "rows"].sum())
    up = int(g.loc[new_norm & ~old_norm, "rows"].sum())
    down = int(g.loc[~new_norm & old_norm, "rows"].sum())
    keys_before = g.loc[old_norm].assign(cu=old_std[old_norm]).groupby(["mk", "mm", "cu"]).ngroups
    keys_after = g.loc[new_norm].assign(cu=new_cmp[new_norm]).groupby(["mk", "mm", "cu"]).ngroups
    return {
        "scenario": name, "rows_unit_status_or_standard_changed": status_changed,
        "rows_packaging_status_changed": pack_changed,
        "rows_up_to_identified": up, "rows_down_from_identified": down,
        "identified_before": identified_old, "identified_after": identified_new,
        "identified_after_pct": round(identified_new / TOTAL * 100, 4),
        "comparison_key_before": keys_before, "comparison_key_after": keys_after,
        "comparison_key_delta": keys_after - keys_before,
    }, changed_units


def sample_changed(name, sim, base_sim, changed_units, n=10):
    rnd = random.Random(SEED)
    picks = rnd.sample(changed_units, min(n, len(changed_units)))
    rows = []
    for unit in picks:
        raw = units_df.loc[units_df["unit"] == unit, "unit_raw"].iloc[0]
        b, a = base_sim[unit], sim[unit]
        rows.append([name, raw.replace("\r", "\\r").replace("\n", "\\n"), unit_rows[unit],
                     f"{b[0]}/{b[1]}", f"{a[0]}/{a[1]}", a[3]])
    return rows


summary = {"total_rows": TOTAL, "seed": SEED, "null_unit_rows": nulls}
cfgs = make_cfgs()
sims = {k: run_engine(v) for k, v in cfgs.items()}
base_sim = sims["baseline"]

# kiểm tra nền
mism = 0
for _, r in units_df.iterrows():
    b = base_sim[r["unit"]]
    if (b[0], b[1], b[2]) != (r["unit_status"], r["unit_standard"] if r["unit_standard"] is not None and r["unit_standard"] == r["unit_standard"] else None, r["packaging_status"]):
        mism += int(r["rows"])
summary["baseline_check"] = {"rows_mismatch_vs_silver": mism,
                              "identified_from_sim": int(groups_df.loc[groups_df["unit"].map(lambda x: base_sim[x][4]), "rows"].sum())}
print("baseline check", summary["baseline_check"])

# đo nền U1: identified mà packaging parsed
summary["U1_measure"] = {
    "identified_rows_with_packaging_parsed": con.execute(
        "select count(*) from s where identity_tier='identified' and packaging_status='parsed'").fetchone()[0],
    "identified_rows_unit_raw_has_digit": con.execute(
        "select count(*) from s where identity_tier='identified' and regexp_matches(unit,'\\d')").fetchone()[0],
    "identified_by_unit_standard_when_parsed": con.execute(
        "select unit_standard, count(*) from s where identity_tier='identified' and packaging_status='parsed' group by 1").fetchall(),
    "unmapped_but_packaging_parsed_rows": con.execute(
        "select count(*) from s where unit_status='unmapped' and packaging_status='parsed'").fetchone()[0],
    "unmapped_but_parsed_rescuable_identity": con.execute(
        "select count(*) from s where unit_status='unmapped' and packaging_status='parsed' and manufacturer_status='accepted' and model_status='present'").fetchone()[0],
    "unmapped_but_parsed_top": con.execute(
        "select unit, count(*) from s where unit_status='unmapped' and packaging_status='parsed' group by 1 order by 2 desc limit 15").fetchall(),
    "alias_rows_currently": con.execute(
        "select unit, count(*), count(*) filter (where identity_tier='identified') from s where unit in ('hộp/100 tests','hộp (100 test)') group by 1").fetchall(),
}
print(json.dumps(summary["U1_measure"], ensure_ascii=False, default=str)[:600])

# bảng chung
result_rows, samples = [], []
for name in cfgs:
    if name == "baseline":
        continue
    m, ch = evaluate(name, sims[name], base_sim)
    m["changed_distinct_units"] = len(ch)
    result_rows.append(m)
    samples += sample_changed(name, sims[name], base_sim, ch)
    print(name, {k: m[k] for k in ("rows_unit_status_or_standard_changed", "rows_up_to_identified", "identified_after", "comparison_key_after")})
hdr = list(result_rows[0].keys())
write_csv("A_scenarios_summary.csv", hdr, [[r[h] for h in hdr] for r in result_rows])
write_csv("A_scenarios_samples_10each.csv",
          ["scenario", "unit_raw", "rows", "old(status/standard)", "new(status/standard)", "new_comparison_unit"], samples)
summary["scenarios"] = result_rows

# ---- danh sách loại đã thêm ở U2 + bằng chứng đếm ----
rx = re.compile(r"^(?P<pk>[^\d()/]+?)\s*(?:/\s*|\(\s*|\s)\s*(?P<amt>[1-9]\d*)\s*(?P<cu>[^\d()/\s][^\d()/]*?)\s*\)?$")
pk_c, cu_c = defaultdict(int), defaultdict(int)
for u_, n in units_df.loc[(units_df["unit_status"] == "unmapped") & units_df["unit"].str.contains(r"\d") &
                         (units_df["packaging_status"] != "parsed"), ["unit", "rows"]].itertuples(index=False):
    mm = rx.match(u_.strip())
    if mm:
        pk_c[mm["pk"].strip()] += n
        cu_c[mm["cu"].strip()] += n
write_csv("A_U2_candidate_packages_and_contents.csv", ["kind", "value", "rows(unmapped, dạng package+số+content, chưa parsed)", "added_in_U2"],
          [["package", k, v, k in EXTRA_PACKAGES] for k, v in sorted(pk_c.items(), key=lambda x: -x[1]) if v >= 30] +
          [["content_unit", k, v, k in EXTRA_CONTENT] for k, v in sorted(cu_c.items(), key=lambda x: -x[1]) if v >= 30])
summary["U2_added"] = {
    "packages": {k: pk_c[k] for k in EXTRA_PACKAGES}, "content_units": {k: cu_c[k] for k in EXTRA_CONTENT},
    "content_normalization": {"tests": "test", "l": "lít", "gam": "g", "chiếc": "cái (chỉ khi có U5)"},
    "pattern": EXTENDED_PATTERN, "paren_support": "package + '(' amount content ')'",
    "rows_newly_parsed_U2_alone": next(r["rows_packaging_status_changed"] for r in result_rows if r["scenario"] == "U2"),
    "excluded_because_below_50": {k: v for k, v in pk_c.items() if 30 <= v < 50 and k not in EXTRA_PACKAGES},
    "excluded_content_below_50": {k: v for k, v in cu_c.items() if 30 <= v < 50 and k not in EXTRA_CONTENT},
}

# ---- U4: 5 tên thiết bị mỗi giá trị ----
u4 = []
for unit in ("con", "lá", "hàm", "răng"):
    names = con.execute("select equipment_name, count(*) c from s where unit=? group by 1 order by 2 desc, 1 limit 5", [unit]).fetchall()
    rows = unit_rows.get(unit, 0)
    for n, c in names:
        u4.append([unit, rows, n, c])
write_csv("A_U4_equipment_names_5each.csv", ["unit", "unit_rows", "equipment_name", "name_rows"], u4)

# ---- U5: key bị gộp + kr ----
def kr_keys(sim, label):
    g = groups_df[groups_df["mm"] == "kr"]
    out = defaultdict(int)
    for r in g.itertuples(index=False):
        st = sim[r.unit]
        if st[4]:
            out[f"{r.mk}|kr|{st[3]}"] += r.rows
    return [[label, k, v] for k, v in sorted(out.items(), key=lambda x: -x[1])]


kr = kr_keys(base_sim, "baseline") + kr_keys(sims["U5"], "U5") + kr_keys(sims["COMBINED(U1+U2+U3+U5)"], "COMBINED")
write_csv("A_kr_comparison_keys.csv", ["scenario", "comparison_key", "rows"], kr)
chiec = con.execute("""select count(*) from s where unit='chiếc'""").fetchone()[0]
summary["U5"] = {"rows_unit_chiec": chiec,
                 "keys_merged": next(r["comparison_key_before"] - r["comparison_key_after"] for r in result_rows if r["scenario"] == "U5"),
                 "kr_key_counts": {l: sum(1 for x in kr if x[0] == l) for l in ("baseline", "U5", "COMBINED")}}

# ---- U6/U7: đo theo cặp ----
con.execute("""create temp table g as select manufacturer_key mk, model_match_key mm, unit_standard u,
        median(cast(unit_price as double)) p, count(*) n
        from s where identity_tier='identified' and unit_price>0 group by 1,2,3""")
con.execute("""create temp table ga as select manufacturer_key mk, model_match_key mm, unit_standard u, count(*) n
        from s where identity_tier='identified' group by 1,2,3""")


def pair_stats(a, b):
    pa = con.execute("select count(*) from ga x join ga y on x.mk=y.mk and x.mm=y.mm where x.u=? and y.u=?", [a, b]).fetchone()[0]
    ratios = [r[0] for r in con.execute("select x.p/y.p from g x join g y on x.mk=y.mk and x.mm=y.mm where x.u=? and y.u=?", [a, b]).fetchall()]
    ra = con.execute("select count(*), count(*) filter (where identity_tier='identified') from s where unit_standard=?", [a]).fetchone()
    rb = con.execute("select count(*), count(*) filter (where identity_tier='identified') from s where unit_standard=?", [b]).fetchone()
    q = statistics.quantiles(ratios, n=4) if len(ratios) >= 2 else [None, None, None]
    return {
        "unit_A": a, "unit_B": b, "rows_A": ra[0], "rows_B": rb[0], "identified_rows_A": ra[1], "identified_rows_B": rb[1],
        "groups_with_both(identified)": pa, "groups_with_both_and_price": len(ratios),
        "median_ratio_A/B": round(statistics.median(ratios), 4) if ratios else None,
        "q25": round(q[0], 4) if q[0] is not None else None, "q75": round(q[2], 4) if q[2] is not None else None,
    }


u6_rows, u6_names = [], []
pairs6 = [("đôi", "cặp"), ("tập", "xấp"), ("tập", "tệp"), ("xấp", "tệp"), ("cuộn", "khoanh"), ("tờ", "tấm")]
for a, b in pairs6:
    st = pair_stats(a, b)
    m = next(r for r in result_rows if r["scenario"] == f"U6:{a}~{b}")
    st.update({"rows_up_to_identified": m["rows_up_to_identified"], "comparison_key_before": m["comparison_key_before"],
               "comparison_key_after": m["comparison_key_after"], "keys_merged": m["comparison_key_before"] - m["comparison_key_after"],
               "rows_status_changed(alias B->A)": m["rows_unit_status_or_standard_changed"]})
    u6_rows.append(st)
    for unit in (a, b):
        for n, c in con.execute("select equipment_name, count(*) from s where unit=? group by 1 order by 2 desc, 1 limit 5", [unit]).fetchall():
            u6_names.append([f"{a}~{b}", unit, n, c])
hdr = list(u6_rows[0].keys())
write_csv("A_U6_pairs.csv", hdr, [[r[h] for h in hdr] for r in u6_rows])
write_csv("A_U6_equipment_names_5each.csv", ["pair", "unit", "equipment_name", "rows"], u6_names)
summary["U6"] = u6_rows

u7_rows = [pair_stats("ml", "lít"), pair_stats("g", "kg")]
hdr = list(u7_rows[0].keys())
write_csv("A_U7_pairs_measure_only.csv", hdr, [[r[h] for h in hdr] for r in u7_rows])
lieps = con.execute("select equipment_name, count(*) from s where unit='liếp' group by 1 order by 2 desc, 1 limit 10").fetchall()
write_csv("A_U7_lieps_names10.csv", ["equipment_name", "rows"], [list(r) for r in lieps])
summary["U7"] = {"pairs": u7_rows, "liep_rows": unit_rows.get("liếp", 0)}

(OUT / "A_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print("done")
