"""Mẫu soát 60 cặp (sản phẩm -> loại hàng): 30 từ nhóm loại hàng LỚN (20 loại nhiều dòng sạch nhất) + 30 từ nhóm NHỎ (các loại còn lại), seed cố định.
Mỗi loại hàng lớn được 1-2 cặp, mỗi loại hàng nhỏ <= 1 cặp. Cột dung_sai để trống (Đ/S/?), ghi_chu để trống. UTF-8 có BOM."""
import csv, random, collections
from common import *
from engine import load_rules
rules = {r.code: r for r in load_rules(ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv")}
con = connect(True)
cnt = dict(con.execute("select a.ma, sum(p.n_clean) from assign a join prod p using(comparison_key) group by 1").fetchall())
order = sorted(cnt, key=lambda m: -cnt[m]); big = order[:20]; small = [m for m in order[20:] if cnt[m] > 0]
rnd = random.Random(SEED)
def pick(ma):
    rows = con.execute("select p.comparison_key, p.ten_thiet_bi, p.manufacturer_key, p.base_unit, p.n_rows from assign a join prod p using(comparison_key) where a.ma=? order by p.comparison_key", [ma]).fetchall()
    return rnd.choice(rows)
out = []
def add(ma, tang):
    k, n, h, u, nr = pick(ma)
    out.append(dict(stt=0, tang=tang, ma_loai_hang=ma, ten_loai_hang=rules[ma].name, ten_san_pham=n, hang=h, don_vi_goc_san_pham=u, don_vi_goc_luat=rules[ma].row["don_vi_goc"], so_dong=nr, product_key=k, dung_sai="", ghi_chu=""))
for ma in big: add(ma, "lon")
for ma in rnd.sample(big, 10): add(ma, "lon")      # 10 cặp thứ hai ở loại lớn (có thể trùng sản phẩm; loại trùng ở dưới)
for ma in rnd.sample(small, 30): add(ma, "nho")
seen = set(); final = []
for r in out:
    if r["product_key"] in seen: continue
    seen.add(r["product_key"]); final.append(r)
# nếu còn thiếu do trùng, bù từ loại nhỏ
while len(final) < 60:
    ma = rnd.choice(small); k, n, h, u, nr = pick(ma)
    if k in seen: continue
    seen.add(k); final.append(dict(stt=0, tang="nho", ma_loai_hang=ma, ten_loai_hang=rules[ma].name, ten_san_pham=n, hang=h, don_vi_goc_san_pham=u, don_vi_goc_luat=rules[ma].row["don_vi_goc"], so_dong=nr, product_key=k, dung_sai="", ghi_chu=""))
final = final[:60]; rnd.shuffle(final)
for i, r in enumerate(final, 1): r["stt"] = i
(OUT / "sample_to_review.csv").parent.mkdir(exist_ok=True)
with open(OUT / "sample_to_review.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(final[0])); w.writeheader(); w.writerows(final)
print(len(final), "cặp;", collections.Counter(r["tang"] for r in final), "loại hàng khác nhau:", len({r["ma_loai_hang"] for r in final}))
