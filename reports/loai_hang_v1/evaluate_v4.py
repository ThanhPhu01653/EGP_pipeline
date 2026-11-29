"""Đánh giá loại hàng v4 (task_2411_loai_hang_v4.md) trên Silver MỚI của pha 2 (run 20261123_231420_184449).
So sánh CÙNG TIÊU CHÍ: "họ + trục, mọi đơn vị gốc", dòng identified. Baseline = mã v3 (data/baseline_v3/loai_hang.py + config v3) chạy trên Silver mới (prod3).
Cần: bảng prod, prod3 (tên v3), prod4 (tên v4), fact trong data/work_loai_hang.duckdb (build_work.py; build_display_table.py prod3 / prod4).
Ghi: v4_metrics.json, v4_co_che.csv (mỗi cơ chế: số sản phẩm, số dòng, 10 ví dụ), v4_dung_sai.csv, v4_doi_so_voi_v3.csv, rot_dau_danh_tu_v4_kiem.csv,
     mau_v3_kiem_v4.csv, review_queue_v4.csv, sample_to_review_v4.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v4.py"""
import collections
import contextlib
import csv
import importlib.util
import json
import math
import random
import sys
import tempfile

import loai_hang as L
from common import ROOT, OUT, connect

CFG = ROOT / "config"
BASE = ROOT / "data" / "baseline_v3"
con = connect(read_only=True)
prods = con.execute("""select p.comparison_key, p.base_unit, p.n_rows, p3.ten_hien_thi n3, p4.ten_hien_thi n4, p.manufacturer_key
                       from prod p join prod3 p3 using(comparison_key) join prod4 p4 using(comparison_key)""").fetchall()
KEY = {r[0]: r for r in prods}
TOT_ROWS = sum(r[2] for r in prods)
print(f"identified: {len(prods):,} sản phẩm, {TOT_ROWS:,} dòng", flush=True)


# ---------- baseline v3 (mã v3 thật, tải từ bản sao lưu) ----------
spec = importlib.util.spec_from_file_location("loai_hang_v3", BASE / "loai_hang.py")
L3 = importlib.util.module_from_spec(spec)
sys.modules["loai_hang_v3"] = L3
spec.loader.exec_module(L3)
cat3 = L3.load_catalog(BASE / "loai_hang_rules.csv", BASE / "loai_hang_truc.csv", BASE / "loai_hang_phu_kien.csv", BASE / "loai_hang_tu_mo_dau.csv",
                       BASE / "loai_hang_dau_danh_tu.csv", BASE / "loai_hang_tu_viet.csv")


