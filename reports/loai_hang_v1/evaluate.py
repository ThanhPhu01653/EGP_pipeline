"""Mô phỏng (không ghi Gold): áp config/loai_hang_rules_draft.csv lên prod (sản phẩm identified của Silver mới = dim_san_pham sau khi nạp) và fact.
Ghi: bảng `assign` trong data/work_loai_hang.duckdb, `loai_hang_stats.csv`, `loai_hang_sim.md`."""
import csv, collections
from common import *
from engine import *
RULES_CSV = ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv"
rules = load_rules(RULES_CSV)
con = connect()
prods = con.execute("select comparison_key, ten_thiet_bi, base_unit, n_rows, n_clean from prod where ten_thiet_bi is not null").fetchall()
assign, multi, wrongunit = [], 0, []
multi_pairs = collections.Counter()
for k, name, unit, nr, nc in prods:
    win, ok, wrong = classify(norm(name), unit, rules)
    if len(ok) >= 2:
        multi += 1; multi_pairs[(ok[0].code, ok[1].code)] += 1
    if win: assign.append((k, win.code, len(ok), ",".join(r.code for r in ok[1:])))
    elif wrong: wrongunit.append((k, wrong[0].code, unit, nr, nc))
con.execute("drop table if exists assign"); con.execute("create table assign(comparison_key varchar, ma varchar, n_match int, other varchar)")
con.executemany("insert into assign values (?,?,?,?)", assign)
con.execute("drop table if exists wrongunit"); con.execute("create table wrongunit(comparison_key varchar, ma varchar, base_unit varchar, n_rows int, n_clean int)")
con.executemany("insert into wrongunit values (?,?,?,?,?)", wrongunit)
tot = con.execute("select count(*), sum(n_rows), sum(n_clean) from prod").fetchone()
asg = con.execute("select count(*), sum(p.n_rows), sum(p.n_clean) from assign a join prod p using(comparison_key)").fetchone()
wu = con.execute("select count(*), sum(n_rows), sum(n_clean) from wrongunit").fetchone()
stats = con.execute("""select a.ma, count(*) n_sp, sum(p.n_rows) n_dong, sum(p.n_clean) n_sach,
   (select count(*) from wrongunit w where w.ma=a.ma) sp_khac_dv, (select coalesce(sum(n_rows),0) from wrongunit w where w.ma=a.ma) dong_khac_dv
   from assign a join prod p using(comparison_key) group by 1""").fetchall()
st = {r[0]: r for r in stats}
q = {r[0]: r for r in con.execute("""select a.ma, median(f.price_per_base_unit), quantile_cont(f.price_per_base_unit,0.25), quantile_cont(f.price_per_base_unit,0.75), count(*)
   from assign a join fact f using(comparison_key) where f.price_flag='none' and f.price_per_base_unit>0 group by 1""").fetchall()}
w_only = {r[0]: r for r in con.execute("select ma, count(*), sum(n_rows) from wrongunit group by 1").fetchall()}
rows = []
for r in rules:
    s = st.get(r.code, (r.code, 0, 0, 0, 0, 0)); qq = q.get(r.code); wo = w_only.get(r.code, (r.code, 0, 0))
    rows.append(dict(ma=r.code, ten=r.name, don_vi=r.row["don_vi_goc"], san_pham=s[1], dong_identified=s[2], dong_sach=s[3], dong_gia_don_vi_goc=qq[4] if qq else 0,
                     sp_khong_gan_do_khac_dv=wo[1], dong_khong_gan_do_khac_dv=wo[2],
                     trung_vi=round(qq[1], 2) if qq else "", p25=round(qq[2], 2) if qq else "", p75=round(qq[3], 2) if qq else ""))
with open(OUT / "loai_hang_stats.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
L = []
P = lambda s="": (L.append(s), print(s))
P("# Mô phỏng luật loại hàng v1 (chỉ đọc, không ghi Gold)\n")
P(f"Áp `config/loai_hang_rules_draft.csv` ({len(rules)} luật) lên {tot[0]:,} sản phẩm identified (`comparison_key`) của Silver run mới; tên sản phẩm = `equipment_name_raw` xuất hiện nhiều nhất của key (cùng luật `dim_san_pham.ten_thiet_bi`). Dòng sạch = `price_flag = none`.\n")
P(f"- Sản phẩm được gán loại hàng: {asg[0]:,} ({100*asg[0]/tot[0]:.2f}% sản phẩm); dòng identified: {asg[1]:,} ({100*asg[1]/tot[1]:.2f}% dòng identified); dòng sạch: {asg[2]:,} ({100*asg[2]/tot[2]:.2f}% dòng sạch).")
P(f"- Khớp tên nhưng KHÁC đơn vị gốc (không gán, chỉ liệt kê): {wu[0]:,} sản phẩm, {wu[1]:,} dòng identified, {wu[2]:,} dòng sạch.")
P(f"- Sản phẩm khớp ≥ 2 luật (cả tên và đơn vị): {multi:,}; luật thắng theo ưu tiên. 10 cặp nhiều nhất (thắng, thua): " + "; ".join(f"{a}>{b} {c}" for (a, b), c in multi_pairs.most_common(10)))
n0 = [r["ma"] for r in rows if r["san_pham"] == 0]
P(f"- Luật không khớp sản phẩm nào: {len(n0)}: {', '.join(n0) or 'không'}")
P("\n## Từng loại hàng (sắp theo số dòng sạch)\n\n| mã | số sp | dòng | dòng sạch | khác ĐV (sp/dòng) | đơn vị | P25 | trung vị | P75 |\n|---|---:|---:|---:|---:|---|---:|---:|---:|")
for r in sorted(rows, key=lambda x: -x["dong_sach"]):
    P(f"| {r['ma']} | {r['san_pham']:,} | {r['dong_identified']:,} | {r['dong_sach']:,} | {r['sp_khong_gan_do_khac_dv']:,}/{r['dong_khong_gan_do_khac_dv']:,} | {r['don_vi']} | {r['p25']} | {r['trung_vi']} | {r['p75']} |")
(OUT / "loai_hang_sim.md").write_text("\n".join(L) + "\n", encoding="utf-8")
