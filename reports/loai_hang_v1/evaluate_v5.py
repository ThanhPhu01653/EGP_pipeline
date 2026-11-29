"""Đánh giá loại hàng v5 (task_2911_loai_hang_v4_hoan_tat.md) trên Silver run 20261123_231420_184449, cùng tiêu chí với v4: "họ + trục, mọi đơn vị gốc", dòng identified.
Baseline "v4 hiện tại" = cấu hình v5 với MỌI thay đổi của 29/11 được hoàn nguyên trong bộ nhớ (build(revert=ALL)); mốc 17,36% của v4_metrics.json phải tái hiện đúng.
Mỗi thay đổi đo riêng bằng cách hoàn nguyên MỘT thay đổi khỏi v5.
Cần bảng prod, prod4, fact trong data/work_loai_hang.duckdb. Ghi (reports/loai_hang_v1/): v5_metrics.json, v5_co_che.csv, v5_doi_so_voi_v4.csv, v5_dung_sai.csv,
mau_v3_kiem_v5.csv, rot_dau_danh_tu_v5_kiem.csv, mau_v4_kiem_v5.csv, review_queue_v5.csv, sample_to_review_v5.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v5.py"""
import collections
import csv
import json
import math
import random
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path

import loai_hang as L
from common import ROOT, OUT, connect

CFG = ROOT / "config"
ALL = ("tol", "chua", "mau", "malb", "combo", "heads")
NOTES = {"tol": "dung sai lỗi gõ: so dạng có dấu + chỉ từ hiếm (v4: bỏ dấu, mọi từ)", "chua": "'chưa' là từ phủ định + 'chưa tiệt trùng' ở GT",
         "mau": "nhiều loại mẫu bệnh phẩm = dùng chung (mặc định)", "malb": "chất Microalbumin trong từ điển SH",
         "combo": "COMBO đòi cả kháng nguyên và kháng thể (bỏ mẫu 'combo' trần)", "heads": "danh từ đầu thật: catheter (KIM-LUON), thanh (nhóm test nhanh)"}


def v4_head_allowed(self, fam_code, text, raw=None):
    """Bản dung sai của v4 (trước 29/11): so trên dạng bỏ dấu, mọi từ >= 4 ký tự."""
    allowed = self.heads.get(fam_code)
    if not allowed:
        return True, "khong_kiem"
    toks = re.findall(r"[a-z0-9]+", text)
    positions = self.head_positions(toks)
    for p in positions:
        for h in allowed:
            if tuple(toks[p:p + len(h)]) == h:
                return True, "dung"
    for p in positions:
        cand = toks[p] if p < len(toks) else ""
        if len(cand) >= 4:
            for h in sorted(allowed):
                if len(h) == 1 and len(h[0]) >= 4 and h[0] != cand and L.edit_within_one(cand, h[0]):
                    return True, f"dung_sai:{h[0]}:{cand}"
    return False, ""


class V4Catalog(L.Catalog):
    head_allowed = v4_head_allowed


def rd(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))


