"""Đánh giá loại hàng v6 (task_2911_powerbi_prep.md phần B) trên Silver run 20261123_231420_184449 (cùng bảng work với v4, v5), cùng tiêu chí: "họ + trục, mọi đơn vị gốc", dòng identified.
Baseline "v5" = cấu hình v6 với MỌI thay đổi của v6 hoàn nguyên (build(revert=ALL)); mốc 17,4105% của v5_metrics.json phải tái hiện đúng (assert).
Mỗi thay đổi đo riêng bằng cách hoàn nguyên MỘT thay đổi khỏi v6 (3 thay đổi mã bằng công tắc FEATURES, 2 thay đổi config bằng bộ cấu hình tạm).
Cần bảng prod, prod4 trong data/work_loai_hang.duckdb. Ghi (reports/loai_hang_v1/): v6_metrics.json, v6_co_che.csv, v6_doi_so_voi_v5.csv, mau_v3_kiem_v6.csv, mau_v4_kiem_v6.csv,
mau_v5_kiem_v6.csv, rot_dau_danh_tu_v6_kiem.csv, v6_cal_token.csv, sample_to_review_v6.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v6.py"""
import collections
import contextlib
import csv
import json
import random
import re
import shutil
import tempfile
from pathlib import Path

import loai_hang as L
from common import ROOT, OUT, connect

CFG = ROOT / "config"
ALL = ("multi", "camel", "head", "bt", "cath")
FEAT = {"multi": "nhieu_chat_cau_truc", "camel": "tach_camel", "head": "chan_dau"}
NOTES = {"multi": "danh sách nhiều chất theo CẤU TRÚC (':' , ';' '/' 'và') cho vai trò hiệu chuẩn/kiểm chuẩn",
         "camel": "tách 'Cal' dính CamelCase (TruCal, CalSet) thành từ vai trò hiệu chuẩn",
         "head": "họ SH không nhận danh từ đầu 'ống' (danh từ đầu bị chặn theo họ)",
         "bt": "bơm tiêm: loại trừ 'khí máu'",
         "cath": "bỏ khai báo trực tiếp 'catheter' cho KIM-LUON (giữ 'thanh' của nhóm test nhanh)"}


def rd(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))


