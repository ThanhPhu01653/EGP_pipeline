"""Đánh giá loại hàng v3 (task_2311_loai_hang_v3.md): độ phủ CÙNG TIÊU CHÍ với v2 ("họ + trục, mọi đơn vị gốc", dòng identified, mốc 120.070 dòng = 17,94%), từng cơ chế,
đo phu_kien còn cần không, mẫu loại oan bởi danh từ đầu, review_queue trước/sau, mẫu 30 cặp mới, kiểm 2 ca sai của mẫu v2 (stt 4, 8).
Cần: bảng prod2 (tên v2), prod3 (tên v3: build_display_table.py prod3), assign2 (gán v2), fact trong data/work_loai_hang.duckdb.
Ghi: bảng assign3 (work DB), v3_metrics.json, v3_step_changes_*.csv, rot_dau_danh_tu_sample.csv, sample_to_review_v3.csv, review_queue_v3.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v3.py"""
import collections
import csv
import json
import math
import random
import re

import pyarrow as pa

import loai_hang as L
from common import *

cfg = ROOT / "config"
con = connect()
prods = con.execute("""select p.comparison_key, p.base_unit, p.n_rows, p.n_clean, p2.ten_hien_thi n2, p3.ten_hien_thi n3, p3.ten_cu
                       from prod p join prod2 p2 using(comparison_key) join prod3 p3 using(comparison_key)""").fetchall()
KEY = {r[0]: r for r in prods}
tot_rows, tot_prod = sum(r[2] for r in prods), len(prods)


def build(latin=True, heads=True, combos=True, accessory=True):
    cat = L.load_catalog(cfg / "loai_hang_rules.csv", cfg / "loai_hang_truc.csv", cfg / "loai_hang_phu_kien.csv", cfg / "loai_hang_tu_mo_dau.csv",
                         cfg / "loai_hang_dau_danh_tu.csv", cfg / "loai_hang_tu_viet.csv")
    if not heads:
        cat.heads = {}
    if not combos:
        cat.all_heads = frozenset()
    if not accessory:
        cat.accessory_rx = None
    return cat


_orig_latin = L._LATIN_ALT


def classify_all(cat, which, latin=True):
    L._LATIN_ALT = _orig_latin if latin else re.compile(r"(?!)")
    cat2 = cat if latin else None
    out, cache = {}, {}
    for r in prods:
        name = r[4] if which == "n2" else r[5]
        if name not in cache:
            cache[name] = cat.classify(name or "")
        out[r[0]] = cache[name]
    L._LATIN_ALT = _orig_latin
    return out


def cover(res):
    k = [x for x, v in res.items() if v.ma_loai_hang]
    rows = sum(KEY[x][2] for x in k)
    return len(k), rows, 100 * rows / tot_rows


def with_latin(flag, **kw):
    L._LATIN_ALT = _orig_latin if flag else re.compile(r"(?!)")
    cat = build(latin=flag, **kw)
    L._LATIN_ALT = _orig_latin
    return cat


# --- v2: gán đã lưu ---
v2 = {k: (m, ly) for k, m, ly in con.execute("select comparison_key, ma_loai_hang, ly_do from assign2").fetchall()}
n_v2 = sum(1 for m, _ in v2.values() if m)
rows_v2 = sum(KEY[k][2] for k, (m, _) in v2.items() if m)
print(f"v2 (đã lưu): {n_v2:,} sản phẩm, {rows_v2:,} dòng = {100*rows_v2/tot_rows:.2f}%", flush=True)
assert rows_v2 == 120070, rows_v2

STEPS = []        # (tên, kết quả)
cat_cfg = with_latin(False, heads=False, combos=False)
STEPS.append(("S1 dòng dữ liệu mới trong config (vai trò, loại trừ), tên v2", classify_all(cat_cfg, "n2")))
cat_l = with_latin(True, heads=False, combos=False)
STEPS.append(("S2 + mã Latin chỉ khớp từ không dấu", classify_all(cat_l, "n2")))
cat_h = with_latin(True, heads=True, combos=False)
STEPS.append(("S3 + danh từ đầu của họ", classify_all(cat_h, "n2")))
cat_c = with_latin(True, heads=True, combos=True)
STEPS.append(("S4 + combo", classify_all(cat_c, "n2")))
final = classify_all(cat_c, "n3")
STEPS.append(("S5 + tên hiển thị v3 (câu thông số, nhãn chung, token định danh)", final))

