"""Đo mục 1c TRƯỚC khi nối quy tắc nhãn hãng vào manufacturer_key (chỉ đọc Silver run 20261031_112520_812384)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import sys, csv, json
import duckdb
from equipment_normalization import identity as idn
idn.load_rules()
OUT = (project_root() / "reports/silver_final").as_posix() + "/"
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
rows = con.execute("select manufacturer, manufacturer_key, manufacturer_status, count(*) n from s where manufacturer is not null group by 1,2,3").fetchall()
changed = []; steps_ct = {"label": [0, 0], "owner": [0, 0]}
for m, k, st, n in rows:
    folded = idn._clean_text(m)
    new_text, steps = idn.strip_manufacturer_labels(folded)
    if not steps: continue
    nk = idn.manufacturer_key(new_text)
    for s_ in set(steps): steps_ct[s_][0] += 1; steps_ct[s_][1] += n
    changed.append((n, m, steps, k, nk["manufacturer_key"], st, nk["manufacturer_status"]))
changed.sort(reverse=True)
tot_rows = sum(c[0] for c in changed); diff = [c for c in changed if c[3] != c[4]]
old_keys = {c[3] for c in changed}; new_keys = {c[4] for c in changed}
res = {"gia_tri_bi_anh_huong": len(changed), "dong_bi_anh_huong": tot_rows, "dong_doi_key": sum(c[0] for c in diff), "key_cu_bi_anh_huong": len(old_keys), "key_moi": len(new_keys),
       "theo_buoc": steps_ct, "status_doi": {f"{c[5]}->{c[6]}": 0 for c in diff}}
for c in diff: res["status_doi"][f"{c[5]}->{c[6]}"] += c[0]
print(json.dumps(res, ensure_ascii=False, indent=1))
with open(OUT + "1c_top30_nhan_hang.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["so_dong", "gia_tri_goc(da_lam_sach)", "buoc", "key_cu", "key_moi", "status_cu", "status_moi"])
    for c in changed[:30]: w.writerow([c[0], c[1], "+".join(c[2]), c[3], c[4], c[5], c[6]])
with open(OUT + "1c_tat_ca_gia_tri_bi_anh_huong.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["so_dong", "gia_tri_goc(da_lam_sach)", "buoc", "key_cu", "key_moi", "status_cu", "status_moi"])
    for c in changed: w.writerow([c[0], c[1], "+".join(c[2]), c[3], c[4], c[5], c[6]])
for c in changed[:30]: print(c[0], "|", c[1][:90], "|", "+".join(c[2]), "|", c[3][:40], "->", c[4], c[6])
# kiểm tra bắt nhầm: giá trị sau bỏ nhãn trông như tên công ty thật? liệt kê key mới ngắn/lạ
print("key moi ngan (<4 ky tu) hoac None:", [(c[1][:60], c[4]) for c in changed if not c[4] or len(c[4]) < 4][:15])
