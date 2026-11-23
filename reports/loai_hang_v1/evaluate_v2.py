"""Mô phỏng bộ luật HỌ + TRỤC (chỉ đọc Silver, không ghi Gold): gán loại hàng cho sản phẩm bằng tên hiển thị, so với bản nháp, kiểm 3 cặp sai,
sinh review_queue.csv (kiểm tra đồng nhất giá), sample_to_review_v2.csv, display_name_review.csv. Cần chạy build_display_table.py trước.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v2.py"""
import csv
import collections
import math
import random
from common import *
from loai_hang import default_catalog, norm
from display_names import main_words, share_main_word

cat = default_catalog(ROOT)
con = connect()
prods = con.execute("""select p.comparison_key, p.ten_thiet_bi, p2.ten_hien_thi, p.base_unit, p.n_rows, p.n_clean, p.manufacturer_key
                       from prod p join prod2 p2 using (comparison_key)""").fetchall()
R = {}
for k, old_name, name, unit, nr, nc, mk in prods:
    R[k] = cat.classify(name or old_name)
con.execute("drop table if exists assign2")
con.execute("create table assign2(comparison_key varchar, ma_loai_hang varchar, ten_loai_hang varchar, nhom_hang varchar, ma_ho varchar, ly_do varchar, n_ho int)")
import pyarrow as pa
_c = list(zip(*[(k, r.ma_loai_hang, r.ten_loai_hang, r.nhom_hang, r.ma_ho, r.ly_do, r.n_ho) for k, r in R.items()]))
con.register("assign2_arrow", pa.table({n: pa.array(list(v), type=(pa.int32() if n == "n_ho" else pa.string())) for n, v in zip(["comparison_key", "ma_loai_hang", "ten_loai_hang", "nhom_hang", "ma_ho", "ly_do", "n_ho"], _c)}))
con.execute("insert into assign2 select * from assign2_arrow")
print("classified", len(R), flush=True)

tot = con.execute("select count(*), sum(n_rows), sum(n_clean) from prod").fetchone()
asg = con.execute("select count(*), sum(n_rows), sum(n_clean) from assign2 a join prod using(comparison_key) where ma_loai_hang is not null").fetchone()
old = con.execute("select count(*), sum(n_rows), sum(n_clean) from assign a join prod using(comparison_key)").fetchone()
oldwu = con.execute("select count(*), sum(n_rows), sum(n_clean) from wrongunit w").fetchone()
n_loai = con.execute("select count(distinct ma_loai_hang) from assign2").fetchone()[0]
n_ho = con.execute("select count(distinct ma_ho) from assign2 where ma_loai_hang is not null").fetchone()[0]
reasons = con.execute("select coalesce(split_part(ly_do, ':', 1), 'gan') r, count(*), sum(n_rows) from assign2 join prod using (comparison_key) group by 1 order by 2 desc").fetchall()

cross = {}
for r in csv.DictReader(open(OUT / "crosswalk_draft_to_new.csv", encoding="utf-8-sig")):
    cross[r["ma_luat_nhap"]] = r["ma_loai_hang_moi"]
oldmap = dict(con.execute("select comparison_key, ma from assign").fetchall())
wumap = dict(con.execute("select comparison_key, ma from wrongunit").fetchall())
change = collections.Counter(); change_ex = collections.defaultdict(list)
for k, o in oldmap.items():
    new = R[k].ma_loai_hang
    want = cross.get(o, "")
    if new == want and new: c = "giu_nguyen"
    elif new is None: c = "thanh_khong_gan:" + (R[k].ly_do or "").split(":")[0]
    elif not want: c = "sang_loai_khac(luat_cu_da_bo)"
    else: c = "doi_loai_hang"
    change[c] += 1
    if c != "giu_nguyen" and len(change_ex[c]) < 400: change_ex[c].append((k, o, new))
new_from_wu = sum(1 for k in wumap if R[k].ma_loai_hang)
new_other = sum(1 for k, r in R.items() if r.ma_loai_hang and k not in oldmap and k not in wumap)

# --- 3 cặp sai ---
sm = {r["stt"]: r for r in csv.DictReader(open(OUT / "sample_to_review.csv", encoding="utf-8-sig")) if r["stt"]}
# --- review queue (C) ---
rows = con.execute("""select a.ma_loai_hang, f.base_unit, f.comparison_key, f.price_per_base_unit::double price
                      from fact f join assign2 a using(comparison_key)
                      where a.ma_loai_hang is not null and f.price_flag='none' and f.price_per_base_unit > 0 and f.base_unit is not null""").fetchall()