def wr(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def build(revert=(), rule_only=False):
    """Catalog v5 với các thay đổi trong `revert` được hoàn nguyên (cấu hình tạm trong thư mục tạm). rule_only: danh sách từ phổ biến chỉ gồm từ theo tần suất (không có từ cưỡng bức theo nhãn S)."""
    revert = set(revert)
    d = Path(tempfile.mkdtemp())
    for f in CFG.glob("loai_hang_*.csv"):
        shutil.copy(f, d / f.name)
    if "chua" in revert:
        rows = [r for r in rd(d / "loai_hang_phu_dinh.csv") if r["tu_phu_dinh"] != "chua"]
        wr(d / "loai_hang_phu_dinh.csv", rows)
    truc = rd(d / "loai_hang_truc.csv")
    if "chua" in revert:
        for r in truc:
            r["mau_loai_tru"] = r["mau_loai_tru"].replace("khong tiet trung|chua tiet trung", "khong tiet trung")
            r["mau_nhan_dien"] = r["mau_nhan_dien"].replace("khong tiet trung|chua tiet trung", "khong tiet trung")
    if "mau" in revert:
        for r in truc:
            if (r["ma_ho"], r["ma_truc"], r["ma_gia_tri"]) == ("SH", "loai_mau", "HUYET_THANH"):
                r["mau_nhan_dien"], r["khi_nhieu_gia_tri"] = "", ""
    if "malb" in revert:
        truc = [r for r in truc if r["ma_gia_tri"] != "MALB"]
        for r in truc:
            r["mau_loai_tru"] = r["mau_loai_tru"].replace("|microalbumin|micro albumin", "") if (r["ma_ho"], r["ma_gia_tri"]) == ("SH", "ALB") else r["mau_loai_tru"]
    if "combo" in revert:
        extra = []
        for r in truc:
            if r["ma_ho"] in ("TN-DENGUE", "TN-COVID", "TN-CUM") and r["ma_gia_tri"] == "COMBO" and r["mau_nhan_dien"] == "khang the; khang nguyen":
                e = dict(r)
                e["mau_nhan_dien"] = "combo"
                extra.append((truc.index(r), e))
        for i, e in sorted(extra, key=lambda x: -x[0]):
            truc.insert(i, e)
    wr(d / "loai_hang_truc.csv", truc)
    if "heads" in revert:
        wr(d / "loai_hang_dau_danh_tu.csv", [r for r in rd(d / "loai_hang_dau_danh_tu.csv") if not (r["ma_ho"] == "KIM-LUON" and r["dau_danh_tu"] == "catheter")])
        wr(d / "loai_hang_nhom_dau_danh_tu.csv", [r for r in rd(d / "loai_hang_nhom_dau_danh_tu.csv") if r["dau_danh_tu"] != "thanh"])
    common = d / "loai_hang_tu_pho_bien.csv"
    if rule_only:
        wr(common, [r for r in rd(common) if r["nguon"].startswith("tan_suat")])
    cls = V4Catalog if "tol" in revert else L.Catalog
    cat = L.load_catalog(d / "loai_hang_rules.csv", d / "loai_hang_truc.csv", d / "loai_hang_phu_kien.csv", d / "loai_hang_tu_mo_dau.csv", d / "loai_hang_dau_danh_tu.csv",
                         d / "loai_hang_tu_viet.csv", d / "loai_hang_phu_dinh.csv", d / "loai_hang_nhom_dau_danh_tu.csv", d / "loai_hang_linh_vuc.csv", d / "loai_hang_nhieu_chat.csv", common)
    cat.__class__ = cls
    shutil.rmtree(d, ignore_errors=True)
    return cat


con = connect(read_only=True)
prods = con.execute("select p.comparison_key, p.base_unit, p.n_rows, p4.ten_hien_thi, p.manufacturer_key from prod p join prod4 p4 using(comparison_key)").fetchall()
KEY = {r[0]: r for r in prods}
TOT = sum(r[2] for r in prods)


def classify_all(cat):
    cache, out = {}, {}
    for r in prods:
        name = r[3] or ""
        if name not in cache:
            cache[name] = cat.classify(name)
        out[r[0]] = cache[name]
    return out


def cover(res):
    k = [x for x, v in res.items() if v.ma_loai_hang]
    rows = sum(KEY[x][2] for x in k)
    return len(k), rows, 100 * rows / TOT


v5cat = build()
v4cat = build(revert=ALL)
res5, res4 = classify_all(v5cat), classify_all(v4cat)
n4, r4, p4 = cover(res4)
n5, r5, p5 = cover(res5)
print(f"identified: {len(prods):,} sản phẩm, {TOT:,} dòng")
print(f"v4 (tái dựng): {n4:,} sản phẩm, {r4:,} dòng = {p4:.4f}%")
print(f"v5: {n5:,} sản phẩm, {r5:,} dòng = {p5:.4f}% (đổi {p5 - p4:+.2f} điểm; dừng nếu giảm > 3)", flush=True)
ref = json.load(open(OUT / "v4_metrics.json", encoding="utf-8"))["v4"]
assert (n4, r4) == (ref["san_pham"], ref["dong"]), f"v4 tái dựng KHÔNG khớp v4_metrics.json: {(n4, r4)} vs {(ref['san_pham'], ref['dong'])}"
print("v4 tái dựng khớp v4_metrics.json (san_pham, dong)", flush=True)
metrics = {"tong_dong_identified": TOT, "tong_san_pham": len(prods),
           "v4": {"san_pham": n4, "dong": r4, "ti_le_dong_%": round(p4, 4)}, "v5": {"san_pham": n5, "dong": r5, "ti_le_dong_%": round(p5, 4), "doi_diem_so_voi_v4": round(p5 - p4, 4)}}
if p4 - p5 > 3.0:
    json.dump(metrics, open(OUT / "v5_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    raise SystemExit("DỪNG: độ phủ giảm quá 3 điểm so với v4")

# ---- đổi so với v4
chg = sorted((k for k in res5 if res5[k].ma_loai_hang != res4[k].ma_loai_hang), key=lambda k: -KEY[k][2])
wr(OUT / "v5_doi_so_voi_v4.csv", [{"comparison_key": k, "ten_hien_thi": (KEY[k][3] or "").replace("\n", " ")[:160], "so_dong": KEY[k][2], "loai_hang_v4": res4[k].ma_loai_hang or "",
                                    "ly_do_v4": res4[k].ly_do or "", "loai_hang_v5": res5[k].ma_loai_hang or "", "ly_do_v5": res5[k].ly_do or ""} for k in chg])
metrics["doi_so_voi_v4"] = {"san_pham": len(chg), "dong": sum(KEY[k][2] for k in chg), "gan_them": sum(1 for k in chg if res5[k].ma_loai_hang and not res4[k].ma_loai_hang),
                            "bo_gan": sum(1 for k in chg if not res5[k].ma_loai_hang and res4[k].ma_loai_hang),
                            "doi_loai": sum(1 for k in chg if res5[k].ma_loai_hang and res4[k].ma_loai_hang)}
print("đổi so với v4:", metrics["doi_so_voi_v4"], flush=True)

# ---- từng thay đổi: hoàn nguyên MỘT thay đổi khỏi v5
mech = []
for key in ALL:
    r_off = classify_all(build(revert=(key,)))
    diff = sorted((k for k in res5 if res5[k].ma_loai_hang != r_off[k].ma_loai_hang), key=lambda k: -KEY[k][2])
    gained = sum(1 for k in diff if res5[k].ma_loai_hang and not r_off[k].ma_loai_hang)
    lost = sum(1 for k in diff if not res5[k].ma_loai_hang and r_off[k].ma_loai_hang)
    ex = [f"{(KEY[k][3] or '')[:80]} :: v5-không-có-thay-đổi = {r_off[k].ma_loai_hang or '(' + (r_off[k].ly_do or '') + ')'} -> v5 = {res5[k].ma_loai_hang or '(' + (res5[k].ly_do or '') + ')'}" for k in diff[:10]]
    mech.append({"thay_doi": key, "mo_ta": NOTES[key], "san_pham_doi_ket_qua": len(diff), "dong": sum(KEY[k][2] for k in diff), "gan_them_nho_thay_doi": gained, "bo_gan_nho_thay_doi": lost,
                 "10_vi_du": " || ".join(ex)})
    print(f"{key}: {len(diff)} sản phẩm ({sum(KEY[k][2] for k in diff)} dòng) +{gained} gán thêm, -{lost} bỏ gán", flush=True)
    for e in ex[:3]:
        print("    ", e, flush=True)
wr(OUT / "v5_co_che.csv", mech)
metrics["co_che"] = {m["thay_doi"]: {k: m[k] for k in ("san_pham_doi_ket_qua", "dong", "gan_them_nho_thay_doi", "bo_gan_nho_thay_doi")} for m in mech}

# ---- dung sai: mọi ca cho qua (v4 và v5; v5 chỉ theo luật tần suất vs có từ cưỡng bức)
label = {(r["ma_ho"], r["tu_trong_ten"], r["danh_tu_dau_duoc_phep"]): r["duyet (D = cho qua đúng, S = cho qua oan)"].strip() for r in rd(OUT / "v4_dung_sai_claude.csv")}


def tolerance_table(cat, res):
    tol = collections.defaultdict(lambda: [0, 0, 0, 0, ""])
    for r in prods:
        name = r[3] or ""
        stripped = L.strip_list_label(name)
        text, latin = L.norm(stripped), L.norm_latin(stripped)
        for fam in cat.families:
            if fam.code in cat.heads and fam.detect(text, latin):
                ok, how = cat.head_allowed(fam.code, text, stripped)
                if ok and how.startswith("dung_sai:"):
                    _, allowed, cand = how.split(":")
                    t = tol[(fam.code, cand, allowed)]
                    t[0] += 1
                    t[1] += r[2]
                    if res[r[0]].ma_loai_hang:
                        t[2] += 1
                        t[3] += r[2]
                    t[4] = t[4] or name[:110]
    return tol


t4, t5, t5r = tolerance_table(v4cat, res4), tolerance_table(v5cat, res5), tolerance_table(build(rule_only=True), classify_all(build(rule_only=True)))


def summarize(t):
    out = {"so_ca": len(t), "san_pham": sum(v[0] for v in t.values()), "dong": sum(v[1] for v in t.values()), "san_pham_duoc_gan": sum(v[2] for v in t.values()), "dong_duoc_gan": sum(v[3] for v in t.values())}
    by = collections.Counter()
    for k, v in t.items():
        by[label.get(k, "chua_cham")] += 1
    out["so_ca_theo_nhan_claude"] = dict(by)
    return out


metrics["dung_sai"] = {"v4": summarize(t4), "v5_chi_theo_tan_suat": summarize(t5r), "v5": summarize(t5)}
rows = []
for key in sorted(set(t4) | set(t5) | set(t5r), key=lambda k: -(t4.get(k, [0, 0])[1])):
    ho, cand, allowed = key
    rows.append({"ma_ho": ho, "tu_trong_ten": cand, "danh_tu_dau_duoc_phep": allowed, "nhan_claude_29_11 (AI, chua duyet)": label.get(key, ""),
                 "v4_so_san_pham": t4.get(key, [0, 0, 0, 0])[0], "v4_so_dong": t4.get(key, [0, 0, 0, 0])[1], "v4_san_pham_duoc_gan": t4.get(key, [0, 0, 0, 0])[2],
                 "v5_chi_tan_suat_so_san_pham": t5r.get(key, [0])[0], "v5_so_san_pham": t5.get(key, [0])[0], "v5_so_dong": t5.get(key, [0, 0])[1],
                 "vi_du": (t4.get(key) or t5.get(key) or t5r.get(key))[4]})
wr(OUT / "v5_dung_sai.csv", rows)
print("dung sai:", json.dumps(metrics["dung_sai"], ensure_ascii=False), flush=True)
metrics["dung_sai_nhan_D_con_qua"] = {f"{k[0]}:{k[1]}": (v[0] if k in t5 else 0) for k, v in t4.items() if label.get(k) == "D"}
metrics["dung_sai_nhan_S_con_qua"] = {f"{k[0]}:{k[1]}": t5[k][0] for k in t5 if label.get(k) == "S"}
metrics["dung_sai_nhan_hoi"] = {f"{k[0]}:{k[1]}": v[0] for k, v in t5.items() if label.get(k) == "?"}
metrics["dung_sai_ca_moi_khong_co_nhan"] = {f"{k[0]}:{k[1]}~{k[2]}": v[0] for k, v in t5.items() if k not in label}

# ---- mẫu bị loại oan (rot)
rot = rd(OUT / "rot_dau_danh_tu_sample_claude.csv")
colv = next(c for c in rot[0] if c.startswith("loai_oan"))
cnt, rot_out = collections.Counter(), []
for r in rot:
    v = r[colv].strip()
    res = v5cat.classify(r["ten_san_pham"])
    assigned = bool(res.ma_loai_hang)
    cnt[(v, assigned)] += 1
    rot_out.append({"stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "nhan_ai (S = loai oan, D = loai dung)": v, "loai_hang_v5": res.ma_loai_hang or "", "ly_do": res.ly_do or "",
                    "ket_qua": "đúng" if (assigned if v == "S" else (not assigned if v == "D" else None)) else "SAI"})
wr(OUT / "rot_dau_danh_tu_v5_kiem.csv", rot_out)
metrics["mau_rot"] = {"S_duoc_gan": cnt[("S", True)], "S_tong": cnt[("S", True)] + cnt[("S", False)], "D_van_bi_loai": cnt[("D", False)], "D_tong": cnt[("D", True)] + cnt[("D", False)]}
print("mẫu bị loại oan:", metrics["mau_rot"], flush=True)

# ---- mẫu v3
smp3 = rd(OUT / "sample_to_review_v3_claude.csv")
out3, tally3 = [], collections.Counter()
for r in smp3:
    res = v5cat.classify(r["ten_san_pham"])
    old = r["ma_loai_hang"]
    lab = r["dung_sai"].strip()
    now = res.ma_loai_hang or ""
    if lab == "S":
        st = "hết sai" if now != old else "VẪN SAI"
    elif lab == "D":
        st = "giữ đúng" if now == old else "ĐỔI (xem)"
    else:
        st = "?" if now == old else "đổi (nhãn ?)"
    tally3[(lab, st)] += 1
    out3.append({"stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "loai_hang_v3": old, "nhan_ai_v3": lab, "loai_hang_v5": now, "ly_do_khong_gan_v5": res.ly_do or "", "ket_qua": st})
wr(OUT / "mau_v3_kiem_v5.csv", out3)
metrics["mau_v3"] = {f"{k[0]}:{k[1]}": v for k, v in tally3.items()}
print("mẫu v3:", metrics["mau_v3"], flush=True)

# ---- mẫu v4
smp4 = rd(OUT / "sample_to_review_v4_claude.csv")
out4, tally4 = [], collections.Counter()
for r in smp4:
    res = v5cat.classify(r["ten_san_pham"])
    old = r["ma_loai_hang"]
    lab = r["dung_sai (D = đúng, S = sai, ? = chưa rõ)"].strip()
    now = res.ma_loai_hang or ""
    if lab == "S":
        st = "hết sai" if now != old else "VẪN SAI"
    elif lab == "D":
        st = "giữ đúng" if now == old else "ĐỔI (xem)"
    else:
        st = "?" if now == old else "đổi (nhãn ?)"
    tally4[(lab, st)] += 1
    out4.append({"stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "loai_hang_v4": old, "nhan_ai_v4": lab, "loai_hang_v5": now, "ly_do_khong_gan_v5": res.ly_do or "", "ket_qua": st})
wr(OUT / "mau_v4_kiem_v5.csv", out4)
metrics["mau_v4"] = {f"{k[0]}:{k[1]}": v for k, v in tally4.items()}
print("mẫu v4:", metrics["mau_v4"], flush=True)


# ---- review_queue trước/sau
def q(v, p):
    i = (len(v) - 1) * p
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


fact = con.execute("""select comparison_key, base_unit, price_per_base_unit::double from fact
                      where price_flag='none' and price_per_base_unit > 0 and base_unit is not null and identity_tier='identified'""").fetchall()


def queue(res):
    g = collections.defaultdict(list)
    for k, u, p in fact:
        m = res[k].ma_loai_hang if k in res else None
        if m:
            g[(m, u)].append(p)
    stats = []
    for (m, u), lst in g.items():
        if len(lst) < 10:
            continue
        v = sorted(lst)
        p25, p75 = q(v, .25), q(v, .75)
        stats.append({"ma": m, "unit": u, "n": len(lst), "ratio": p75 / p25 if p25 > 0 else float("inf")})
    lr = sorted(math.log10(s["ratio"]) for s in stats if s["ratio"] != float("inf"))
    q1, q3 = q(lr, .25), q(lr, .75)
    thr = max(10 ** (q3 + 1.5 * (q3 - q1)), 5.0)
    return stats, thr


s4, th4 = queue(res4)
s5, th5 = queue(res5)
qq4 = {(s["ma"], s["unit"]) for s in s4 if s["ratio"] >= th4}
qq5 = sorted((s for s in s5 if s["ratio"] >= th5), key=lambda s: -s["ratio"])
wr(OUT / "review_queue_v5.csv", [{"ma_loai_hang": s["ma"], "don_vi_goc": s["unit"], "so_dong_sach": s["n"], "ty_so_p75_p25": round(s["ratio"], 2), "trong_hang_doi_v4": "có" if (s["ma"], s["unit"]) in qq4 else "mới"} for s in qq5])
metrics["review_queue"] = {"v4": {"so_cap_du_dieu_kien": len(s4), "nguong": round(th4, 2), "so_cap": len(qq4)}, "v5": {"so_cap_du_dieu_kien": len(s5), "nguong": round(th5, 2), "so_cap": len(qq5)}}
print("review_queue:", metrics["review_queue"], flush=True)

# ---- mẫu 30 cặp mới (seed mới, không trùng v1-v4)
used = set()
for fn, col in (("sample_to_review.csv", "product_key"), ("sample_to_review_v2.csv", "comparison_key"), ("sample_to_review_v3.csv", "comparison_key"), ("sample_to_review_v4.csv", "comparison_key")):
    for r in rd(OUT / fn):
        if r.get(col):
            used.add(r[col])
by_loai = collections.defaultdict(list)
for k, r in res5.items():
    if r.ma_loai_hang and k not in used:
        by_loai[r.ma_loai_hang].append(k)
rng = random.Random(20261129)
picked = rng.sample(sorted(by_loai), 30)
smp = []
for i, m in enumerate(picked, 1):
    k = rng.choice(sorted(by_loai[m]))
    smp.append({"stt": i, "ma_loai_hang": m, "ten_loai_hang": res5[k].ten_loai_hang, "ten_san_pham": (KEY[k][3] or "").replace("\n", " ")[:200], "hang": KEY[k][4], "don_vi_goc_san_pham": KEY[k][1],
                "so_dong": KEY[k][2], "comparison_key": k, "dung_sai (D = đúng, S = sai, ? = chưa rõ)": "", "ghi_chu": ""})
wr(OUT / "sample_to_review_v5.csv", smp)
metrics["mau_v5"] = {"so_cap": len(smp), "so_san_pham_da_loai_khoi_mau": len(used), "so_loai_hang_ung_vien": len(by_loai)}
metrics["so_loai_hang"] = {"v4": len({v.ma_loai_hang for v in res4.values() if v.ma_loai_hang}), "v5": len({v.ma_loai_hang for v in res5.values() if v.ma_loai_hang})}
metrics["gan_bang_mac_dinh_v5"] = dict(collections.Counter(a for v in res5.values() if v.ma_loai_hang for a in v.mac_dinh))
json.dump(metrics, open(OUT / "v5_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("xong")
