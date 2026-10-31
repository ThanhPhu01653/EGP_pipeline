"""Phần C (giá nghi nhập thành tiền) và Phần D (số lưu hành soLuuHanh) — khảo sát CHỈ ĐỌC.

Chạy: cd /project && .venv-docker/bin/python reports/survey_price_reg/survey_price_reg.py
Đọc Silver run 26/10 (cột quantity, unit_price, comparison_key, identity_tier, registration_number_raw,
equipment_name, manufacturer_key, published_date). Ghi: reports/survey_price_reg/C_*.csv, D_*.csv, summary.json.
Mỗi phần chạy độc lập: lỗi ở phần này không chặn phần kia.

Phương pháp C (đúng đặc tả):
- Quần thể P = identity_tier='identified', quantity > 1, unit_price > 0.
- Nhóm = comparison_key có >= 3 dòng trong P; trung vị giá nhóm m (trên P); r = unit_price / m.
- suspected_total: |r / quantity - 1| <= thr (mặc định 0,1); price_outlier: r >= 10 và không phải suspected_total.
- Biến thể độ bền (chỉ để so sánh): trung vị tính trên mọi quantity (>= 1) của comparison_key identified, giá > 0.
Phương pháp D: soLuuHanh = cột registration_number_raw (chuỗi gốc). Thống kê D1–D2 trên giá trị gốc đã trim;
D3–D4 nhóm theo giá trị chuẩn hóa nhẹ (trim, gộp khoảng trắng, chữ hoa) để bớt khác biệt vặt.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv
import json
import traceback
from pathlib import Path

import duckdb
import pandas as pd

ROOT = project_root()
OUT = ROOT / "reports" / "survey_price_reg"
SEED = 20261026
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(ROOT).as_posix()}/data/silver/equipments/**/*.parquet')")
TOTAL = con.execute("select count(*) from s").fetchone()[0]
summary = {"total_rows": TOTAL, "seed": SEED}


def write_csv(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {name}: {len(rows)} dòng")


def esc(x):
    return x.replace("\r", "\\r").replace("\n", "\\n") if isinstance(x, str) else x


# ======================= PHẦN C =======================
def part_c():
    con.execute("""create temp table p as
        select comparison_key ck, equipment_name name, cast(quantity as double) q, cast(unit_price as double) price,
               manufacturer_key mk, source_chunk
        from s where identity_tier='identified' and quantity > 1 and unit_price > 0""")
    P = con.execute("select count(*) from p").fetchone()[0]
    con.execute("""create temp table gm as select ck, median(price) m, count(*) n from p group by ck having count(*) >= 3""")
    con.execute("""create temp table ev as select p.*, gm.m, gm.n, p.price/gm.m r from p join gm using (ck)""")
    E = con.execute("select count(*) from ev").fetchone()[0]
    # biến thể: trung vị trên mọi quantity
    con.execute("""create temp table gm2 as select comparison_key ck, median(cast(unit_price as double)) m, count(*) n
        from s where identity_tier='identified' and unit_price > 0 group by 1 having count(*) >= 3""")
    con.execute("""create temp table ev2 as select p.*, gm2.m, p.price/gm2.m r from p join gm2 using (ck)""")
    E2 = con.execute("select count(*) from ev2").fetchone()[0]

    def counts(tbl, thr):
        susp = con.execute(f"select count(*) from {tbl} where abs(r/q - 1) <= {thr}").fetchone()[0]
        outl = con.execute(f"select count(*) from {tbl} where r >= 10 and not (abs(r/q - 1) <= {thr})").fetchone()[0]
        return susp, outl

    susp, outl = counts("ev", 0.1)
    sens = []
    for thr in (0.05, 0.1, 0.2):
        a, b = counts("ev", thr)
        a2, b2 = counts("ev2", thr)
        sens.append([thr, a, round(a / E * 100, 4), b, round(b / E * 100, 4), a2, round(a2 / E2 * 100, 4), b2])
    write_csv("C_sensitivity.csv", ["threshold", "suspected_total(P, median trên P)", "pct_of_evaluated", "price_outlier",
                                    "pct_of_evaluated", "suspected_total(variant: median mọi quantity)", "pct_of_evaluated_variant",
                                    "price_outlier(variant)"], sens)
    # nhãn
    df = con.execute("""select ck, name, q, price, m, n, r, abs(r/q - 1) <= 0.1 as susp, (r >= 10 and not (abs(r/q - 1) <= 0.1)) as outl
                        from ev""").df()
    # phân bố theo quantity
    bins = [(2, 2), (3, 3), (4, 4), (5, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 10**12)]
    dist = []
    for lo, hi in bins:
        sub = df[(df.q >= lo) & (df.q <= hi)]
        label = f"{lo}" if lo == hi else (f"{lo}-{hi}" if hi < 10**12 else f">{lo - 1}")
        dist.append([label, len(sub), int(sub.susp.sum()), round(sub.susp.mean() * 100, 4) if len(sub) else None,
                     int(sub.outl.sum()), round(sub.outl.mean() * 100, 4) if len(sub) else None])
    write_csv("C_quantity_distribution.csv", ["quantity_bucket", "evaluated_rows", "suspected_total", "suspected_pct_in_bucket",
                                              "price_outlier", "outlier_pct_in_bucket"], dist)
    top_q = df[df.susp].q.value_counts().head(15)
    write_csv("C_suspected_total_top_quantities.csv", ["quantity", "rows"], [[float(k), int(v)] for k, v in top_q.items()])
    # mẫu
    ssub = df[df.susp].sample(n=min(20, int(df.susp.sum())), random_state=SEED)
    osub = df[df.outl].sample(n=min(10, int(df.outl.sum())), random_state=SEED)
    cols = ["comparison_key", "equipment_name", "quantity", "unit_price", "group_median", "group_rows", "r"]
    def fmt(sub):
        return [[esc(r.ck), esc(r.name), float(r.q), float(r.price), float(r.m), int(r.n), round(float(r.r), 3)] for r in sub.itertuples(index=False)]
    write_csv("C_sample_suspected_total_20.csv", cols, fmt(ssub))
    write_csv("C_sample_price_outlier_10.csv", cols, fmt(osub))
    summary["C"] = {
        "P_population(identified, qty>1, price>0)": P, "evaluated_rows(groups>=3 trong P)": E,
        "groups_ge3": con.execute("select count(*) from gm").fetchone()[0],
        "suspected_total": susp, "suspected_total_pct_of_evaluated": round(susp / E * 100, 4),
        "suspected_total_pct_of_P": round(susp / P * 100, 4),
        "price_outlier": outl, "price_outlier_pct_of_evaluated": round(outl / E * 100, 4),
        "evaluated_variant_rows": E2, "sensitivity": sens,
        "note": "r/quantity ≈ 1 có thể trùng ngẫu nhiên khi quantity nhỏ (xem C_quantity_distribution.csv); chưa có kiểm chứng với hồ sơ gốc.",
    }
    # ảnh hưởng: top 20 key nhiều dòng nhất (identified, giá > 0, mọi quantity)
    top = con.execute("""select comparison_key, count(*) n from s where identity_tier='identified' and unit_price > 0
                         group by 1 order by 2 desc, 1 limit 20""").fetchall()
    susp_keys = df[df.susp].groupby("ck").size().to_dict()
    impact = []
    suspect_set = con.execute("""select ck, name, q, price from ev where abs(r/q - 1) <= 0.1""").df()
    for ck, n in top:
        allp = con.execute("select cast(unit_price as double) as p from s where identity_tier='identified' and unit_price>0 and comparison_key=?", [ck]).df()["p"]
        sp = suspect_set[suspect_set.ck == ck]
        # loại đúng các dòng nghi (so khớp theo bội: trừ từng giá trị nghi khỏi danh sách giá của key)
        remaining = allp.tolist()
        qs = con.execute("select cast(quantity as double), cast(unit_price as double) from s where identity_tier='identified' and unit_price>0 and comparison_key=?", [ck]).fetchall()
        sset = set(zip(sp.q.tolist(), sp.price.tolist()))
        kept = [pr for qq, pr in qs if not (qq, pr) in sset]
        import statistics as st
        impact.append([esc(ck), n, len(qs) - len(kept), round(st.median(allp), 2), round(st.median(kept), 2) if kept else None,
                       round(st.mean(allp), 2), round(st.mean(kept), 2) if kept else None,
                       round((st.mean(kept) / st.mean(allp) - 1) * 100, 2) if kept else None])
    write_csv("C_impact_top20_keys.csv", ["comparison_key", "rows(identified, price>0)", "suspected_total_removed", "median_before",
                                          "median_after", "mean_before", "mean_after", "mean_change_pct"], impact)
    print(json.dumps(summary["C"], ensure_ascii=False, indent=1))


# ======================= PHẦN D =======================
def part_d():
    nonempty = "registration_number_raw is not null and trim(registration_number_raw) <> ''"
    # D1
    overall = con.execute(f"select count(*) filter (where {nonempty}), count(*) from s").fetchone()
    by_tier = con.execute(f"""select identity_tier, count(*), count(*) filter (where {nonempty}),
        round(count(*) filter (where {nonempty}) * 100.0 / count(*), 4) from s group by 1 order by 2 desc""").fetchall()
    by_month = con.execute(f"""select strftime(published_date, '%Y-%m') ym, count(*), count(*) filter (where {nonempty}),
        round(count(*) filter (where {nonempty}) * 100.0 / count(*), 4) from s group by 1 order by 1""").fetchall()
    write_csv("D1_nonempty_by_identity_tier.csv", ["identity_tier", "rows", "rows_nonempty", "pct_nonempty"], [list(r) for r in by_tier])
    write_csv("D1_nonempty_by_year_month.csv", ["year_month(published_date)", "rows", "rows_nonempty", "pct_nonempty"], [list(r) for r in by_month])
    # D2
    distinct_raw = con.execute(f"select count(distinct trim(registration_number_raw)) from s where {nonempty}").fetchone()[0]
    norm = "upper(regexp_replace(trim(registration_number_raw), '\\s+', ' ', 'g'))"
    distinct_norm = con.execute(f"select count(distinct {norm}) from s where {nonempty}").fetchone()[0]
    shapes = con.execute(f"""select regexp_replace(trim(registration_number_raw), '[0-9]', '9', 'g') shape, count(*) n,
        min(trim(registration_number_raw)) example from s where {nonempty} group by 1 order by 2 desc, 1 limit 30""").fetchall()
    n_shapes = con.execute(f"select count(distinct regexp_replace(trim(registration_number_raw), '[0-9]', '9', 'g')) from s where {nonempty}").fetchone()[0]
    write_csv("D2_format_shapes_top30.csv", ["shape(digit->9)", "rows", "example"], [[esc(a), b, esc(c)] for a, b, c in shapes])
    # D3
    con.execute(f"""create temp table reg as select {norm} reg, manufacturer_key mk, comparison_key ck, count(*) n
        from s where identity_tier='identified' and {nonempty} group by 1,2,3""")
    hist = con.execute("select nk, count(*) regs, sum(rows) rows from (select reg, count(distinct mk) nk, sum(n) rows from reg group by reg) group by nk order by nk").fetchall()
    write_csv("D3_manufacturer_keys_per_soLuuHanh_distribution.csv", ["distinct_manufacturer_keys", "soLuuHanh_values", "rows"], [list(r) for r in hist])
    top3 = con.execute("""select reg, count(distinct mk) nk, sum(n) rows,
        string_agg(mk || ' (' || n || ')', ' | ' order by n desc) keys from reg group by reg having count(distinct mk) >= 2
        order by nk desc, rows desc limit 20""").fetchall()
    write_csv("D3_soLuuHanh_with_2plus_manufacturer_keys_top20.csv", ["soLuuHanh(normalized)", "distinct_manufacturer_keys", "rows", "manufacturer_keys(rows)"],
              [[esc(a), b, c, esc(d[:600])] for a, b, c, d in top3])
    top3f = con.execute("""select reg, count(distinct mk) nk, sum(n) rows,
        string_agg(mk || ' (' || n || ')', ' | ' order by n desc) keys from reg
        where regexp_matches(reg, '[0-9]{5,}') group by reg having count(distinct mk) >= 2
        order by nk desc, rows desc limit 20""").fetchall()
    write_csv("D3_soLuuHanh_with_2plus_manufacturer_keys_top20_digits_only.csv",
              ["soLuuHanh(normalized, chứa >= 5 chữ số)", "distinct_manufacturer_keys", "rows", "manufacturer_keys(rows)"],
              [[esc(a), b, c, esc(d[:600])] for a, b, c, d in top3f])
    placeholder_n = con.execute("""select count(*), coalesce(sum(rows),0) from (select reg, sum(n) rows from reg
        where not regexp_matches(reg, '[0-9]{5,}') group by reg)""").fetchone()
    # D4
    hist4 = con.execute("select nr, count(*) keys, sum(rows) rows from (select ck, count(distinct reg) nr, sum(n) rows from reg group by ck) group by nr order by nr").fetchall()
    write_csv("D4_soLuuHanh_per_comparison_key_distribution.csv", ["distinct_soLuuHanh", "comparison_keys", "rows"], [list(r) for r in hist4])
    top4 = con.execute("""select ck, count(distinct reg) nr, sum(n) rows, string_agg(distinct reg, ' | ') regs from reg group by ck
        order by nr desc, rows desc limit 20""").fetchall()
    write_csv("D4_comparison_keys_with_most_soLuuHanh_top20.csv", ["comparison_key", "distinct_soLuuHanh", "rows", "soLuuHanh_examples"],
              [[esc(a), b, c, esc(d[:500])] for a, b, c, d in top4])
    ident_with = con.execute(f"select count(*) from s where identity_tier='identified' and {nonempty}").fetchone()[0]
    summary["D"] = {
        "rows_nonempty": overall[0], "pct_nonempty": round(overall[0] / overall[1] * 100, 4),
        "by_tier": [list(r) for r in by_tier], "distinct_raw_trim": distinct_raw, "distinct_normalized": distinct_norm,
        "distinct_shapes": n_shapes, "identified_rows_with_soLuuHanh": ident_with,
        "soLuuHanh_values_in_identified": con.execute("select count(distinct reg) from reg").fetchone()[0],
        "soLuuHanh_with_2plus_manufacturer_keys": con.execute("select count(*) from (select reg from reg group by reg having count(distinct mk)>=2)").fetchone()[0],
        "values_without_5plus_digits(placeholder-like)": list(placeholder_n),
        "soLuuHanh_with_2plus_keys_digits_only": con.execute("select count(*) from (select reg from reg where regexp_matches(reg, '[0-9]{5,}') group by reg having count(distinct mk)>=2)").fetchone()[0],
        "comparison_keys_with_soLuuHanh": con.execute("select count(distinct ck) from reg").fetchone()[0],
        "comparison_keys_with_2plus_soLuuHanh": con.execute("select count(*) from (select ck from reg group by ck having count(distinct reg)>=2)").fetchone()[0],
        "hist_manufacturer_keys_per_soLuuHanh": [list(r) for r in hist[:8]],
        "hist_soLuuHanh_per_comparison_key": [list(r) for r in hist4[:8]],
    }
    print(json.dumps(summary["D"], ensure_ascii=False, indent=1, default=str))


for name, fn in (("C", part_c), ("D", part_d)):
    try:
        fn()
    except Exception:
        summary[f"{name}_error"] = traceback.format_exc()
        print(f"PHẦN {name} LỖI:\n{traceback.format_exc()}")
(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print("done")