metrics = {"v2": {"san_pham": n_v2, "dong": rows_v2, "ti_le_dong_%": round(100 * rows_v2 / tot_rows, 2)}, "tong_dong_identified": tot_rows, "tong_san_pham": tot_prod, "buoc": []}
prev = {k: v2[k][0] for k in v2}
names_for = {"S1": "n2", "S2": "n2", "S3": "n2", "S4": "n2", "S5": "n3"}
for i, (name, res) in enumerate(STEPS, 1):
    n, rows, pct = cover(res)
    cur = {k: v.ma_loai_hang for k, v in res.items()}
    ch = [(k, prev.get(k), cur[k], res[k].ly_do) for k in cur if prev.get(k) != cur[k]]
    nm = names_for[name.split()[0]]
    with open(OUT / f"v3_step_changes_{i}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["comparison_key", "ten_hien_thi", "so_dong", "loai_hang_truoc", "loai_hang_sau", "ly_do_khong_gan_sau"])
        for k, a, b, why in sorted(ch, key=lambda x: -KEY[x[0]][2]):
            w.writerow([k, (KEY[k][4] if nm == "n2" else KEY[k][5] or "")[:150], KEY[k][2], a or "", b or "", why or ""])
    metrics["buoc"].append({"ten": name, "san_pham": n, "dong": rows, "ti_le_dong_%": round(pct, 2), "doi_so_voi_buoc_truoc": len(ch), "dong_doi": sum(KEY[k][2] for k, *_ in ch)})
    print(f"{name}: {n:,} sản phẩm, {rows:,} dòng = {pct:.2f}% | {len(ch):,} sản phẩm đổi ({sum(KEY[k][2] for k, *_ in ch):,} dòng)", flush=True)
    prev = cur
n_f, rows_f, pct_f = cover(final)
drop = 100 * rows_v2 / tot_rows - pct_f
metrics["v3"] = {"san_pham": n_f, "dong": rows_f, "ti_le_dong_%": round(pct_f, 2), "giam_diem_so_voi_v2": round(drop, 2)}
print(f"v3: {n_f:,} sản phẩm, {rows_f:,} dòng = {pct_f:.2f}% (giảm {drop:.2f} điểm so với v2; điều kiện dừng: > 3 điểm)", flush=True)
assert drop <= 3.0, "DỪNG: độ phủ giảm quá 3 điểm"
reasons = collections.Counter((v.ly_do or "gan").split(":")[0] for v in final.values())
metrics["ly_do_khong_gan_san_pham"] = dict(reasons)

# --- ghi assign3 ---
con.execute("drop table if exists assign3")
con.execute("create table assign3(comparison_key varchar, ma_loai_hang varchar, ten_loai_hang varchar, nhom_hang varchar, ma_ho varchar, ly_do varchar, n_ho int)")
cols = list(zip(*[(k, r.ma_loai_hang, r.ten_loai_hang, r.nhom_hang, r.ma_ho, r.ly_do, r.n_ho) for k, r in final.items()]))
con.register("a3", pa.table({n: pa.array(list(v), type=(pa.int32() if n == "n_ho" else pa.string())) for n, v in zip(["comparison_key", "ma_loai_hang", "ten_loai_hang", "nhom_hang", "ma_ho", "ly_do", "n_ho"], cols)}))
con.execute("insert into assign3 select * from a3")

# --- phu_kien còn cần không (bản cuối, tên v3) ---
cat_noacc = with_latin(True, accessory=False)
no_acc = classify_all(cat_noacc, "n3")
diff_acc = [(k, final[k].ma_loai_hang, no_acc[k].ma_loai_hang, no_acc[k].ly_do) for k in final if final[k].ma_loai_hang != no_acc[k].ma_loai_hang]
with open(OUT / "v3_phu_kien_bo_di.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["comparison_key", "ten_hien_thi", "so_dong", "co_phu_kien", "bo_phu_kien"])
    for k, a, b, _ in sorted(diff_acc, key=lambda x: -KEY[x[0]][2]):
        w.writerow([k, (KEY[k][5] or "")[:150], KEY[k][2], a or "", b or ""])
metrics["phu_kien_bo_di"] = {"san_pham_doi": len(diff_acc), "dong_doi": sum(KEY[k][2] for k, *_ in diff_acc),
                             "tu_phu_kien_dung_lam_ly_do_loai": sum(1 for v in final.values() if v.ly_do == "phu_kien")}
print("bỏ phu_kien:", metrics["phu_kien_bo_di"], flush=True)

# --- mẫu loại oan bởi danh từ đầu (20) ---
no_head = classify_all(with_latin(True, heads=False), "n3")
rot = [k for k in final if no_head[k].ma_loai_hang and not final[k].ma_loai_hang and final[k].ly_do == "dau_danh_tu"]
rng = random.Random(20261125)
pick = rng.sample(sorted(rot), min(20, len(rot)))
metrics["dau_danh_tu"] = {"san_pham_bi_loai": len(rot), "dong": sum(KEY[k][2] for k in rot)}
with open(OUT / "rot_dau_danh_tu_sample.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["stt", "comparison_key", "ten_san_pham", "ma_loai_hang_neu_khong_co_luat", "danh_tu_dau", "so_dong", "loai_oan (D = loại đúng, S = loại oan, ? = chưa rõ)", "ghi_chu"])
    for i, k in enumerate(pick, 1):
        w.writerow([i, k, (KEY[k][5] or "").replace("\n", " ")[:200], no_head[k].ma_loai_hang, cat_c.head_noun(L.norm(KEY[k][5] or "")), KEY[k][2], "", ""])
print("loại bởi danh từ đầu:", metrics["dau_danh_tu"], flush=True)

# --- review queue trước / sau ---
def q(v, p):
    i = (len(v) - 1) * p
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


def queue(assign):
    rows = con.execute(f"""select a.ma_loai_hang, f.base_unit, f.comparison_key, f.price_per_base_unit::double price from fact f join {assign} a using(comparison_key)
                           where a.ma_loai_hang is not null and f.price_flag='none' and f.price_per_base_unit > 0 and f.base_unit is not null""").fetchall()
    g = collections.defaultdict(list)
    for m, u, k, p in rows:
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


st2, thr2 = queue("assign2")
st3, thr3 = queue("assign3")
queue2 = {(s["ma"], s["unit"]): s["ratio"] for s in st2 if s["ratio"] >= thr2}
r3 = {(s["ma"], s["unit"]): s for s in st3}
names = {k: n for k, n in con.execute("select comparison_key, ten_hien_thi from prod3").fetchall()}
old_rows = []
for (m, u), r_old in sorted(queue2.items(), key=lambda kv: -kv[1]):
    s = r3.get((m, u))
    old_rows.append((m, u, round(r_old, 2), round(s["ratio"], 2) if s else "", s["n"] if s else 0, "không còn (dưới 10 dòng sạch hoặc không còn loại hàng này)" if not s else ""))
queue3 = [s for s in st3 if s["ratio"] >= thr3]
queue3.sort(key=lambda s: -s["ratio"])
with open(OUT / "review_queue_v3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["ma_loai_hang", "don_vi_goc", "so_dong_sach", "so_san_pham", "p25", "trung_vi", "p75", "ty_so_p75_p25", "trong_hang_doi_v2", "5_ten_dau_gia_thap", "5_ten_dau_gia_cao", "duyet", "ghi_chu"])
    for s in queue3:
        per = collections.defaultdict(list)
        for k, p in s["lst"]:
            per[k].append(p)
        med_k = sorted(((sorted(v)[len(v) // 2], k) for k, v in per.items()))
        w.writerow([s["ma"], s["unit"], s["n"], s["n_sp"], round(s["p25"], 2), round(s["med"], 2), round(s["p75"], 2), round(s["ratio"], 2), "có" if (s["ma"], s["unit"]) in queue2 else "mới",
                    " || ".join(names[k][:90] for _, k in med_k[:5]), " || ".join(names[k][:90] for _, k in med_k[::-1][:5]), "", ""])
with open(OUT / "review_queue_v3_22_cap_cu.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["ma_loai_hang", "don_vi_goc", "ty_so_v2", "ty_so_v3", "so_dong_sach_v3", "ghi_chu"])
    w.writerows(old_rows)
metrics["review_queue"] = {"v2": {"so_cap_du_dieu_kien": len(st2), "nguong": round(thr2, 2), "so_cap_trong_hang_doi": len(queue2)},
                           "v3": {"so_cap_du_dieu_kien": len(st3), "nguong": round(thr3, 2), "so_cap_trong_hang_doi": len(queue3)},
                           "22_cap_cu": [dict(ma=r[0], don_vi=r[1], v2=r[2], v3=r[3], n_v3=r[4]) for r in old_rows]}
print(f"review_queue: v2 {len(queue2)} cặp (ngưỡng {thr2:.2f}) -> v3 {len(queue3)} cặp (ngưỡng {thr3:.2f}); {sum(1 for s in queue3 if (s['ma'], s['unit']) not in queue2)} cặp mới", flush=True)
for r in old_rows:
    print("   ", r, flush=True)

# --- mẫu 30 cặp mới (seed mới, không trùng v1/v2) ---
used = set()
for fn, col in (("sample_to_review.csv", "product_key"), ("sample_to_review_v2.csv", "comparison_key")):
    for r in csv.DictReader(open(OUT / fn, encoding="utf-8-sig")):
        if r.get(col):
            used.add(r[col])
by_loai = collections.defaultdict(list)
for k, r in final.items():
    if r.ma_loai_hang and k not in used:
        by_loai[r.ma_loai_hang].append(k)
rng = random.Random(20261125 + 1)
picked = rng.sample(sorted(by_loai), 30)
info = {k: (KEY[k][5], KEY[k][2], KEY[k][1]) for k in final}
mk = dict(con.execute("select comparison_key, manufacturer_key from prod").fetchall())
with open(OUT / "sample_to_review_v3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["stt", "ma_loai_hang", "ten_loai_hang", "ten_san_pham", "hang", "don_vi_goc_san_pham", "so_dong", "comparison_key", "dung_sai", "ghi_chu"])
    for i, m in enumerate(picked, 1):
        k = rng.choice(sorted(by_loai[m]))
        n, nr, u = info[k]
        w.writerow([i, m, final[k].ten_loai_hang, (n or "").replace("\n", " ")[:200], mk[k], u, nr, k, "", ""])
metrics["mau_v3"] = {"so_cap": len(picked), "so_san_pham_da_loai_khoi_mau": len(used)}

# --- 2 ca sai của mẫu v2 (stt 4, 8) và 3 cặp sai của v1 ---
smp = {r["stt"]: r for r in csv.DictReader(open(OUT / "sample_to_review_v2_claude.csv", encoding="utf-8-sig"))}
chk = {}
for stt in ("4", "8", "2"):
    k = smp[stt]["comparison_key"]
    chk[stt] = {"ten": names.get(k), "v2": smp[stt]["ma_loai_hang"], "v3": final[k].ma_loai_hang, "ly_do": final[k].ly_do}
metrics["mau_v2_ca_sai"] = chk
sm1 = {r["stt"]: r for r in csv.DictReader(open(OUT / "sample_to_review.csv", encoding="utf-8-sig")) if r["stt"]}
metrics["mau_v1_3_cap_sai"] = {s: {"ten": names.get(sm1[s]["product_key"]), "v3": final[sm1[s]["product_key"]].ma_loai_hang, "ly_do": final[sm1[s]["product_key"]].ly_do} for s in ("22", "29", "56")}
for k, v in chk.items():
    print("mẫu v2 stt", k, v)
for k, v in metrics["mau_v1_3_cap_sai"].items():
    print("mẫu v1 stt", k, v)
json.dump(metrics, open(OUT / "v3_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("xong")
