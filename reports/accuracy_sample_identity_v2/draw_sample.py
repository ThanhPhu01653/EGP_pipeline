"""Rút mẫu soát độ chính xác cho đợt sửa định danh A/B (15/11/2026). CHỈ ĐỌC Silver; không ghi PostgreSQL.

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/accuracy_sample_identity_v2/draw_sample.py
Seed cố định (SEED); cùng hai bộ Silver -> cùng mẫu (ứng viên sắp theo source_id trước khi rút). DuckDB 1GB, 1 luồng.

So sánh Silver run hiện hành (data/silver/equipments) với bản sao Silver trước đợt sửa
(data/silver_backup_20261031_222552_210629/equipments), ghép theo source_id:
  Tầng B: dòng identified có manufacturer_key đổi (do alias). 40 dòng từ cụm duyệt theo nhóm hoặc không nằm trong merge_review_v3,
          20 dòng từ cụm duyệt tay. Mỗi dòng chỉ thuộc một tầng; B rút trước, A rút sau và bỏ dòng đã chọn.
  Tầng A: 40 dòng identified có unit_compare đổi do bước A (đơn vị đếm tương đương theo giá).
"""
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

ROOT = project_root()
OUT = ROOT / "reports/accuracy_sample_identity_v2"
NEW_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
OLD_GLOB = (ROOT / "data/silver_backup_20261031_222552_210629/equipments/**/*.parquet").as_posix()
REVIEW = ROOT / "reports/identity_fix_sim/v3/merge_review_v3.csv"
CLUSTERS_V4B = ROOT / "reports/identity_fix_sim/v4b/B_clusters_v4b.csv"
SEED = 20261115
OLD_RUN = "20261031_222552_210629"
N_B_GROUP, N_B_HAND, N_A = 40, 20, 40
RX_NAME = re.compile(r"^(.*) \(([\d.]+)\)$")
NGUON_GROUP = "duyet_theo_nhom_15_11"


def parse_members(text):
    out = {}
    for part in text.split(" || "):
        m = RX_NAME.match(part.strip())
        out[m.group(1)] = int(m.group(2).replace(".", ""))
    return out