def wr(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def build(revert=()):
    """Catalog v6 với các thay đổi trong `revert` hoàn nguyên. Trả (catalog, revert) ; classify_all bật/tắt FEATURES theo revert."""
    revert = set(revert)
    d = Path(tempfile.mkdtemp())
    for f in CFG.glob("loai_hang_*.csv"):
        shutil.copy(f, d / f.name)
    if "bt" in revert:
        b = (d / "loai_hang_rules.csv").read_bytes().decode("utf-8")
        assert "|pha thuoc|khi mau," in b
        (d / "loai_hang_rules.csv").write_bytes(b.replace("|pha thuoc|khi mau,", "|pha thuoc,").encode("utf-8"))
    if "cath" in revert:
        rows = rd(d / "loai_hang_dau_danh_tu.csv")
        extra = {k: "" for k in rows[0]}
        extra.update({"ma_ho": "KIM-LUON", "dau_danh_tu": "catheter", "cho_phep": "1"})
        rows.append(extra)
        wr(d / "loai_hang_dau_danh_tu.csv", rows)
    cat = L.load_catalog(d / "loai_hang_rules.csv", d / "loai_hang_truc.csv", d / "loai_hang_phu_kien.csv", d / "loai_hang_tu_mo_dau.csv", d / "loai_hang_dau_danh_tu.csv",
                         d / "loai_hang_tu_viet.csv", d / "loai_hang_phu_dinh.csv", d / "loai_hang_nhom_dau_danh_tu.csv", d / "loai_hang_linh_vuc.csv", d / "loai_hang_nhieu_chat.csv",
                         d / "loai_hang_tu_pho_bien.csv", d / "loai_hang_muc_khong_phai_chat.csv", d / "loai_hang_tach_camel.csv", d / "loai_hang_dau_danh_tu_chan.csv")
    shutil.rmtree(d, ignore_errors=True)
    cat.revert = revert
    return cat


@contextlib.contextmanager
def features(revert):
    old = dict(L.FEATURES)
    for k, f in FEAT.items():
        if k in revert:
            L.FEATURES[f] = False
    try:
        yield
    finally:
        L.FEATURES.clear()
        L.FEATURES.update(old)


class Cls:
    """Bọc catalog: classify() luôn chạy với công tắc đúng của catalog đó."""
    def __init__(self, cat):
        self.cat = cat

    def classify(self, name):
        with features(self.cat.revert):
            return self.cat.classify(name)


con = connect(read_only=True)
prods = con.execute("select p.comparison_key, p.base_unit, p.n_rows, p4.ten_hien_thi, p.manufacturer_key from prod p join prod4 p4 using(comparison_key)").fetchall()
KEY = {r[0]: r for r in prods}
TOT = sum(r[2] for r in prods)


def classify_all(cat):
    c, cache, out = Cls(cat), {}, {}
    for r in prods:
        name = r[3] or ""
        if name not in cache:
            cache[name] = c.classify(name)
        out[r[0]] = cache[name]
    return out


def cover(res):
    k = [x for x, v in res.items() if v.ma_loai_hang]
    rows = sum(KEY[x][2] for x in k)
    return len(k), rows, 100 * rows / TOT


v6cat, v5cat = build(), build(revert=ALL)
res6, res5 = classify_all(v6cat), classify_all(v5cat)
n5, r5, p5 = cover(res5)
n6, r6, p6 = cover(res6)
print(f"identified: {len(prods):,} sản phẩm, {TOT:,} dòng")
print(f"v5 (tái dựng): {n5:,} sản phẩm, {r5:,} dòng = {p5:.4f}%")
print(f"v6: {n6:,} sản phẩm, {r6:,} dòng = {p6:.4f}% (đổi {p6 - p5:+.2f} điểm; dừng nếu giảm > 3)", flush=True)
ref = json.load(open(OUT / "v5_metrics.json", encoding="utf-8"))["v5"]
assert (n5, r5) == (ref["san_pham"], ref["dong"]), f"v5 tái dựng KHÔNG khớp v5_metrics.json: {(n5, r5)} vs {(ref['san_pham'], ref['dong'])}"
print("v5 tái dựng khớp v5_metrics.json (san_pham, dong)", flush=True)
metrics = {"tong_dong_identified": TOT, "tong_san_pham": len(prods), "v5": {"san_pham": n5, "dong": r5, "ti_le_dong_%": round(p5, 4)},
           "v6": {"san_pham": n6, "dong": r6, "ti_le_dong_%": round(p6, 4), "doi_diem_so_voi_v5": round(p6 - p5, 4)}}
if p5 - p6 > 3.0:
    json.dump(metrics, open(OUT / "v6_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    raise SystemExit("DỪNG: độ phủ giảm quá 3 điểm so với v5")

# ---- đổi so với v5
chg = sorted((k for k in res6 if res6[k].ma_loai_hang != res5[k].ma_loai_hang), key=lambda k: -KEY[k][2])
wr(OUT / "v6_doi_so_voi_v5.csv", [{"comparison_key": k, "ten_hien_thi": (KEY[k][3] or "").replace("\n", " ")[:160], "so_dong": KEY[k][2], "loai_hang_v5": res5[k].ma_loai_hang or "",
                                    "ly_do_v5": res5[k].ly_do or "", "loai_hang_v6": res6[k].ma_loai_hang or "", "ly_do_v6": res6[k].ly_do or ""} for k in chg])
metrics["doi_so_voi_v5"] = {"san_pham": len(chg), "dong": sum(KEY[k][2] for k in chg), "gan_them": sum(1 for k in chg if res6[k].ma_loai_hang and not res5[k].ma_loai_hang),
                            "bo_gan": sum(1 for k in chg if not res6[k].ma_loai_hang and res5[k].ma_loai_hang),
                            "doi_loai": sum(1 for k in chg if res6[k].ma_loai_hang and res5[k].ma_loai_hang)}
print("đổi so với v5:", metrics["doi_so_voi_v5"], flush=True)

# ---- từng thay đổi: hoàn nguyên MỘT thay đổi khỏi v6
mech, per_change = [], {}
for key in ALL:
    r_off = classify_all(build(revert=(key,)))
    diff = sorted((k for k in res6 if res6[k].ma_loai_hang != r_off[k].ma_loai_hang), key=lambda k: -KEY[k][2])
    per_change[key] = (r_off, diff)
    gained = sum(1 for k in diff if res6[k].ma_loai_hang and not r_off[k].ma_loai_hang)
    lost = sum(1 for k in diff if not res6[k].ma_loai_hang and r_off[k].ma_loai_hang)
    swapped = len(diff) - gained - lost
    ex = [f"{(KEY[k][3] or '')[:80]} :: không-có-thay-đổi = {r_off[k].ma_loai_hang or '(' + (r_off[k].ly_do or '') + ')'} -> v6 = {res6[k].ma_loai_hang or '(' + (res6[k].ly_do or '') + ')'}" for k in diff[:10]]
    mech.append({"thay_doi": key, "mo_ta": NOTES[key], "san_pham_doi_ket_qua": len(diff), "dong": sum(KEY[k][2] for k in diff), "gan_them_nho_thay_doi": gained,
                 "bo_gan_nho_thay_doi": lost, "doi_loai": swapped, "10_vi_du": " || ".join(ex)})
    print(f"{key}: {len(diff)} sản phẩm ({sum(KEY[k][2] for k in diff)} dòng) +{gained} gán thêm, -{lost} bỏ gán, {swapped} đổi loại", flush=True)
    for e in ex[:10]:
        print("    ", e, flush=True)
wr(OUT / "v6_co_che.csv", mech)
metrics["co_che"] = {m["thay_doi"]: {k: m[k] for k in ("san_pham_doi_ket_qua", "dong", "gan_them_nho_thay_doi", "bo_gan_nho_thay_doi", "doi_loai")} for m in mech}

# ---- gán oan sang đa thông số (cơ chế multi): mọi sản phẩm bị chuyển sang họ đa thông số nhờ cấu trúc
r_off, diff = per_change["multi"]
to_dts = [k for k in diff if (res6[k].ma_ho or "") == "SH-DTS" and (r_off[k].ma_ho or "") != "SH-DTS"]
wr(OUT / "v6_da_thong_so_moi.csv", [{"comparison_key": k, "ten_hien_thi": (KEY[k][3] or "").replace("\n", " ")[:200], "so_dong": KEY[k][2], "loai_hang_v6": res6[k].ma_loai_hang,
                                      "truoc_khi_co_che": r_off[k].ma_loai_hang or "(" + (r_off[k].ly_do or "") + ")", "nhan_ai (D = đúng đa thông số, S = gán oan)": ""} for k in to_dts])
metrics["multi_chuyen_sang_da_thong_so"] = len(to_dts)

# ---- token chứa 'cal' mà v6 bắt (camel): phải chỉ là chất hiệu chuẩn; calcium, calci, medical... không đổi
r_off, diff = per_change["camel"]
wr(OUT / "v6_cal_token.csv", [{"comparison_key": k, "ten_hien_thi": (KEY[k][3] or "").replace("\n", " ")[:200], "so_dong": KEY[k][2], "truoc": r_off[k].ma_loai_hang or "(" + (r_off[k].ly_do or "") + ")",
                                "v6": res6[k].ma_loai_hang or "(" + (res6[k].ly_do or "") + ")"} for k in diff] or [{"comparison_key": "", "ten_hien_thi": "", "so_dong": "", "truoc": "", "v6": ""}])
camel_tokens = collections.Counter()
for r in prods:
    for m in re.finditer(r"[^\W_]*[a-z]Cal(?![a-z])[^\W_]*|(?<![A-Za-z])Cal(?=[A-Z])[^\W_]*", r[3] or ""):
        camel_tokens[m.group(0)] += 1
metrics["camel_token_trong_ten"] = dict(camel_tokens.most_common(40))
print("token CamelCase 'Cal' trong tên:", dict(camel_tokens.most_common(15)), flush=True)

# ---- mẫu bị loại oan (rot) + mẫu v3, v4, v5
rot = rd(OUT / "rot_dau_danh_tu_sample_claude.csv")
colv = next(c for c in rot[0] if c.startswith("loai_oan"))
cnt, rot_out = collections.Counter(), []
c6 = Cls(v6cat)
for r in rot:
    v = r[colv].strip()
    res = c6.classify(r["ten_san_pham"])
    assigned = bool(res.ma_loai_hang)
    cnt[(v, assigned)] += 1
    rot_out.append({"stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], "nhan_ai (S = loai oan, D = loai dung)": v, "loai_hang_v6": res.ma_loai_hang or "", "ly_do": res.ly_do or "",
                    "ket_qua": "đúng" if (assigned if v == "S" else (not assigned if v == "D" else None)) else "SAI"})
wr(OUT / "rot_dau_danh_tu_v6_kiem.csv", rot_out)
metrics["mau_rot"] = {"S_duoc_gan": cnt[("S", True)], "S_tong": cnt[("S", True)] + cnt[("S", False)], "D_van_bi_loai": cnt[("D", False)], "D_tong": cnt[("D", True)] + cnt[("D", False)]}
print("mẫu bị loại oan:", metrics["mau_rot"], flush=True)


def check_sample(fn, label_col, ver_col, outfn, tag):
    rows, out, tally = rd(OUT / fn), [], collections.Counter()
    for r in rows:
        res = c6.classify(r["ten_san_pham"])
        old = r["ma_loai_hang"]
        lab = r[label_col].strip()
        now = res.ma_loai_hang or ""
        if lab == "S":
            st = "hết sai" if now != old else "VẪN SAI"
        elif lab == "D":
            st = "giữ đúng" if now == old else "ĐỔI (xem)"
        else:
            st = "?" if now == old else "đổi (nhãn ?)"
        tally[(lab, st)] += 1
        out.append({"stt": r["stt"], "ten_san_pham": r["ten_san_pham"][:120], f"loai_hang_{tag}": old, f"nhan_ai_{tag}": lab, "loai_hang_v6": now, "ly_do_khong_gan_v6": res.ly_do or "", "ket_qua": st})
    wr(OUT / outfn, out)
    return {f"{k[0]}:{k[1]}": v for k, v in tally.items()}


metrics["mau_v3"] = check_sample("sample_to_review_v3_claude.csv", "dung_sai", None, "mau_v3_kiem_v6.csv", "v3")
metrics["mau_v4"] = check_sample("sample_to_review_v4_claude.csv", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", None, "mau_v4_kiem_v6.csv", "v4")
metrics["mau_v5"] = check_sample("sample_to_review_v5_claude.csv", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", None, "mau_v5_kiem_v6.csv", "v5")
for k in ("mau_v3", "mau_v4", "mau_v5"):
    print(k, metrics[k], flush=True)

# ---- mẫu 30 cặp mới (seed mới, không trùng v1-v5)
used = set()
for fn, col in (("sample_to_review.csv", "product_key"), ("sample_to_review_v2.csv", "comparison_key"), ("sample_to_review_v3.csv", "comparison_key"),
                ("sample_to_review_v4.csv", "comparison_key"), ("sample_to_review_v5.csv", "comparison_key")):
    for r in rd(OUT / fn):
        if r.get(col):
            used.add(r[col])
by_loai = collections.defaultdict(list)
for k, r in res6.items():
    if r.ma_loai_hang and k not in used:
        by_loai[r.ma_loai_hang].append(k)
rng = random.Random(20261130)
picked = rng.sample(sorted(by_loai), 30)
smp = []
for i, m in enumerate(picked, 1):
    k = rng.choice(sorted(by_loai[m]))
    smp.append({"stt": i, "ma_loai_hang": m, "ten_loai_hang": res6[k].ten_loai_hang, "ten_san_pham": (KEY[k][3] or "").replace("\n", " ")[:200], "hang": KEY[k][4], "don_vi_goc_san_pham": KEY[k][1],
                "so_dong": KEY[k][2], "comparison_key": k, "dung_sai (D = đúng, S = sai, ? = chưa rõ)": "", "ghi_chu": ""})
wr(OUT / "sample_to_review_v6.csv", smp)
metrics["mau_v6"] = {"so_cap": len(smp), "so_san_pham_da_loai_khoi_mau": len(used), "so_loai_hang_ung_vien": len(by_loai)}
metrics["so_loai_hang"] = {"v5": len({v.ma_loai_hang for v in res5.values() if v.ma_loai_hang}), "v6": len({v.ma_loai_hang for v in res6.values() if v.ma_loai_hang})}
json.dump(metrics, open(OUT / "v6_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("xong")
