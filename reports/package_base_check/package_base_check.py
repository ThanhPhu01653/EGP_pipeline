"""Kiểm chứng giả định quy đổi quy cách (CHỈ ĐỌC Silver run 20261031_112520_812384).
Chạy: cd /project && .venv-docker/bin/python reports/package_base_check/package_base_check.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, math, random
from pathlib import Path
import duckdb
OUT = project_root() / "reports/package_base_check"; RUN = None; SEED = 20261031
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
_n, RUN = con.execute("select count(distinct transform_run_id), min(transform_run_id) from s").fetchone(); assert _n == 1
tot = con.execute("select count(*) from s where unit_status='package_parsed'").fetchone()[0]
usable = con.execute("select count(*) from s where unit_status='package_parsed' and manufacturer_key is not null and model_match_key is not null and unit_price>0").fetchone()[0]
con.execute("""create table pk as select manufacturer_key mk, model_match_key mm, package_unit pu, package_content_amount amt, package_content_unit cu,
   count(*) n_pkg, median(unit_price) med_pkg from s where unit_status='package_parsed' and manufacturer_key is not null and model_match_key is not null and unit_price>0 and package_content_amount>0 group by 1,2,3,4,5""")
# dòng đơn vị nội dung: unit_standard = đúng content_unit, đơn vị đã chuẩn hóa (accepted/mapped), cùng hãng+model
con.execute("""create table ct as select manufacturer_key mk, model_match_key mm, unit_standard cu, count(*) n_ct, median(unit_price) med_ct
   from s where unit_status in ('accepted','mapped') and manufacturer_key is not null and model_match_key is not null and unit_price>0 group by 1,2,3""")
rows = con.execute("""select pk.mk, pk.mm, pk.pu, pk.amt, pk.cu, pk.n_pkg, pk.med_pkg, ct.n_ct, ct.med_ct, pk.med_pkg/ct.med_ct ratio
   from pk join ct on pk.mk=ct.mk and pk.mm=ct.mm and pk.cu=ct.cu order by 1,2,3,4""").fetchall()
groups_pk = con.execute("select count(*) from pk").fetchone()[0]
hdr = ["manufacturer_key", "model_match_key", "package_unit", "amount", "content_unit", "n_dong_quy_cach", "trung_vi_gia_quy_cach", "n_dong_don_vi_noi_dung", "trung_vi_gia_don_vi_noi_dung", "ty_le", "ty_le_chia_amount"]
def cls(r_over_a, ratio):
    if 0.7 <= r_over_a <= 1.43: return "≈1: donGia dòng quy cách là giá cả bao (ratio ≈ amount)"
    if 0.7 <= ratio <= 1.43: return "≈1/amount: donGia dòng quy cách là giá một đơn vị nội dung (ratio ≈ 1)"
    if ratio < 0.7 * 1 and r_over_a < 0.7: return "khác (ratio < 1 và < amount)"
    return "khác (không khớp 2 mô hình)"
out = []
for mk, mm, pu, amt, cu, n1, m1, n2, m2, ratio in rows:
    ra = ratio / amt; out.append([mk, mm, pu, amt, cu, n1, float(m1), n2, float(m2), float(ratio), float(ra)])
with open(OUT / "groups_all.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr + ["phan_loai"]); [w.writerow(r + [cls(r[10], r[9])]) for r in out]
from collections import Counter
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
def summarize(sub):
    if not sub: return {}
    ra = [r[10] for r in sub]; rt = [r[9] for r in sub]
    return {"so_nhom": len(sub), "trung_vi_ty_le": q(rt, .5), "p25_ty_le": q(rt, .25), "p75_ty_le": q(rt, .75), "trung_vi_ty_le/amount": q(ra, .5), "p25": q(ra, .25), "p75": q(ra, .75),
            "phan_loai": dict(Counter(cls(r[10], r[9]) for r in sub))}
S = {"run": RUN, "dong_package_parsed": tot, "dong_dung_duoc(hang+model+gia>0)": usable, "nhom_quy_cach_(hang,model,package,amount,content_unit)": groups_pk, "nhom_co_dong_don_vi_noi_dung": len(out),
     "so_cap_(hang,model)_khac_nhau": len({(r[0], r[1]) for r in out}), "tong": summarize(out), "theo_content_unit": {cu: summarize([r for r in out if r[4] == cu]) for cu in sorted({r[4] for r in out})}}
# phân bố ty_le/amount theo khoảng log10
bins = [("<0,01", 0, .01), ("0,01–0,1", .01, .1), ("0,1–0,5", .1, .5), ("0,5–0,7", .5, .7), ("0,7–1,43 (≈1)", .7, 1.43), ("1,43–2", 1.43, 2), ("2–10", 2, 10), ("10–100", 10, 100), (">=100", 100, 1e18)]
dist = []
for name, lo, hi in bins:
    dist.append([name, sum(1 for r in out if lo <= r[10] < hi)])
with open(OUT / "distribution_ratio_over_amount.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["khoang_ty_le/amount", "so_nhom"]); w.writerows(dist)
dist2 = []
for name, lo, hi in bins:
    dist2.append([name, sum(1 for r in out if lo <= r[9] < hi)])
with open(OUT / "distribution_ratio.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["khoang_ty_le (trung vi gia quy cach / trung vi gia don vi noi dung)", "so_nhom"]); w.writerows(dist2)
S["phan_bo_ty_le/amount"] = dict(dist); S["phan_bo_ty_le"] = dict(dist2)
# 20 nhóm mẫu (ưu tiên nhóm có >= 3 dòng mỗi phía để trung vị có nghĩa; nếu thiếu thì lấy thêm)
good = [r for r in out if r[5] >= 3 and r[7] >= 3]
S["nhom_>=3_dong_moi_phia"] = len(good); S["tong_>=3_dong_moi_phia"] = summarize(good)
rng = random.Random(SEED); pool = good if len(good) >= 20 else out
sample = rng.sample(pool, min(20, len(pool)))
with open(OUT / "sample_20_groups.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr + ["phan_loai"]); [w.writerow(r + [cls(r[10], r[9])]) for r in sample]
json.dump(S, open(OUT / "summary.json", "w", ensure_ascii=False and None) if False else open(OUT / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False, indent=1)[:6000])