groups = collections.defaultdict(list)
for m, u, k, p in rows:
    groups[(m, u)].append((k, p))


def q(sorted_v, p):
    i = (len(sorted_v) - 1) * p; lo = int(math.floor(i)); hi = int(math.ceil(i))
    return sorted_v[lo] + (sorted_v[hi] - sorted_v[lo]) * (i - lo)


names = {k: n for k, n in con.execute("select comparison_key, ten_hien_thi from prod2").fetchall()}
stats = []
for (m, u), lst in groups.items():
    if len(lst) < 10: continue
    v = sorted(p for _, p in lst)
    p25, med, p75 = q(v, .25), q(v, .5), q(v, .75)
    stats.append(dict(ma=m, unit=u, n=len(lst), n_sp=len({k for k, _ in lst}), p25=p25, med=med, p75=p75, ratio=p75 / p25 if p25 > 0 else float("inf"), lst=lst))
ratios = sorted(s["ratio"] for s in stats)
lr = sorted(math.log10(r) for r in ratios if r != float("inf"))
q1, q3 = q(lr, .25), q(lr, .75)
fence = 10 ** (q3 + 1.5 * (q3 - q1))        # rào Tukey trên thang log
p90, p95 = 10 ** q(lr, .9), 10 ** q(lr, .95)
THRESH = max(fence, 5.0)                      # không đặt dưới 5 lần dù phân bố hẹp
queue = [s for s in stats if s["ratio"] >= THRESH]
queue.sort(key=lambda s: -s["ratio"])
with open(OUT / "review_queue.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ma_loai_hang", "ten_loai_hang", "don_vi_goc", "so_dong_sach", "so_san_pham", "p25", "trung_vi", "p75", "ty_so_p75_p25", "5_ten_dau_gia_thap", "5_ten_dau_gia_cao", "duyet", "ghi_chu"])
    tn = dict(con.execute("select distinct ma_loai_hang, ten_loai_hang from assign2 where ma_loai_hang is not null").fetchall())
    for s in queue:
        per = collections.defaultdict(list)
        for k, p in s["lst"]: per[k].append(p)
        med_k = sorted(((sorted(v)[len(v) // 2], k) for k, v in per.items()))
        lo = [names[k] for _, k in med_k[:5]]; hi = [names[k] for _, k in med_k[::-1][:5]]
        w.writerow([s["ma"], tn.get(s["ma"], ""), s["unit"], s["n"], s["n_sp"], round(s["p25"], 2), round(s["med"], 2), round(s["p75"], 2), round(s["ratio"], 2),
                    " || ".join(x.replace("\n", " ")[:90] for x in lo), " || ".join(x.replace("\n", " ")[:90] for x in hi), "", ""])

# --- mẫu v2 ---
rng = random.Random(20261124)
used = {r["product_key"] for r in sm.values() if r.get("product_key")}
info = {k: (n, nr, mk, u) for k, n, nr, mk, u in con.execute("select comparison_key, ten_hien_thi, n_rows, manufacturer_key, base_unit from prod join prod2 using(comparison_key)").fetchall()}
by_loai = collections.defaultdict(list)
for k, r in R.items():
    if r.ma_loai_hang and k not in used: by_loai[r.ma_loai_hang].append(k)
picked = rng.sample(sorted(by_loai), 20)
with open(OUT / "sample_to_review_v2.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["stt", "ma_loai_hang", "ten_loai_hang", "ten_san_pham", "hang", "don_vi_goc_san_pham", "so_dong", "comparison_key", "dung_sai", "ghi_chu"])
    for i, m in enumerate(picked, 1):
        k = rng.choice(sorted(by_loai[m])); n, nr, mk, u = info[k]
        w.writerow([i, m, R[k].ten_loai_hang, n.replace("\n", " ")[:200], mk, u, nr, k, "", ""])

# --- display_name_review ---
dn = con.execute("select p2.comparison_key, p2.ten_cu, p2.ten_hien_thi, p.n_rows from prod2 p2 join prod p using(comparison_key)").fetchall()
bad = [(k, o, n, nr) for k, o, n, nr in dn if o and n and not share_main_word(o, n)]
bad.sort(key=lambda r: -r[3])
with open(OUT / "display_name_review.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["comparison_key", "so_dong", "ten_cu_nhieu_nhat", "ten_hien_thi_moi", "duyet", "ghi_chu"])
    for k, o, n, nr in bad:
        w.writerow([k, nr, o.replace("\n", " ")[:200], n[:200], "", ""])

# --- báo cáo ---
L = []
P = lambda s="": (L.append(s), print(s))
P("# Mô phỏng bộ luật HỌ HÀNG + TRỤC (chỉ đọc, không ghi Gold)\n")
P(f"Bộ luật: {len(cat.families)} họ, {sum(len(f.axes) for f in cat.families)} trục; sinh {n_loai} loại hàng (họ × giá trị trục) có sản phẩm. Phân loại theo TÊN HIỂN THỊ (đã làm sạch), không theo tên gốc nhiều nhất.")
P(f"- Sản phẩm identified: {tot[0]:,}; dòng identified: {tot[1]:,}; dòng sạch: {tot[2]:,}.")
P(f"- SAU: gán loại hàng {asg[0]:,} sản phẩm ({100*asg[0]/tot[0]:.2f}%), {asg[1]:,} dòng identified ({100*asg[1]/tot[1]:.2f}%), {asg[2]:,} dòng sạch ({100*asg[2]/tot[2]:.2f}%).")
P(f"- TRƯỚC (bản nháp, chỉ gán khi khớp đơn vị gốc): {old[0]:,} sản phẩm, {old[1]:,} dòng identified ({100*old[1]/tot[1]:.2f}%), {old[2]:,} dòng sạch. Khớp tên khác đơn vị (nháp không gán): {oldwu[0]:,} sản phẩm, {oldwu[1]:,} dòng.")
P(f"- Chênh độ phủ dòng identified: {100*asg[1]/tot[1] - 100*old[1]/tot[1]:+.2f} điểm phần trăm (điều kiện dừng: giảm quá 3 điểm).")
P(f"- Sản phẩm gán sau: từ bản nháp {sum(1 for k in oldmap if R[k].ma_loai_hang):,}/{len(oldmap):,}; từ nhóm 'khớp tên khác đơn vị' (quyết định 4): {new_from_wu:,}/{len(wumap):,}; mới hẳn: {new_other:,}.")
P("- Sản phẩm của bản nháp so với luật mới (qua crosswalk): " + "; ".join(f"{c} {n:,}" for c, n in change.most_common()))
P("- Lý do không gán (số sản phẩm / dòng): " + "; ".join(f"{r} {n:,}/{d:,}" for r, n, d in reasons))
P("\n## 3 cặp sai của mẫu v1\n\n| stt | tên sản phẩm | trước | sau |\n|---|---|---|---|")
for s in ("22", "29", "56"):
    r = sm[s]; k = r["product_key"]
    nr = R[k]
    P(f"| {s} | {names.get(k, r['ten_san_pham'])[:70]} | {r['ma_loai_hang']} | {nr.ma_loai_hang or 'không gán (' + str(nr.ly_do) + ')'} |")
P("\n## Kiểm tra đồng nhất giá (review_queue)\n")
P(f"- {len(stats)} cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch (mọi thời gian trong Silver). Tỷ số P75/P25: trung vị {10**q(lr,.5):.2f}, P90 {p90:.2f}, P95 {p95:.2f}.")
P(f"- Ngưỡng đề xuất = max(rào Tukey trên thang log = P75·(P75/P25)^1,5 của phân bố tỷ số = {fence:.2f}; 5) = {THRESH:.2f}. Lý do: tỷ số của mọi cặp tuân theo phân bố lệch phải; rào Tukey chỉ bắt các cặp nằm ngoài vùng bình thường của CHÍNH bộ luật, không cần đoán ngưỡng; sàn 5 để không đưa vào hàng đợi các cặp chỉ hơi rộng.")
P(f"- {len(queue)} cặp vào review_queue.csv (kèm 5 tên ở hai đầu theo trung vị giá của từng sản phẩm). Top 10:")
for s in queue[:10]:
    P(f"  - {s['ma']} [{s['unit']}] n={s['n']:,} P25={s['p25']:,.0f} P75={s['p75']:,.0f} tỷ số {s['ratio']:.1f}")
P(f"\n- display_name_review.csv: {len(bad):,} sản phẩm có tên hiển thị mới không chung từ chính nào với tên cũ (chưa tự sửa).")
(OUT / "loai_hang_sim_v2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
