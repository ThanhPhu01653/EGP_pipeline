"""Đánh giá loại hàng v7 (task ngày 06/12) trên Silver HIỆN HÀNH (bảng data/work_loai_hang_0612.duckdb, dựng bằng v7_build_work.py).
Mốc so sánh = v6 đo lại trên CÙNG Silver, cùng tiêu chí v2–v6: "họ + trục, mọi đơn vị gốc", tỷ lệ theo dòng identified.
Các bước (mỗi bước dựng catalog từ cấu hình v6 trong git rồi áp nhóm sửa của v7_apply_config.py):
  A v6 | B v6 + lỗi mẫu (GA, 'máu', khớp cụm dài nhất) | C v6 + luật 2 | D v7 trước luật 1 (= config hiện hành, assert) | E v7 = D + luật 1 (lệch giá)
Dừng nếu tổng giảm quá 3 điểm. Ghi: v7_metrics.json, v7_lech_gia.csv, v7_lech_gia_theo_loai_hang.csv, v7_lech_gia_sample.csv, sample_to_review_v7.csv, v7_doi_so_voi_v6.csv, v7_kiem_mau_cu.csv, v7_q5_truoc_sau.txt.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_evaluate.py   (log: logs/v7_evaluate.log)"""
import collections
import contextlib
import json
import random
import shutil
import statistics
from pathlib import Path

import duckdb

import gold_load as g
import loai_hang_gia as G
import v7_apply_config as AC
from v7_common import *

RATIO = g.PRICE_OUTLIER_RATIO
METHOD = g.LOAI_HANG_GIA_METHOD


@contextlib.contextmanager
def features(**kw):
    old = dict(L.FEATURES)
    L.FEATURES.update(kw)
    try:
        yield
    finally:
        L.FEATURES.clear()
        L.FEATURES.update(old)


def build_cat(groups):
    d = git_config_dir("38ad878")            # cấu hình v6 trong git (commit cuối trước v7)
    AC.apply(d, groups)
    cat = catalog_from(d)
    shutil.rmtree(d, ignore_errors=True)
    return cat


def run(cat, prods, khop):
    with features(khop_dai_nhat=khop):
        return classify_all(cat, prods)


con = connect()
prods = products(con)
TOT = sum(r[4] for r in prods.values())
print(f"Silver hiện hành: {len(prods):,} sản phẩm identified, {TOT:,} dòng identified", flush=True)

resA = run(build_cat(()), prods, False)
resB = run(build_cat(("mau",)), prods, True)
resC = run(build_cat(("luat2",)), prods, False)
resD = run(build_cat(("luat2", "mau")), prods, True)
resK = run(build_cat(()), prods, True)                  # chỉ bật khớp cụm dài nhất (không GA): đo riêng cơ chế
with features(khop_dai_nhat=True):
    resD2 = classify_all(L.default_catalog(ROOT), prods)  # cấu hình hiện hành trong /project/config
assert all(resD[k].ma_loai_hang == resD2[k].ma_loai_hang for k in prods), "config hiện hành khác v6 + v7_apply_config"
print("config hiện hành = v6 + v7_apply_config (assert đạt)", flush=True)


def codes(res):
    return {k: v.ma_loai_hang for k, v in res.items() if v.ma_loai_hang}


def lech(res, method=METHOD):
    return G.detect(con, codes(res), "select comparison_key, base_unit, gia from clean", RATIO, method)


def cov(res, drop=()):
    drop = set(drop)
    keys = [k for k, v in res.items() if v.ma_loai_hang and k not in drop]
    rows = sum(prods[k][4] for k in keys)
    return len(keys), rows, 100 * rows / TOT, len({res[k].ma_loai_hang for k in keys})


