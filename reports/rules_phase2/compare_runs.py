"""So Silver mới (pha 2) với run mốc 20261123_125221_299319: (a) mọi cột, đếm dòng khác; (b) mọi dòng khác về manufacturer_key / model_status / comparison_key phải quy được về
một mục 2, 3a, 3b, 4, 6a, 6b của pha 2 (theo giá trị hãng/model đã dự báo ở attribution_predicted.csv; cascade đơn vị tương đương qua cùng nhóm (hãng, model_loose));
(c) báo identified %, số comparison_key, % dòng nằm trong key >= 10 dòng, key >= 100, 'Chưa phân loại'. Ghi compare_runs.json, compare_runs_rows.csv, compare_runs.md.
Dòng khác KHÔNG quy được -> in 'KHONG_QUY_DUOC' và thoát mã 3 (dừng, báo; không ép cho khớp)."""
import json
import sys
from collections import Counter, defaultdict

import duckdb

from common import *

NEW_RUN = sys.argv[1] if len(sys.argv) > 1 else None
con = duckdb.connect()
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
con.execute(f"create view b as select * from read_parquet('{BASE_DIR.as_posix()}/**/*.parquet', union_by_name=true)")
con.execute(f"create view n as select * from read_parquet('{NEW_DIR.as_posix()}/**/*.parquet', union_by_name=true)")
runs = con.execute("select list(distinct transform_run_id) from n").fetchone()[0]
assert len(runs) == 1 and runs[0] != BASE_RUN, f"Silver mới phải đúng một run khác run mốc: {runs}"
NEW_RUN = runs[0]
print("run mốc:", BASE_RUN, "| run mới:", NEW_RUN, flush=True)

tot_b, tot_n = con.execute("select count(*) from b").fetchone()[0], con.execute("select count(*) from n").fetchone()[0]
assert tot_b == tot_n, (tot_b, tot_n)
ids = con.execute("select count(*) from b join n using(source_id)").fetchone()[0]
assert ids == tot_b, "tập source_id khác nhau"

# (c) chỉ số tổng
def metrics(view):
    r = {}
    r["so_dong"] = con.execute(f"select count(*) from {view}").fetchone()[0]
    r["identified"] = con.execute(f"select count(*) from {view} where identity_tier='identified'").fetchone()[0]
    r["identified_%"] = round(100 * r["identified"] / r["so_dong"], 4)
    r["so_comparison_key"] = con.execute(f"select count(distinct comparison_key) from {view}").fetchone()[0]
    sizes = con.execute(f"select count(*) c from {view} where comparison_key is not null group by comparison_key").fetchall()
    sz = [c for (c,) in sizes]
    r["dong_trong_key_>=10"] = sum(c for c in sz if c >= 10)
    r["%_dong_trong_key_>=10 (tren tong dong)"] = round(100 * r["dong_trong_key_>=10"] / r["so_dong"], 4)
    r["%_dong_trong_key_>=10 (tren dong identified)"] = round(100 * r["dong_trong_key_>=10"] / r["identified"], 4)
    r["so_key_>=10"] = sum(1 for c in sz if c >= 10)
    r["so_key_>=100"] = sum(1 for c in sz if c >= 100)
    r["chua_phan_loai_%"] = round(100 * con.execute(f"select count(*) from {view} where product_group_l1 = 'Chưa phân loại' or product_group_l2 = 'Chưa phân loại'").fetchone()[0] / r["so_dong"], 4)
    r["so_manufacturer_key"] = con.execute(f"select count(distinct manufacturer_key) from {view}").fetchone()[0]
    return r


mb, mn = metrics("b"), metrics("n")
print(json.dumps({"moc": mb, "moi": mn}, ensure_ascii=False, indent=1), flush=True)

# (a) mọi cột
cols = [r[0] for r in con.execute("describe b").fetchall() if r[0] not in ("source_id",)]
diff_cols = {}
for i in range(0, len(cols), 10):
    chunk = cols[i:i + 10]
    sel = ", ".join(f"sum(case when b.\"{c}\" is distinct from n.\"{c}\" then 1 else 0 end)" for c in chunk)
    vals = con.execute(f"select {sel} from b join n using(source_id)").fetchone()
    diff_cols.update({c: int(v) for c, v in zip(chunk, vals)})
diff_cols = {c: v for c, v in diff_cols.items() if v}
print("cột có dòng khác:", diff_cols, flush=True)

