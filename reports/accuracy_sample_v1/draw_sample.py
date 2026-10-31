"""Rút mẫu kiểm tra độ chính xác (tầng 4) từ Silver run 20261031_112520_812384. Chỉ đọc Silver.
Chạy: cd /project && .venv-docker/bin/python reports/accuracy_sample_v1/draw_sample.py
Seed cố định; cùng Silver -> cùng mẫu (ứng viên sắp theo source_id trước khi rút)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random
from pathlib import Path
import duckdb
SEED = 20261031
RUN = "20261031_112520_812384"
OUT = project_root() / "reports/accuracy_sample_v1"
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
assert con.execute("select count(distinct transform_run_id), min(transform_run_id) from s").fetchone() == (1, RUN)
O1B = "origin_reason like '%(O1b)%'"
OLD_ORIGIN_RULES = ("origin_manufacturer_suffix_v2", "origin_country_first_v1", "origin_organization_tail_v1", "origin_simple_structure_v1")
# (tên tầng, điều kiện SQL, số dòng)
STRATA = [
    ("A_identified_bat_ky", "identity_tier='identified'", 60),
    ("B_identified_alias_hang", "identity_tier='identified' and manufacturer_rule='manufacturer_alias_v1'", 30),
    ("C1_nhan_xuat_xu_O1", f"origin_rule='origin_labeled_v1' and not coalesce({O1B},false)", 10),
    ("C2_nhan_xuat_xu_O1b", f"origin_rule='origin_labeled_v1' and coalesce({O1B},false)", 10),
    ("D_quy_cach_package_parsed", "unit_status='package_parsed'", 20),
    ("E_extracted_single_rule_cu", "origin_status='extracted_single' and origin_rule in (%s)" % ",".join(f"'{r}'" for r in OLD_ORIGIN_RULES), 20),
]
rng = random.Random(SEED)
chosen, picked, pools = {}, set(), {}
for name, cond, n in STRATA:
    ids = [r[0] for r in con.execute(f"select source_id from s where {cond} order by source_id").fetchall()]
    pools[name] = len(ids)
    avail = [i for i in ids if i not in picked]      # mỗi dòng chỉ thuộc 1 tầng (không rút trùng)
    pick = rng.sample(avail, n)
    picked.update(pick); chosen[name] = pick
con.execute("create temp table smp(source_id varchar, tang varchar)")
con.executemany("insert into smp values (?,?)", [(i, t) for t, ids in chosen.items() for i in ids])
cols = """source_id, equipment_name, manufacturer_raw, model_raw, unit_raw, origin_raw, manufacturer_key, model_match_key,
 unit_compare, origin_standard, comparison_key, manufacturer_rule, origin_rule, unit_status, identity_tier"""
rows = con.execute(f"select tang, {cols} from s join smp using(source_id) order by tang, source_id").fetchall()
keys = sorted({r[11] for r in rows if r[11]})
con.execute("create temp table k(ck varchar)"); con.executemany("insert into k values (?)", [(k,) for k in keys])
peers = {}
for ck, sid, name, mf, price in con.execute("""select comparison_key, source_id, equipment_name, manufacturer_raw, unit_price
   from s join k on s.comparison_key=k.ck order by comparison_key, source_id""").fetchall():
    peers.setdefault(ck, []).append((sid, name, mf, price))
hdr = ["id", "tang_mau", "tenThietBi", "hangSanXuat_goc", "kyMaHieu_goc", "donViTinh_goc", "xuatXu_goc", "manufacturer_key",
       "model_match_key", "unit_compare", "origin_standard", "comparison_key", "manufacturer_rule", "origin_rule", "unit_status",
       "identity_tier", "so_dong_cung_key"]
for i in (1, 2, 3): hdr += [f"cung_key_{i}_tenThietBi", f"cung_key_{i}_hang_goc", f"cung_key_{i}_donGia"]
hdr += ["hang_dung", "don_vi_dung", "xuat_xu_dung", "nhom_dong_nhat", "ghi_chu"]
out = []
for r in rows:
    tang, sid, name, mf, model, unit, ori, mk, mmk, uc, os_, ck, mr, orl, us, tier = r
    row = [sid, tang, name, mf, model, unit, ori, mk, mmk, uc, os_, ck, mr, orl, us, tier]
    others = [p for p in peers.get(ck, []) if p[0] != sid] if ck else []
    row.append(len(others) + 1 if ck else 0)
    pk = random.Random(f"{SEED}:{sid}").sample(others, min(3, len(others)))
    for i in range(3):
        row += [pk[i][1], pk[i][2], (format(pk[i][3].normalize(), 'f') if pk[i][3] is not None else '')] if i < len(pk) else ["", "", ""]
    out.append(row + ["", "", "", "", ""])
with open(OUT / "sample_to_review.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(out)
stats = {"seed": SEED, "run": RUN, "pool_size": pools, "drawn": {t: len(v) for t, v in chosen.items()}, "total": len(out),
         "rows_without_comparison_key": sum(1 for r in out if not r[11]),
         "rows_key_group_size_1": sum(1 for r in out if r[16] == 1)}
json.dump(stats, open(OUT / "draw_summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