mmA, mmC = lech(resA), lech(resC)
mmD = lech(resD)
mmD_prod = lech(resD, "product")
dropE = {m.comparison_key for m in mmD}
steps = {"A_v6": cov(resA), "B_v6+loi_mau": cov(resB), "K_v6+khop_cum_dai_nhat": cov(resK), "C_v6+luat2": cov(resC), "D_v7_truoc_luat1": cov(resD),
         "A+luat1_rieng": cov(resA, {m.comparison_key for m in mmA}), "C+luat1": cov(resC, {m.comparison_key for m in mmC}), "E_v7": cov(resD, dropE)}
for k, (n, r, p, nl) in steps.items():
    print(f"{k:28} {n:7,} sản phẩm {r:8,} dòng {p:8.4f}%  {nl} loại hàng", flush=True)
assert steps["A_v6"][0] == 24135 and steps["A_v6"][3] == 170, "v6 tái dựng không khớp Gold 06/12 (24.135 sản phẩm, 170 loại hàng)"
pA, pE = steps["A_v6"][2], steps["E_v7"][2]
metrics = {"silver_run": con.execute("select v from meta where k='silver_run'").fetchone()[0], "tong_dong_identified": TOT, "tong_san_pham": len(prods),
           "buoc": {k: {"san_pham": v[0], "dong": v[1], "ti_le_dong_%": round(v[2], 4), "so_loai_hang": v[3]} for k, v in steps.items()},
           "doi_diem": {"tong_v7_so_voi_v6": round(pE - pA, 4), "loi_mau_rieng": round(steps["B_v6+loi_mau"][2] - pA, 4), "khop_cum_dai_nhat_rieng": round(steps["K_v6+khop_cum_dai_nhat"][2] - pA, 4),
                        "luat2_rieng": round(steps["C_v6+luat2"][2] - pA, 4), "luat2_them_vao_loi_mau": round(steps["D_v7_truoc_luat1"][2] - steps["B_v6+loi_mau"][2], 4),
                        "luat1_rieng_tren_v6": round(steps["A+luat1_rieng"][2] - pA, 4), "luat1_them_vao_v7": round(pE - steps["D_v7_truoc_luat1"][2], 4)},
           "luat1": {"cach": METHOD, "nguong": RATIO, "san_pham_bi_loai_cach_row": len(mmD), "san_pham_bi_loai_cach_product": len(mmD_prod)}}