# (b) quy khác biệt
pred = read_csv(OUT / "attribution_predicted.csv")
item_of = {("hang", r["gia_tri"]): r["muc"] for r in pred if r["cot"] == "hang"}
item_of_model = {("model", r["gia_tri"]): r["muc"] for r in pred if r["cot"] == "model"}
# giá trị đã bị cắt 150 ký tự trong CSV dự báo: so theo tiền tố 150 ký tự (đã thay \n bằng khoảng trắng)
norm = lambda v: (v or "")[:150].replace("\n", " ")  # noqa: E731
rows = con.execute("""select b.source_id, b.manufacturer, b.model, b.manufacturer_key, n.manufacturer_key, b.manufacturer_status, n.manufacturer_status, b.model_status, n.model_status,
                             b.model_loose, n.model_loose, b.comparison_key, n.comparison_key, b.unit_compare, n.unit_compare, b.identity_tier, n.identity_tier
                      from b join n using(source_id)
                      where b.manufacturer_key is distinct from n.manufacturer_key or b.manufacturer_status is distinct from n.manufacturer_status or b.model_status is distinct from n.model_status
                         or b.comparison_key is distinct from n.comparison_key or b.model_loose is distinct from n.model_loose""").fetchall()
print("dòng khác (hãng/model/comparison_key):", len(rows), flush=True)
touched_groups = defaultdict(set)      # nhóm (hãng_key, model_loose) mới/cũ có dòng quy được -> mục
labelled = []
for r in rows:
    sid, man, mod, bk, nk, bms, nms, bs, ns, bml, nml, bc, nc, buc, nuc, bt, nt = r
    items = set()
    if (bk, bms) != (nk, nms):
        items.add(item_of.get(("hang", norm(man)), "KHONG_QUY_DUOC"))
    if bs != ns:
        items.add(item_of_model.get(("model", norm(mod)), "KHONG_QUY_DUOC"))
    labelled.append([r, items])
    if items and "KHONG_QUY_DUOC" not in items:
        for it in items:
            touched_groups[(bk, bml)].add(it)
            touched_groups[(nk, nml)].add(it)
unattr = []
by_item = Counter()
by_item_identified = Counter()
out_rows = []
for r, items in labelled:
    sid, man, mod, bk, nk, bms, nms, bs, ns, bml, nml, bc, nc, buc, nuc, bt, nt = r
    if not items:
        # chỉ comparison_key/model_loose đổi mà hãng, model của dòng không đổi: cascade do cùng nhóm (hãng, model_loose) có dòng đã quy được (gộp key kéo theo đơn vị tương đương)
        its = touched_groups.get((bk, bml), set()) | touched_groups.get((nk, nml), set())
        items = {"cascade_don_vi_tuong_duong:" + "+".join(sorted(x.split("_")[0] for x in its))} if its else {"KHONG_QUY_DUOC"}
    label = "+".join(sorted(items))
    if "KHONG_QUY_DUOC" in label:
        unattr.append(r)
    by_item[label] += 1
    by_item_identified[label] += 1 if (bt == "identified" or nt == "identified") else 0
    out_rows.append((sid, norm(man), norm(mod), bk, nk, bms, nms, bs, ns, bc, nc, bt, nt, label))
write_csv("compare_runs_rows.csv", ["source_id", "hang", "model", "key_cu", "key_moi", "tt_hang_cu", "tt_hang_moi", "tt_model_cu", "tt_model_moi", "comparison_key_cu", "comparison_key_moi", "tier_cu", "tier_moi", "muc"], out_rows)
res = {"run_moc": BASE_RUN, "run_moi": NEW_RUN, "chi_so": {"moc": mb, "moi": mn}, "cot_khac": diff_cols, "so_dong_khac_hang_model_comparison_key": len(rows),
       "theo_muc": dict(by_item), "theo_muc_identified": dict(by_item_identified), "khong_quy_duoc": len(unattr)}
json.dump(res, open(OUT / "compare_runs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res["theo_muc"], ensure_ascii=False, indent=1))
if unattr:
    print("KHONG_QUY_DUOC:", len(unattr), "dòng; ví dụ:")
    for r in unattr[:10]:
        print("  ", [str(x)[:60] for x in r[:13]])
    sys.exit(3)
print("MỌI khác biệt về manufacturer_key / model_status / comparison_key đều quy được về mục pha 2")