def mk(**off):
    """Catalog v4, mỗi cơ chế tắt được: heads38, groups, phu_dinh, nhieu_chat, linh_vuc, loai_mau."""
    heads = CFG / "loai_hang_dau_danh_tu.csv"
    if off.get("heads38"):
        review = list(csv.DictReader(open(OUT / "dau_danh_tu_review_claude.csv", encoding="utf-8-sig", newline="")))
        col = next(c for c in review[0] if c.startswith("duyet"))
        drop = {(r["ma_ho"], r["dau_danh_tu"]) for r in review if r[col].strip() == "1"}
        rows = list(csv.DictReader(open(heads, encoding="utf-8-sig", newline="")))
        for r in rows:
            if (r["ma_ho"], r["dau_danh_tu"]) in drop:
                r["cho_phep"] = ""
        tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8-sig", newline="")
        w = csv.DictWriter(tmp, fieldnames=list(rows[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
        tmp.close()
        heads = tmp.name
    cat = L.load_catalog(CFG / "loai_hang_rules.csv", CFG / "loai_hang_truc.csv", CFG / "loai_hang_phu_kien.csv", CFG / "loai_hang_tu_mo_dau.csv", heads,
                         CFG / "loai_hang_tu_viet.csv",
                         None if off.get("phu_dinh") else CFG / "loai_hang_phu_dinh.csv",
                         None if off.get("groups") else CFG / "loai_hang_nhom_dau_danh_tu.csv",
                         None if off.get("linh_vuc") else CFG / "loai_hang_linh_vuc.csv",
                         None if off.get("nhieu_chat") else CFG / "loai_hang_nhieu_chat.csv")
    if off.get("loai_mau"):
        for fam in cat.families:
            fam.axes.pop("loai_mau", None)
    return cat


@contextlib.contextmanager
def features(**off):
    old = dict(L.FEATURES)
    L.FEATURES.update({k: False for k, v in off.items() if v})
    try:
        yield
    finally:
        L.FEATURES.clear()
        L.FEATURES.update(old)


def classify_all(cat, which):
    out, cache = {}, {}
    for r in prods:
        name = (r[3] if which == "n3" else r[4]) or ""
        if name not in cache:
            cache[name] = cat.classify(name)
        out[r[0]] = cache[name]
    return out


def cover(res):
    k = [x for x, v in res.items() if v.ma_loai_hang]
    rows = sum(KEY[x][2] for x in k)
    return len(k), rows, 100 * rows / TOT_ROWS


# ---------- v3 và v4 ----------
res3 = classify_all(cat3, "n3")
n3, rows3, pct3 = cover(res3)
cat4 = mk()
res4 = classify_all(cat4, "n4")
n4, rows4, pct4 = cover(res4)
print(f"v3 (Silver mới): {n3:,} sản phẩm, {rows3:,} dòng = {pct3:.2f}%", flush=True)
print(f"v4: {n4:,} sản phẩm, {rows4:,} dòng = {pct4:.2f}% (giảm {pct3 - pct4:.2f} điểm; điều kiện dừng > 3 điểm; mốc v3 trên Silver cũ 17,57%)", flush=True)
metrics = {"tong_dong_identified": TOT_ROWS, "tong_san_pham": len(prods),
           "v3_silver_moi": {"san_pham": n3, "dong": rows3, "ti_le_dong_%": round(pct3, 2)},
           "v4": {"san_pham": n4, "dong": rows4, "ti_le_dong_%": round(pct4, 2), "giam_diem_so_voi_v3": round(pct3 - pct4, 2)},
           "ly_do_khong_gan_v4": dict(collections.Counter((v.ly_do or "gan").split(":")[0] for v in res4.values()))}
if pct3 - pct4 > 3.0:
    json.dump(metrics, open(OUT / "v4_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    raise SystemExit("DỪNG: độ phủ giảm quá 3 điểm so với v3")

# ---------- đổi so với v3 ----------
with open(OUT / "v4_doi_so_voi_v3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["comparison_key", "ten_hien_thi_v4", "so_dong", "loai_hang_v3", "ly_do_v3", "loai_hang_v4", "ly_do_v4"])
    chg = [k for k in res4 if res3[k].ma_loai_hang != res4[k].ma_loai_hang]
    for k in sorted(chg, key=lambda k: -KEY[k][2]):
        w.writerow([k, (KEY[k][4] or "").replace("\n", " ")[:160], KEY[k][2], res3[k].ma_loai_hang or "", res3[k].ly_do or "", res4[k].ma_loai_hang or "", res4[k].ly_do or ""])
metrics["doi_so_voi_v3"] = {"san_pham": len(chg), "dong": sum(KEY[k][2] for k in chg)}

# ---------- từng cơ chế: bản v4 tắt cơ chế đó ----------
MECH = [("A1 áp 38 danh từ đầu đã duyệt", dict(heads38=True), {}),
        ("A2 nhóm danh từ đầu dùng chung (test nhanh, ống thông)", dict(groups=True), {}),
        ("A3 dung sai lỗi gõ của danh từ đầu (<= 1 sửa, >= 4 ký tự)", {}, dict(dung_sai_dau=True)),
        ("A4 bỏ nhãn danh sách trước khi tách danh từ đầu", {}, dict(nhan_danh_sach=True)),
        ("A5 danh từ đầu sau MỌI ranh giới từ mở đầu (nhiều lớp, cụm nhiều từ)", {}, dict(ranh_gioi_mo_dau=True)),
        ("B1 phủ định (không, non, without, không có)", dict(phu_dinh=True), {}),
        ("B2 cụm ghép gạch nối (glucose-6-phosphate)", {}, dict(cum_ghep=True)),
        ("B3 danh sách nhiều chất (hiệu chuẩn/kiểm chuẩn -> đa thông số; thuốc thử -> mâu thuẫn)", dict(nhieu_chat=True), {}),
        ("B4 lĩnh vực của họ và dấu hiệu lĩnh vực của tên", dict(linh_vuc=True), {}),
        ("B5 khoảng giá trị trục (0.1-0.2 mL = hai giá trị)", {}, dict(khoang_gia_tri=True)),
        ("B6 trục loại mẫu của họ SH (niệu, dịch não tủy)", dict(loai_mau=True), {})]
rows_out, examples_all = [], {}
for title, cfg_off, feat_off in MECH:
    cat_off = mk(**cfg_off)
    with features(**feat_off):
        r_off = classify_all(cat_off, "n3" if title.startswith("A4") else "n4")
    if title.startswith("A4"):                 # tắt nhãn danh sách: tên hiển thị v4 đã bỏ nhãn; so với tên v3 (còn nhãn) để thấy tác dụng của hàm dùng chung
        with features(**feat_off):
            r_off = classify_all(cat4, "n3")
    diff = [k for k in res4 if res4[k].ma_loai_hang != r_off[k].ma_loai_hang]
    diff.sort(key=lambda k: -KEY[k][2])
    ex = [f"{(KEY[k][4] or '')[:80]} :: không có cơ chế = {r_off[k].ma_loai_hang or ('(' + (r_off[k].ly_do or '') + ')')} -> v4 = {res4[k].ma_loai_hang or ('(' + (res4[k].ly_do or '') + ')')}" for k in diff[:10]]
    rows_out.append((title, len(diff), sum(KEY[k][2] for k in diff), " || ".join(ex)))
    gained = sum(1 for k in diff if res4[k].ma_loai_hang and not r_off[k].ma_loai_hang)
    lost = sum(1 for k in diff if not res4[k].ma_loai_hang and r_off[k].ma_loai_hang)
    metrics.setdefault("co_che", {})[title] = {"san_pham": len(diff), "dong": sum(KEY[k][2] for k in diff), "duoc_gan_them": gained, "bi_bo_gan": lost}
    print(f"{title}: {len(diff)} sản phẩm ({sum(KEY[k][2] for k in diff)} dòng); +{gained} gán thêm, -{lost} bỏ gán", flush=True)
    for e in ex[:3]:
        print("    ", e, flush=True)
with open(OUT / "v4_co_che.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["co_che", "so_san_pham_doi_ket_qua", "so_dong", "10_vi_du (tên :: kết quả khi tắt cơ chế -> kết quả v4)"])
    w.writerows(rows_out)

# ---------- dung sai: mọi ca đã cho qua ----------
tol = collections.defaultdict(lambda: [0, 0, ""])
for r in prods:
    name = r[4] or ""
    text = L.norm(L.strip_list_label(name))
    latin = L.norm_latin(L.strip_list_label(name))
    for fam in cat4.families:
        if fam.code in cat4.heads and fam.detect(text, latin):
            ok, how = cat4.head_allowed(fam.code, text)
            if ok and how.startswith("dung_sai:"):
                _, allowed, cand = how.split(":")
                t = tol[(fam.code, cand, allowed)]
                t[0] += 1
                t[1] += r[2]
                t[2] = t[2] or name[:110]
with open(OUT / "v4_dung_sai.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["ma_ho", "tu_trong_ten", "danh_tu_dau_duoc_phep", "so_san_pham", "so_dong", "vi_du", "duyet (D = cho qua đúng, S = cho qua oan)"])
    for (ho, cand, allowed), (n, rw, ex) in sorted(tol.items(), key=lambda kv: -kv[1][1]):
        w.writerow([ho, cand, allowed, n, rw, ex, ""])
metrics["dung_sai"] = {"so_ca": len(tol), "san_pham": sum(v[0] for v in tol.values()), "dong": sum(v[1] for v in tol.values())}
print("dung sai:", metrics["dung_sai"], flush=True)

# ---------- mẫu bị loại oan bởi danh từ đầu: 11 S phải được gán, 8 D vẫn bị loại ----------
rot = list(csv.DictReader(open(OUT / "rot_dau_danh_tu_sample_claude.csv", encoding="utf-8-sig", newline="")))
colv = next(c for c in rot[0] if c.startswith("loai_oan"))
rot_out, cnt = [], collections.Counter()
for r in rot:
    v = r[colv].strip()
    res = cat4.classify(r["ten_san_pham"])
    assigned = bool(res.ma_loai_hang)
    ok = (assigned if v == "S" else (not assigned if v == "D" else None))
    cnt[(v, assigned)] += 1
    rot_out.append([r["stt"], r["ten_san_pham"][:120], v, res.ma_loai_hang or "", res.ly_do or "", {True: "đúng", False: "SAI", None: "?"}[ok]])
with open(OUT / "rot_dau_danh_tu_v4_kiem.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["stt", "ten_san_pham", "nhan_ai_v3 (S = loại oan, D = loại đúng)", "loai_hang_v4", "ly_do_khong_gan_v4", "ket_qua"])
    w.writerows(rot_out)
metrics["mau_rot"] = {"S_duoc_gan": cnt[("S", True)], "S_tong": cnt[("S", True)] + cnt[("S", False)], "D_van_bi_loai": cnt[("D", False)], "D_tong": cnt[("D", True)] + cnt[("D", False)],
                      "S_chua_gan": [x[1] for x in rot_out if x[2] == "S" and not x[3]], "D_nay_duoc_gan": [x[1] for x in rot_out if x[2] == "D" and x[3]]}
print("mẫu bị loại oan:", metrics["mau_rot"], flush=True)

# ---------- mẫu v3: 5 ca S phải hết sai ----------
smp = list(csv.DictReader(open(OUT / "sample_to_review_v3_claude.csv", encoding="utf-8-sig", newline="")))
colt = "dung_sai"
sm_out = []
for r in smp:
    res = cat4.classify(r["ten_san_pham"])
    sm_out.append([r["stt"], r["ten_san_pham"][:120], r["ma_loai_hang"], r[colt], res.ma_loai_hang or "", res.ly_do or "", r["ghi_chu"][:120]])
with open(OUT / "mau_v3_kiem_v4.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["stt", "ten_san_pham", "loai_hang_v3", "nhan_ai_v3", "loai_hang_v4", "ly_do_khong_gan_v4", "ghi_chu_ai_v3"])
    w.writerows(sm_out)
metrics["mau_v3_S"] = [{"stt": x[0], "ten": x[1], "v3": x[2], "v4": x[4] or None, "ly_do": x[5]} for x in sm_out if x[3] == "S"]
for m in metrics["mau_v3_S"]:
    print("mẫu v3 S:", m, flush=True)


# ---------- review_queue trước / sau ----------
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
            g[(m, u)].append((k, p))
    stats = []
    for (m, u), lst in g.items():
        if len(lst) < 10:
            continue
        v = sorted(p for _, p in lst)
        p25, med, p75 = q(v, .25), q(v, .5), q(v, .75)
        stats.append({"ma": m, "unit": u, "n": len(lst), "n_sp": len({k for k, _ in lst}), "p25": p25, "med": med, "p75": p75, "ratio": p75 / p25 if p25 > 0 else float("inf"), "lst": lst})
    lr = sorted(math.log10(s["ratio"]) for s in stats if s["ratio"] != float("inf"))
    q1, q3 = q(lr, .25), q(lr, .75)
    thr = max(10 ** (q3 + 1.5 * (q3 - q1)), 5.0)
    return stats, thr


st3, thr3 = queue(res3)
st4, thr4 = queue(res4)
queue3 = {(s["ma"], s["unit"]): s["ratio"] for s in st3 if s["ratio"] >= thr3}
queue4 = sorted((s for s in st4 if s["ratio"] >= thr4), key=lambda s: -s["ratio"])
names4 = {r[0]: r[4] for r in prods}
with open(OUT / "review_queue_v4.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["ma_loai_hang", "don_vi_goc", "so_dong_sach", "so_san_pham", "p25", "trung_vi", "p75", "ty_so_p75_p25", "trong_hang_doi_v3", "5_ten_dau_gia_thap", "5_ten_dau_gia_cao"])
    for s in queue4:
        per = collections.defaultdict(list)
        for k, p in s["lst"]:
            per[k].append(p)
        med_k = sorted(((sorted(v)[len(v) // 2], k) for k, v in per.items()))
        w.writerow([s["ma"], s["unit"], s["n"], s["n_sp"], round(s["p25"], 2), round(s["med"], 2), round(s["p75"], 2), round(s["ratio"], 2), "có" if (s["ma"], s["unit"]) in queue3 else "mới",
                    " || ".join((names4[k] or "")[:90] for _, k in med_k[:5]), " || ".join((names4[k] or "")[:90] for _, k in med_k[::-1][:5])])
metrics["review_queue"] = {"v3_silver_moi": {"so_cap_du_dieu_kien": len(st3), "nguong": round(thr3, 2), "so_cap": len(queue3)},
                           "v4": {"so_cap_du_dieu_kien": len(st4), "nguong": round(thr4, 2), "so_cap": len(queue4), "danh_sach": [[s["ma"], s["unit"], round(s["ratio"], 2)] for s in queue4]}}
print(f"review_queue: v3 {len(queue3)} cặp (ngưỡng {thr3:.2f}) -> v4 {len(queue4)} cặp (ngưỡng {thr4:.2f})", flush=True)

# ---------- mẫu 30 cặp mới (seed mới, không trùng v1, v2, v3) ----------
used = set()
for fn, col in (("sample_to_review.csv", "product_key"), ("sample_to_review_v2.csv", "comparison_key"), ("sample_to_review_v3.csv", "comparison_key")):
    for r in csv.DictReader(open(OUT / fn, encoding="utf-8-sig")):
        if r.get(col):
            used.add(r[col])
by_loai = collections.defaultdict(list)
for k, r in res4.items():
    if r.ma_loai_hang and k not in used:
        by_loai[r.ma_loai_hang].append(k)
rng = random.Random(20261125 + 2)
picked = rng.sample(sorted(by_loai), 30)
with open(OUT / "sample_to_review_v4.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["stt", "ma_loai_hang", "ten_loai_hang", "ten_san_pham", "hang", "don_vi_goc_san_pham", "so_dong", "comparison_key", "dung_sai (D = đúng, S = sai, ? = chưa rõ)", "ghi_chu"])
    for i, m in enumerate(picked, 1):
        k = rng.choice(sorted(by_loai[m]))
        w.writerow([i, m, res4[k].ten_loai_hang, (KEY[k][4] or "").replace("\n", " ")[:200], KEY[k][5], KEY[k][1], KEY[k][2], k, "", ""])
metrics["mau_v4"] = {"so_cap": len(picked), "so_san_pham_da_loai_khoi_mau": len(used)}

# ---------- phủ theo họ: v3 -> v4 (10 họ đổi nhiều nhất) ----------
fam_rows = collections.Counter()
for k, r in res4.items():
    if r.ma_ho:
        fam_rows[r.ma_ho] += KEY[k][2]
fam3 = collections.Counter()
for k, r in res3.items():
    if r.ma_ho:
        fam3[r.ma_ho] += KEY[k][2]
metrics["ho_doi_nhieu_nhat"] = sorted(((h, fam3[h], fam_rows[h]) for h in set(fam3) | set(fam_rows)), key=lambda x: -abs(x[2] - x[1]))[:12]
metrics["so_loai_hang"] = {"v3": len({v.ma_loai_hang for v in res3.values() if v.ma_loai_hang}), "v4": len({v.ma_loai_hang for v in res4.values() if v.ma_loai_hang})}
mac_dinh = collections.Counter(a for v in res4.values() if v.ma_loai_hang for a in v.mac_dinh)
metrics["gan_bang_mac_dinh"] = dict(mac_dinh)
json.dump(metrics, open(OUT / "v4_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("xong")