if pA - pE > 3.0:
    json.dump(metrics, open(OUT / "v7_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    raise SystemExit(f"DỪNG: độ phủ v7 giảm {pA - pE:.2f} điểm so với v6 (> 3)")

# ---- luật 1: hai cách tính, so sánh trên bộ gán D
sa, sb = {m.comparison_key for m in mmD}, {m.comparison_key for m in mmD_prod}
metrics["luat1"].update({"chung_hai_cach": len(sa & sb), "chi_row": len(sa - sb), "chi_product": len(sb - sa),
                         "dong_identified_row": sum(prods[k][4] for k in sa), "dong_identified_product": sum(prods[k][4] for k in sb)})
print("luật 1 (trên D): row", len(sa), "| product", len(sb), "| chung", len(sa & sb), flush=True)

# ---- v7_lech_gia.csv (theo cách đã chọn, trên bộ gán D)
codes_D = codes(resD)
rows_out = []
for m in mmD:
    name, hang, model, unit, nrow, ncl = prods[m.comparison_key]
    rows_out.append({"ma_loai_hang": m.ma_loai_hang, "ten_loai_hang": resD[m.comparison_key].ten_loai_hang, "don_vi_goc": m.base_unit, "ten_hien_thi": (name or "").replace("\n", " ")[:160], "hang": hang,
                     "model": (model or "").replace("\n", " ")[:60], "comparison_key": m.comparison_key, "so_dong": nrow, "so_dong_sach": m.n_clean, "trung_vi_san_pham": round(m.product_median, 2),
                     "trung_vi_cap": round(m.pair_median, 2), "ty_so": round(m.ratio, 4)})
rows_out.sort(key=lambda r: (-r["so_dong"], r["comparison_key"]))
wr(OUT / "v7_lech_gia.csv", rows_out)
by_loai = collections.defaultdict(lambda: [0, 0])
for r in rows_out:
    k = (r["ma_loai_hang"], r["ten_loai_hang"], r["don_vi_goc"])
    by_loai[k][0] += 1
    by_loai[k][1] += r["so_dong"]
pair_total = collections.defaultdict(lambda: [0, 0])
for k, v in codes_D.items():
    pair_total[(v, prods[k][3])][0] += 1
    pair_total[(v, prods[k][3])][1] += prods[k][4]
wr(OUT / "v7_lech_gia_theo_loai_hang.csv", [{"ma_loai_hang": k[0], "ten_loai_hang": k[1], "don_vi_goc": k[2], "san_pham_bi_loai": v[0], "dong_identified_bi_loai": v[1],
                                            "san_pham_cua_cap": pair_total[(k[0], k[2])][0], "dong_cua_cap": pair_total[(k[0], k[2])][1]} for k, v in sorted(by_loai.items(), key=lambda kv: (-kv[1][1], kv[0]))])
metrics["luat1"].update({"san_pham_bi_loai": len(rows_out), "dong_identified_bi_loai": sum(r["so_dong"] for r in rows_out), "so_loai_hang_bi_tac_dong": len({r["ma_loai_hang"] for r in rows_out}), "so_cap_bi_tac_dong": len(by_loai)})
print("luật 1 tác động:", metrics["luat1"], flush=True)

# ---- mẫu 20 sản phẩm bị luật 1 loại (hạt giống cố định)
rng = random.Random(SEED)
pick = rng.sample(sorted(r["comparison_key"] for r in rows_out), min(20, len(rows_out)))
byk = {r["comparison_key"]: r for r in rows_out}
wr(OUT / "v7_lech_gia_sample.csv", [{"stt": i, **{c: byk[k][c] for c in ("comparison_key", "ma_loai_hang", "ten_loai_hang", "ten_hien_thi", "hang", "model", "don_vi_goc", "so_dong_sach", "trung_vi_san_pham", "trung_vi_cap", "ty_so")},
                                     "nhan (D = loại đúng, S = loại oan)": "", "ghi_chu": ""} for i, k in enumerate(pick, 1)])

# ---- đổi so với v6
chg = sorted((k for k in prods if resA[k].ma_loai_hang != (resD[k].ma_loai_hang if k not in dropE else None)), key=lambda k: -prods[k][4])


def why(k):
    if k in dropE and resD[k].ma_loai_hang == resA[k].ma_loai_hang:
        return "luat1_lech_gia"
    parts = []
    if resB[k].ma_loai_hang != resA[k].ma_loai_hang:
        parts.append("loi_mau")
    if resC[k].ma_loai_hang != resA[k].ma_loai_hang:
        parts.append("luat2")
    if resD[k].ma_loai_hang != resA[k].ma_loai_hang and not parts:
        parts.append("tuong_tac")
    if k in dropE:
        parts.append("luat1_lech_gia")
    return "+".join(parts)


wr(OUT / "v7_doi_so_voi_v6.csv", [{"comparison_key": k, "ten_hien_thi": (prods[k][0] or "").replace("\n", " ")[:140], "so_dong": prods[k][4], "loai_hang_v6": resA[k].ma_loai_hang or "", "ly_do_v6": resA[k].ly_do or "",
                                  "loai_hang_v7": (resD[k].ma_loai_hang if k not in dropE else "") or "", "ly_do_v7": ("lech_gia_loai_hang" if k in dropE else (resD[k].ly_do or "")), "nguyen_nhan": why(k)} for k in chg])
cause = collections.Counter(why(k) for k in chg)
cause_rows = collections.Counter()
for k in chg:
    cause_rows[why(k)] += prods[k][4]
metrics["doi_so_voi_v6"] = {"san_pham": len(chg), "dong": sum(prods[k][4] for k in chg), "theo_nguyen_nhan_san_pham": dict(cause), "theo_nguyen_nhan_dong": dict(cause_rows),
                            "gan_them": sum(1 for k in chg if not resA[k].ma_loai_hang and resD[k].ma_loai_hang and k not in dropE),
                            "bo_gan": sum(1 for k in chg if resA[k].ma_loai_hang and (not resD[k].ma_loai_hang or k in dropE)),
                            "doi_loai": sum(1 for k in chg if resA[k].ma_loai_hang and resD[k].ma_loai_hang and k not in dropE)}
print("đổi so với v6:", metrics["doi_so_voi_v6"], flush=True)
# luật 2 + lỗi mẫu: theo họ
by_ho = collections.Counter()
for k in chg:
    if k in dropE and resD[k].ma_loai_hang == resA[k].ma_loai_hang:
        continue
    by_ho[((resA[k].ma_ho or "(không)"), (resD[k].ma_ho or "(không)"))] += 1
metrics["doi_theo_ho_tru_luat1"] = {f"{a} -> {b}": n for (a, b), n in by_ho.most_common(30)}

# ---- Máy điện châm không bị ảnh hưởng
dc = [k for k in prods if (resA[k].ma_ho == "DIEN-CHAM" or resD[k].ma_ho == "DIEN-CHAM")]
metrics["dien_cham"] = {"san_pham_v6": sum(1 for k in dc if resA[k].ma_ho == "DIEN-CHAM"), "san_pham_v7": sum(1 for k in dc if resD[k].ma_ho == "DIEN-CHAM" and k not in dropE),
                        "doi": sum(1 for k in dc if (resA[k].ma_loai_hang or None) != ((resD[k].ma_loai_hang if k not in dropE else None) or None)),
                        "bi_luat1": sum(1 for k in dc if k in dropE),
                        "pointron_khong_kim": sorted({(resD[k].ma_loai_hang, prods[k][0][:40]) for k in dc if "pointron" in (prods[k][0] or "").lower() and resD[k].ma_loai_hang})[:5]}
print("Máy điện châm:", metrics["dien_cham"], flush=True)

# ---- Q5 theo luật v7 (DuckDB trên Silver, tính lại cả "trước" để đối chiếu Gold)
ocon = duckdb.connect()
ocon.execute("SET memory_limit='1GB'")
ocon.execute("SET threads=1")
g.make_silver_view(ocon, "silver", g.select_silver_files(g.SILVER_DIR))
moc = ocon.execute("select max(published_date) from silver").fetchone()[0]
regions = g.load_origin_regions(g.ORIGIN_REGIONS_CSV)
q = g.clean_price_rows_sql(", s.manufacturer_key, s.origin_standard") + ""
rows_all = ocon.execute(f"select * from ({q}) where base_unit = 'cái' and published_date >= date '{moc}' - interval 12 month").fetchall()
hang_name = {r[0]: r[1] for r in con.execute("select distinct manufacturer_key, hang from prod").fetchall()}


def pct(xs, p):
    xs = sorted(xs)
    h = (len(xs) - 1) * p
    lo = int(h)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (h - lo)


def nuoc_of(o):
    return g.NO_ORIGIN_REGION if not o else regions.get(o, g.NO_GROUP_ORIGIN)


def q5(label, keep):
    lines = [f"=== Q5 DE-LUOI / cái, dòng sạch 12 tháng từ mốc {moc} ({label})"]
    d = [(k, h, o, gia) for k, _u, gia, _d, h, o in rows_all if k in keep]
    for kind, fn in (("HANG", lambda r: hang_name.get(r[1], r[1])), ("NUOC", lambda r: nuoc_of(r[2])), ("TONG", lambda r: "tat ca")):
        grp = collections.defaultdict(list)
        for r in d:
            grp[fn(r)].append(r)
        lines.append(f"-- {kind}: nhóm | n | sp | p25 | trung vị | p75")
        for name, rs in sorted(grp.items(), key=lambda kv: -len(kv[1])):
            xs = [r[3] for r in rs]
            lines.append(f"{kind} | {name} | {len(xs)} | {len({r[0] for r in rs})} | {pct(xs, .25):.2f} | {pct(xs, .5):.2f} | {pct(xs, .75):.2f}")
    return lines, d


keepA = {k for k, v in codes(resA).items() if v == "DE-LUOI"}
keepD = {k for k, v in codes_D.items() if v == "DE-LUOI" and k not in dropE}
keepA1 = keepA - {m.comparison_key for m in mmA}
txt = ["Mốc dữ liệu", str(moc), ""]
for label, keep in (("TRƯỚC = luật v6, tính lại bằng DuckDB trên Silver 06/12 — phải khớp kết quả Gold 06/12 chạy bằng PostgreSQL ở v7_q5_truoc_gold_0612.txt", keepA),
                    ("v6 + CHỈ luật 1", keepA1), ("SAU = v7 (luật 1 + luật 2 + lỗi mẫu)", keepD)):
    lines, d = q5(label, keep)
    txt += lines + [""]
    if keep is keepA:
        metrics["q5_truoc"] = {"dong": len(d), "san_pham": len({r[0] for r in d}), "trung_vi": round(statistics.median(r[3] for r in d), 2), "dong_BBraun": sum(1 for r in d if "braun" in hang_name.get(r[1], "").lower())}
    if keep is keepD:
        metrics["q5_sau"] = {"dong": len(d), "san_pham": len({r[0] for r in d}), "trung_vi": round(statistics.median(r[3] for r in d), 2) if d else None,
                             "dong_BBraun": sum(1 for r in d if "braun" in hang_name.get(r[1], "").lower()),
                             "gia_max": max(r[3] for r in d) if d else None, "dong_gia_tren_1000": sum(1 for r in d if r[3] > 1000)}
    if keep is keepA1:
        metrics["q5_chi_luat1"] = {"dong": len(d), "san_pham": len({r[0] for r in d}), "trung_vi": round(statistics.median(r[3] for r in d), 2), "dong_BBraun": sum(1 for r in d if "braun" in hang_name.get(r[1], "").lower())}
(OUT / "v7_q5_truoc_sau.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
print("Q5:", metrics["q5_truoc"], "|", metrics["q5_chi_luat1"], "|", metrics["q5_sau"], flush=True)
# sản phẩm DE-LUOI v6 nay không còn, và lý do
lost = [k for k in keepA if k not in keepD]
metrics["de_luoi"] = {"san_pham_v6": len(keepA), "san_pham_v7": len(keepD), "mat": len(lost), "mat_do_luat2_khong_gan": sum(1 for k in lost if k not in dropE and not resD[k].ma_loai_hang),
                      "mat_do_luat1": sum(1 for k in lost if k in dropE),
                      "mat_ten_khong_ghi_go_nhung_model_co_go": [(prods[k][0], prods[k][2]) for k in lost if "gỗ" in (prods[k][2] or "").lower() and "gỗ" not in (prods[k][0] or "").lower()][:10]}
print("Đè lưỡi:", metrics["de_luoi"], flush=True)

# ---- kiểm các mẫu cũ (v3–v6) và mẫu bị loại oan bằng bộ luật v7 (E): mã cũ còn đúng? ca S hết sai?
catD = L.default_catalog(ROOT)
final_code = {}
with features(khop_dai_nhat=True):
    for k in prods:
        final_code[k] = (resD[k].ma_loai_hang if k not in dropE else None)


def check_sample(fn, label_col, tag):
    out, tally = [], collections.Counter()
    with features(khop_dai_nhat=True):
        for r in rd(OUT / fn):
            res = catD.classify(r["ten_san_pham"])
            key = r.get("comparison_key")
            now = res.ma_loai_hang or ""
            if key in dropE and now == (codes_D.get(key) or ""):
                now = ""                                                      # bị luật 1 loại
            old, lab = r["ma_loai_hang"], (r.get(label_col) or "").strip()
            if lab == "S":
                st = "hết sai" if now != old else "VẪN SAI"
            elif lab == "D":
                st = "giữ đúng" if now == old else "ĐỔI (xem)"
            else:
                st = "?" if now == old else "đổi (nhãn ?)"
            tally[(lab, st)] += 1
            out.append({"mau": tag, "stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "ma_loai_hang_cu": old, "nhan_ai": lab, "ma_loai_hang_v7": now, "ly_do_khong_gan_v7": res.ly_do if not now else "", "ket_qua": st})
    return out, {f"{a}:{b}": n for (a, b), n in tally.items()}


kiem, mt = [], {}
for fn, col, tag in (("sample_to_review_v3_claude.csv", "dung_sai", "v3"), ("sample_to_review_v4_claude.csv", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", "v4"),
                     ("sample_to_review_v5_claude.csv", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", "v5"), ("sample_to_review_v6_claude.csv", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", "v6")):
    o, t = check_sample(fn, col, tag)
    kiem += o
    mt[tag] = t
    print("mẫu", tag, t, flush=True)
rot = rd(OUT / "rot_dau_danh_tu_sample_claude.csv")
colv = next(c for c in rot[0] if c.startswith("loai_oan"))
cnt = collections.Counter()
with features(khop_dai_nhat=True):
    for r in rot:
        v = r[colv].strip()
        res = catD.classify(r["ten_san_pham"])
        cnt[(v, bool(res.ma_loai_hang))] += 1
        kiem.append({"mau": "bi_loai_oan", "stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "ma_loai_hang_cu": r.get("ma_loai_hang_neu_khong_co_luat", ""), "nhan_ai": v, "ma_loai_hang_v7": res.ma_loai_hang or "",
                     "ly_do_khong_gan_v7": res.ly_do or "", "ket_qua": "đúng" if (bool(res.ma_loai_hang) if v == "S" else (not res.ma_loai_hang if v == "D" else None)) else "SAI"})
mt["mau_bi_loai_oan"] = {"S_duoc_gan": cnt[("S", True)], "S_tong": cnt[("S", True)] + cnt[("S", False)], "D_van_bi_loai": cnt[("D", False)], "D_tong": cnt[("D", True)] + cnt[("D", False)]}
print("mẫu bị loại oan:", mt["mau_bi_loai_oan"], flush=True)
wr(OUT / "v7_kiem_mau_cu.csv", kiem)
metrics["mau_cu"] = mt

# ---- mẫu mới 30 cặp (seed cố định, không trùng v1–v6)
used = set()
for fn, col in (("sample_to_review.csv", "product_key"), ("sample_to_review_v2.csv", "comparison_key"), ("sample_to_review_v3.csv", "comparison_key"), ("sample_to_review_v4.csv", "comparison_key"),
                ("sample_to_review_v5.csv", "comparison_key"), ("sample_to_review_v6.csv", "comparison_key")):
    for r in rd(OUT / fn):
        if r.get(col):
            used.add(r[col])
by_code = collections.defaultdict(list)
for k, v in final_code.items():
    if v and k not in used:
        by_code[v].append(k)
rng2 = random.Random(SEED)
picked = rng2.sample(sorted(by_code), 30)
smp = []
for i, m in enumerate(picked, 1):
    k = rng2.choice(sorted(by_code[m]))
    smp.append({"stt": i, "ma_loai_hang": m, "ten_loai_hang": resD[k].ten_loai_hang, "ten_san_pham": (prods[k][0] or "").replace("\n", " ")[:200], "hang": prods[k][1], "don_vi_goc_san_pham": prods[k][3], "so_dong": prods[k][4],
                "comparison_key": k, "dung_sai (D = đúng, S = sai, ? = chưa rõ)": "", "ghi_chu": ""})
wr(OUT / "sample_to_review_v7.csv", smp)
metrics["mau_v7"] = {"so_cap": len(smp), "so_san_pham_da_loai_khoi_mau": len(used), "so_loai_hang_ung_vien": len(by_code), "hat_giong": SEED}
metrics["so_loai_hang"] = {"v6": steps["A_v6"][3], "v7": steps["E_v7"][3]}
json.dump(metrics, open(OUT / "v7_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("xong")