# ---- cụm duyệt: tên (key cũ) -> (cluster_id v3, nhóm duyệt). Không ghi tên người duyệt, chỉ nhãn nhóm.
key_review = {}
with open(REVIEW, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        label = "duyet_theo_nhom" if r["nguon_verdict"] == NGUON_GROUP else "duyet_tay"
        for name in parse_members(r["ten_hang (so_dong_identified)"]):
            assert name not in key_review, name
            key_review[name] = (int(r["cluster_id"]), label, r["verdict"])
# ---- cụm v4b: tên -> (số cụm, các tên) để cho người soát thấy các tên còn lại trong cụm
key_cluster = {}
with open(CLUSTERS_V4B, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        members = parse_members(r["ten_hang (so_dong)"])
        for name in members:
            key_cluster[name] = (int(r["cum"]), members)

con = duckdb.connect()
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
con.execute(f"""create view n as select source_id, equipment_name, manufacturer_raw, model_raw, model_loose, unit_raw, manufacturer_key, unit_compare,
    comparison_key, identity_tier, unit_price, transform_run_id from read_parquet('{NEW_GLOB}', union_by_name=true)""")
con.execute(f"""create view o as select source_id, manufacturer_key mk_cu, unit_compare uc_cu, identity_tier it_cu, transform_run_id run_cu
    from read_parquet('{OLD_GLOB}', union_by_name=true)""")
runs_new = [r[0] for r in con.execute("select distinct transform_run_id from n").fetchall()]
runs_old = [r[0] for r in con.execute("select distinct run_cu from o").fetchall()]
assert len(runs_new) == 1 and runs_old == [OLD_RUN], (runs_new, runs_old)
n_rows = con.execute("select count(*) from n join o using(source_id)").fetchone()[0]
assert n_rows == con.execute("select count(*) from n").fetchone()[0] == con.execute("select count(*) from o").fetchone()[0]
assert con.execute("select count(*) from n join o using(source_id) where n.identity_tier is distinct from o.it_cu").fetchone()[0] == 0

# ---- quần thể
b_pool = con.execute("""select n.source_id, o.mk_cu from n join o using(source_id)
    where n.identity_tier = 'identified' and n.manufacturer_key is distinct from o.mk_cu order by n.source_id""").fetchall()
a_pool = [r[0] for r in con.execute("""select n.source_id from n join o using(source_id)
    where n.identity_tier = 'identified' and n.unit_compare is distinct from o.uc_cu order by n.source_id""").fetchall()]
group_of = {sid: key_review.get(mk, (None, "ngoai_review", None))[1] for sid, mk in b_pool}
b_group_ids = [sid for sid, _ in b_pool if group_of[sid] in ("duyet_theo_nhom", "ngoai_review")]
b_hand_ids = [sid for sid, _ in b_pool if group_of[sid] == "duyet_tay"]

rng = random.Random(SEED)
pick_b_group = rng.sample(b_group_ids, N_B_GROUP)
pick_b_hand = rng.sample(b_hand_ids, N_B_HAND)
taken = set(pick_b_group) | set(pick_b_hand)
pick_a = rng.sample([s for s in a_pool if s not in taken], N_A)
strata = [("B_nhom", pick_b_group), ("B_tay", pick_b_hand), ("A_don_vi", pick_a)]
con.execute("create temp table smp(source_id varchar, tang varchar, thu_tu integer)")
con.executemany("insert into smp values (?,?,?)", [(sid, t, i) for t, ids in strata for i, sid in enumerate(ids)])

# ---- thông tin bổ sung: thống kê comparison_key mới (identified; trung vị chỉ tính don_gia > 0)
con.execute("""create temp table key_stats as
    select comparison_key, count(*) so_dong_key, median(unit_price) filter (where unit_price > 0) trung_vi_don_gia_key
    from n where identity_tier = 'identified' and comparison_key in (select comparison_key from n join smp using(source_id)) group by 1""")
rows = con.execute("""select s.tang, s.thu_tu, n.source_id, n.equipment_name, n.manufacturer_raw, o.mk_cu, n.manufacturer_key, n.model_raw, n.model_loose,
        n.unit_raw, o.uc_cu, n.unit_compare, n.unit_price, k.trung_vi_don_gia_key, k.so_dong_key, n.comparison_key
    from smp s join n using(source_id) join o using(source_id) left join key_stats k on k.comparison_key = n.comparison_key
    order by s.tang, s.thu_tu""").fetchall()

# bằng chứng giá cho tầng A: các đơn vị trong cùng (hãng mới, model_loose) trước bước A, kèm số dòng và trung vị giá
a_keys = sorted({(r[6], r[8]) for r in rows if r[0] == "A_don_vi"})
con.execute("create temp table ak(mk varchar, ml varchar)")
con.executemany("insert into ak values (?,?)", a_keys)
ev = {}
for mk, ml, uc, cnt, med in con.execute("""select n.manufacturer_key, n.model_loose, o.uc_cu, count(*), median(n.unit_price) filter (where n.unit_price > 0)
    from n join o using(source_id) join ak on ak.mk = n.manufacturer_key and ak.ml = n.model_loose
    where n.identity_tier = 'identified' group by 1,2,3 order by 4 desc, 3""").fetchall():
    ev.setdefault((mk, ml), []).append(f"{uc}: {cnt} dòng, trung vị {'' if med is None else f'{med:,.0f}'.replace(',', '.')}")


def fmt_price(v):
    return "" if v is None else f"{float(v):.2f}".rstrip("0").rstrip(".")


header = ["source_id", "tang", "nhom_duyet", "cum_v4b", "ten_hang_hoa", "manufacturer_raw", "manufacturer_key_cu", "manufacturer_key_moi", "model", "unit_raw",
          "unit_compare_cu", "unit_compare_moi", "don_gia", "trung_vi_don_gia_key_moi", "so_dong_key_moi", "cac_ten_khac_trong_cum", "bang_chung_gia_a", "dung_sai", "ghi_chu"]
out_rows = []
for tang, idx, sid, name, raw, mk_cu, mk_new, model_raw, ml, unit_raw, uc_cu, uc_new, price, med, cnt, ck in rows:
    cid, members = key_cluster.get(mk_new, (None, {}))
    others = [f"{k} ({v})" for k, v in sorted(members.items(), key=lambda kv: -kv[1]) if k not in (mk_new, mk_cu)][:4]
    is_b = tang.startswith("B")
    # Cột hãng cũ/mới và đơn vị cũ/mới luôn là giá trị thật của dòng; ở tầng B thường chỉ hãng đổi, ở tầng A chỉ đơn vị đổi (có thể cả hai).
    one_line = lambda text: " ".join(str(text or "").split())      # bỏ xuống dòng/khoảng trắng thừa trong ô văn bản để dễ đọc
    out_rows.append([sid, tang, group_of.get(sid, "") if is_b else "", cid or "" if is_b else "", one_line(name), one_line(raw), mk_cu, mk_new,
                     one_line(model_raw), one_line(unit_raw), uc_cu, uc_new, fmt_price(price), fmt_price(med), cnt or "",
                     " || ".join(others) if is_b else "", " | ".join(ev.get((mk_new, ml), [])) if tang == "A_don_vi" else "", "", ""])
with open(OUT / "sample_to_review.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(out_rows)

summary = {
    "seed": SEED, "silver_moi_run": runs_new[0], "silver_cu_run": OLD_RUN, "so_dong_ghep": n_rows,
    "quan_the": {"B_nhom (duyệt theo nhóm + ngoài review)": len(b_group_ids), "B_tay": len(b_hand_ids), "B_tong": len(b_pool), "A_don_vi": len(a_pool)},
    "quan_the_B_theo_nhom": {k: sum(1 for v in group_of.values() if v == k) for k in ("duyet_theo_nhom", "ngoai_review", "duyet_tay")},
    "rut": {"B_nhom": N_B_GROUP, "B_tay": N_B_HAND, "A_don_vi": N_A},
    "so_dong_mau": len(out_rows),
    "tang_A_mau_cung_thuoc_quan_the_B (thông tin; không trùng dòng đã rút)": len(set(pick_a) & set(group_of)),
    "md5_sample_to_review": hashlib.md5((OUT / "sample_to_review.csv").read_bytes()).hexdigest(),
}
(OUT / "draw_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
