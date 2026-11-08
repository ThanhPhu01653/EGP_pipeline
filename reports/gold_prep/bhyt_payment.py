"""Khảo sát mức thanh toán BHYT (Phụ lục 01) đối chiếu với đơn giá Silver. CHỈ ĐỌC Silver run 20261031_222552_210629.
Chạy: cd /project && .venv-docker/bin/python reports/gold_prep/bhyt_payment.py
Đầu ra (reports/gold_prep/): BHYT_PAYMENT.md, bhyt_payment_summary.json, bhyt_payment_items.csv, bhyt_payment_samples.csv

Cách khớp (dùng lại cách khớp của product_groups, mở rộng xuống cấp mục Phụ lục):
  - cụm đầu của tên mục = alternatives(ten_muc)[0] (hàm sao nguyên văn từ reports/silver_final/build_product_group_rules.py;
    không import file đó vì import sẽ ghi lại config), bỏ cụm trong STOP hoặc ngắn < 3 ký tự;
  - chuẩn hóa/tách từ bằng product_groups.tokenize; khớp khi dãy từ của cụm nằm LIÊN TIẾP trong dãy từ của equipment_name;
  - mỗi dòng gán cho mục có cụm KHỚP DÀI NHẤT (xét cả 351 mục, không chỉ 20 mục có mức thanh toán). Nếu nhiều mục cùng
    độ dài tốt nhất thì dòng 'mơ hồ' (không gán cho mục nào). Cột 'khớp chồng' đếm mọi dòng có chứa cụm của mục đó.
Số liệu giá chỉ tính dòng unit_price > 0; so sánh với mức thanh toán chỉ có nghĩa khi cùng đơn vị (xem cột 'đơn vị so được').
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402
from equipment_normalization import product_groups as pg  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/gold_prep"
SILVER_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()

# ---- lấy nguyên văn alternatives(), STOP, EXCLUDE_N01 từ script sinh config (không import để khỏi chạy phần ghi file) ----
_src = (ROOT / "reports/silver_final/build_product_group_rules.py").read_text(encoding="utf-8")
_a, _b = _src.index("ALT_WHITELIST ="), _src.index("L = lambda a, b")
_ns = {"re": re}
exec(_src[_a:_b], _ns)
alternatives, STOP, EXCLUDE_N01 = _ns["alternatives"], _ns["STOP"], _ns["EXCLUDE_N01"]

items = list(csv.DictReader(open(ROOT / "config/reference/bhyt_phu_luc_01.csv", encoding="utf-8-sig")))
assert len(items) == 351
pay_items = [it for it in items if it["muc_thanh_toan_dong"]]

# ---- cụm khớp của từng mục ----
item_phrase = {}          # ma -> tuple tokens (hoặc None nếu bị loại)
phrase_items = defaultdict(set)
for it in items:
    alts = alternatives(it["ten_muc"])
    h = alts[0] if alts else ""
    if not h or h in STOP or len(h) < 3 or (it["nhom"] == "N01" and h in EXCLUDE_N01):
        item_phrase[it["ma"]] = None
        continue
    t = pg.tokenize(h)
    item_phrase[it["ma"]] = t
    phrase_items[t].add(it["ma"])
MAXW = max(len(t) for t in phrase_items)


def contains(big, small):
    w = len(small)
    return any(big[i:i + w] == small for i in range(len(big) - w + 1))


generic = {}   # mục có cụm là phần con của cụm mục khác -> cụm 'chung' (dòng có thể thuộc mục dài hơn)
for ma, t in item_phrase.items():
    generic[ma] = bool(t) and any(o and o != t and contains(o, t) for o in item_phrase.values())

# ---- Silver ----
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
runs = con.execute("select list(distinct transform_run_id) from s").fetchone()[0]
assert runs == [RUN], runs
N = con.execute("select count(*) from s").fetchone()[0]
names = [r[0] for r in con.execute("select distinct equipment_name from s where equipment_name is not null").fetchall()]

# kết quả theo tên: (độ dài tốt nhất, tập mục ở độ dài tốt nhất, tập mọi mục có chứa cụm)
name_res = {}
for nm in names:
    toks = pg.tokenize(nm)
    best_w, best_items, all_items = 0, set(), set()
    for w in range(min(MAXW, len(toks)), 0, -1):
        for i in range(len(toks) - w + 1):
            hit = phrase_items.get(toks[i:i + w])
            if hit:
                all_items |= hit
                if best_w == 0:
                    best_w = w
                if w == best_w:
                    best_items |= hit
    if all_items:
        name_res[nm] = (best_w, best_items, all_items)

pay_codes = {it["ma"] for it in pay_items}
# bảng tên -> mục gán để join trong DuckDB
assign_rows, overlap_rows = [], []
for nm, (bw, bi, ai) in name_res.items():
    if len(bi) == 1:
        assign_rows.append((nm, next(iter(bi)), bw))
    for ma in ai & pay_codes:
        overlap_rows.append((nm, ma))
amb_names = {nm for nm, (bw, bi, ai) in name_res.items() if len(bi) > 1}
amb_rows = [(nm, ma) for nm, (bw, bi, ai) in name_res.items() if len(bi) > 1 for ma in bi & pay_codes]
con.execute("create table asg(equipment_name varchar, ma varchar, w int)")
con.executemany("insert into asg values (?,?,?)", assign_rows)
con.execute("create table ovl(equipment_name varchar, ma varchar)")
con.executemany("insert into ovl values (?,?)", overlap_rows)
con.execute("create table amb(equipment_name varchar, ma varchar)")
con.executemany("insert into amb values (?,?)", amb_rows)

con.execute("""create table r as select s.source_id, s.equipment_name, s.manufacturer, s.manufacturer_key, s.unit, s.unit_compare,
  s.unit_price, s.quantity, s.published_date, s.identity_tier, a.ma, a.w
  from s join asg a using (equipment_name) where a.ma in (%s)""" % ",".join(f"'{c}'" for c in pay_codes))

S = {"run": RUN, "total_rows": N, "pay_items": len(pay_items), "distinct_names_matched_any_item": len(name_res),
     "ambiguous_names": len(amb_names)}
pct = lambda a, b: round(100 * a / b, 2) if b else None
out_items, samples = [], []


def parse_amount(x):
    return int(x) if x else None


for it in pay_items:
    ma = it["ma"]
    amount = parse_amount(it["muc_thanh_toan_dong"])
    phr = item_phrase[ma]
    pu = (it["don_vi_tinh"] or "").strip().casefold()          # đơn vị Phụ lục: 'cái', 'bộ', 'hệ thống'
    comparable_units = {u.strip() for u in pu.split(",") if u.strip()}
    n_assigned = con.execute("select count(*) from r where ma=?", [ma]).fetchone()[0]
    n_overlap = con.execute("select count(*) from s join ovl using (equipment_name) where ovl.ma=?", [ma]).fetchone()[0]
    n_amb = con.execute("select count(*) from s join amb using (equipment_name) where amb.ma=?", [ma]).fetchone()[0]
    n_price = con.execute("select count(*) from r where ma=? and unit_price>0", [ma]).fetchone()[0]
    top_units = con.execute("select coalesce(unit_compare,'(NULL)'), count(*) from r where ma=? and unit_price>0 group by 1 order by 2 desc, 1 limit 3", [ma]).fetchall()
    units_sql = ",".join("'" + u.replace("'", "''") + "'" for u in comparable_units) or "''"

    def stats(extra):
        row = con.execute(f"""select count(*), median(unit_price), count(*) filter (unit_price > {amount}), min(unit_price), max(unit_price)
                              from r where ma=? and unit_price>0 {extra}""", [ma]).fetchone()
        n, med, above, mn, mx = row
        return {"rows": n, "median": float(med) if med is not None else None, "above": above, "pct_above": pct(above, n),
                "min": float(mn) if mn is not None else None, "max": float(mx) if mx is not None else None,
                "median_over_amount": round(float(med) / amount, 3) if med is not None else None}

    all_ = stats("")
    cmp_ = stats(f"and lower(unit_compare) in ({units_sql})")
    rec = {"ma": ma, "ten_muc": it["ten_muc"], "stt": it["stt"], "ghi_chu": it["ghi_chu"],
           "muc_thanh_toan_dong": amount, "muc_thanh_toan_don_vi": it["muc_thanh_toan_don_vi"], "don_vi_tinh_phu_luc": it["don_vi_tinh"],
           "cum_khop": " ".join(phr) if phr else None, "cum_chung_la_phan_con_cua_cum_muc_khac": generic[ma],
           "dong_gan": n_assigned, "dong_khop_chong": n_overlap, "dong_mo_ho": n_amb, "dong_co_gia_duong": n_price,
           "top3_unit_compare": [[u, c] for u, c in top_units],
           "tat_ca_don_vi": all_, "cung_don_vi_phu_luc": cmp_,
           "ghi_chu_dieu_kien": bool(it["ghi_chu"] and not it["ghi_chu"].startswith("Mức thanh toán"))}
    out_items.append(rec)
    # 5 mẫu: tên khác nhau, chọn theo hash(source_id) trong dòng giá > 0 (ưu tiên không trùng tên)
    smp = con.execute("""select source_id, equipment_name, manufacturer, unit, unit_compare, unit_price from (
                           select *, row_number() over (partition by equipment_name order by hash(source_id)) rn from r where ma=? and unit_price>0)
                         where rn=1 order by hash(source_id) limit 5""", [ma]).fetchall()
    for sid, nm, mf, u, uc, p in smp:
        samples.append({"ma": ma, "source_id": sid, "equipment_name": nm, "manufacturer": mf, "unit": u, "unit_compare": uc, "unit_price": float(p)})

S["items"] = out_items
S["rows_assigned_total_pay_items"] = sum(r["dong_gan"] for r in out_items)
S["rows_overlap_union_any_pay_item"] = con.execute("select count(*) from s where equipment_name in (select equipment_name from ovl)").fetchone()[0]
(OUT / "bhyt_payment_summary.json").write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")
with open(OUT / "bhyt_payment_items.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["ma", "ten_muc", "muc_thanh_toan_dong", "don_vi_phu_luc", "cum_khop", "cum_chung", "dong_gan", "dong_khop_chong", "dong_mo_ho",
                "dong_co_gia", "top3_unit_compare", "n_cung_don_vi", "trung_vi_cung_don_vi", "pct_tren_muc_cung_don_vi",
                "trung_vi_tat_ca", "pct_tren_muc_tat_ca"])
    for r in out_items:
        w.writerow([r["ma"], r["ten_muc"], r["muc_thanh_toan_dong"], r["don_vi_tinh_phu_luc"], r["cum_khop"], r["cum_chung_la_phan_con_cua_cum_muc_khac"],
                    r["dong_gan"], r["dong_khop_chong"], r["dong_mo_ho"], r["dong_co_gia_duong"],
                    "; ".join(f"{u}:{c}" for u, c in r["top3_unit_compare"]), r["cung_don_vi_phu_luc"]["rows"], r["cung_don_vi_phu_luc"]["median"],
                    r["cung_don_vi_phu_luc"]["pct_above"], r["tat_ca_don_vi"]["median"], r["tat_ca_don_vi"]["pct_above"]])
with open(OUT / "bhyt_payment_samples.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["ma", "source_id", "equipment_name", "manufacturer", "unit", "unit_compare", "unit_price"])
    w.writeheader(); w.writerows(samples)


# ---------------- REPORT ----------------
def fmt(x, nd=0):
    if x is None:
        return "—"
    if isinstance(x, int) or nd == 0:
        return f"{round(x):,}".replace(",", ".")
    return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pc(x):
    return "—" if x is None else f"{x:.1f}".replace(".", ",") + "%"


L = []
L.append("# Mức thanh toán BHYT (Phụ lục 01) so với đơn giá Silver\n")
L.append(f"Chỉ đọc Silver run `{RUN}` ({fmt(N)} dòng). Script `reports/gold_prep/bhyt_payment.py`; số máy đọc `bhyt_payment_summary.json`; bảng `bhyt_payment_items.csv`, mẫu `bhyt_payment_samples.csv`. Chưa sửa config/src/dữ liệu.\n")
L.append("## Cách khớp (đọc trước khi dùng số)\n")
L.append("- Dùng cách khớp của `product_groups` (tách từ + khớp cụm liên tiếp trên `equipment_name`), mở xuống cấp mục: cụm khớp của mục = cụm danh từ đầu của tên mục (`alternatives()[0]` trong `build_product_group_rules.py`). `product_groups` hiện chỉ gán nhóm (N01–N09), **không** gán từng mục; phần gán mục là bước ghép thêm của khảo sát này, chưa có trong pipeline.")
L.append("- Mỗi dòng gán cho mục có cụm khớp dài nhất (xét cả 351 mục); nhiều mục cùng độ dài tốt nhất → dòng 'mơ hồ', không gán. 'Khớp chồng' = mọi dòng chứa cụm của mục (một dòng có thể thuộc nhiều mục).")
L.append("- Giá: chỉ dòng `unit_price > 0`; đơn giá thô chưa lọc `price_outlier`. 'Cùng đơn vị' = `unit_compare` (chữ thường) nằm trong cột `don_vi_tinh` của Phụ lục (Cái/Bộ/Hệ thống). Mức thanh toán là số tiền cho 1 stent/1 bộ/1 thủy tinh thể…; chỉ so được với đơn giá khi đơn vị Silver cùng loại.")
L.append("- Độ chính xác của việc khớp mục **chưa đo**; các dòng mẫu dưới đây để chủ dự án soát.\n")
L.append(f"Tổng: {S['pay_items']} mục có mức thanh toán; {fmt(S['rows_assigned_total_pay_items'])} dòng được gán cho các mục này (không trùng lặp giữa mục); {fmt(S['rows_overlap_union_any_pay_item'])} dòng chứa cụm của ít nhất một mục (khớp chồng, hợp); {fmt(S['ambiguous_names'])} tên thiết bị mơ hồ giữa nhiều mục (mọi mục, không chỉ 20 mục này).\n")
L.append("## Bảng tổng hợp\n")
L.append("| Mã | Mục (rút gọn) | Mức (đồng) / ĐV Phụ lục | Dòng gán | Khớp chồng | Mơ hồ | Top 3 unit_compare (dòng giá>0) | Cùng ĐV: n, trung vị, % > mức | Mọi ĐV: trung vị, % > mức |")
L.append("|---|---|---|---:|---:|---:|---|---|---|")
for r in out_items:
    top = ", ".join(f"{u} {fmt(c)}" for u, c in r["top3_unit_compare"]) or "—"
    c, a = r["cung_don_vi_phu_luc"], r["tat_ca_don_vi"]
    cs = f"{fmt(c['rows'])}, {fmt(c['median'])}, {pc(c['pct_above'])}" if c["rows"] else "0 dòng cùng ĐV"
    asum = f"{fmt(a['median'])}, {pc(a['pct_above'])}" if a["rows"] else "—"
    flag = " ⚠cụm chung" if r["cum_chung_la_phan_con_cua_cum_muc_khac"] else ""
    L.append(f"| {r['ma']} | {r['ten_muc'][:45]}{flag} | {fmt(r['muc_thanh_toan_dong'])} / {r['don_vi_tinh_phu_luc']} | {fmt(r['dong_gan'])} | {fmt(r['dong_khop_chong'])} | {fmt(r['dong_mo_ho'])} | {top} | {cs} | {asum} |")
L.append("\n⚠cụm chung = cụm khớp của mục là phần con của cụm mục khác (vd 'stent động mạch vành' ⊂ '… phủ thuốc'; 'máy tạo nhịp' ⊂ '… 1 buồng'); dòng gán cho mục này là dòng không khớp cụm dài hơn, có thể không đúng loại.\n")

L.append("## Mục không so được hoặc so kém tin cậy\n")
no_rows = [r for r in out_items if r["dong_gan"] == 0]
no_cmp = [r for r in out_items if r["dong_gan"] and r["cung_don_vi_phu_luc"]["rows"] == 0]
low_cmp = [r for r in out_items if r["dong_co_gia_duong"] and r["cung_don_vi_phu_luc"]["rows"] / r["dong_co_gia_duong"] < 0.5 and r["cung_don_vi_phu_luc"]["rows"]]
L.append("- Không có dòng nào được gán: " + (", ".join(f"{r['ma']} ({r['ten_muc'][:40]})" for r in no_rows) or "không") + ".")
L.append("- Có dòng nhưng không dòng nào cùng đơn vị với Phụ lục: " + (", ".join(r['ma'] for r in no_cmp) or "không") + ".")
L.append("- Dưới 50% dòng cùng đơn vị với Phụ lục: " + (", ".join(f"{r['ma']} ({pc(100*r['cung_don_vi_phu_luc']['rows']/r['dong_co_gia_duong'])})" for r in low_cmp) or "không") + ".")
L.append("- Mục có điều kiện thanh toán ngoài số tiền (cột `ghi_chu`): " + (", ".join(r['ma'] for r in out_items if r['ghi_chu_dieu_kien']) or "không") + " — mức chỉ áp dụng trong trường hợp ghi chú; đơn giá trúng thầu không phản ánh điều kiện đó.")
L.append("- Mức thanh toán của Phụ lục là mức tối đa quỹ BHYT thanh toán cho vật tư; đơn giá trúng thầu so với mức này chỉ là tham khảo, không kết luận vượt/không vượt quy định (đơn giá có thể gồm hoặc không gồm phụ kiện/thuế phí). Đây là diễn giải của người viết báo cáo, chưa kiểm với văn bản.")
L.append("- Mục 'Hệ thống điện cực kích thích não sâu' (N06.06.090) có đơn vị 'Hệ thống'; cụm khớp là 'hệ thống điện cực', rộng hơn mặt hàng (điện cực chung) → cần soát.\n")

L.append("## 5 dòng mẫu mỗi mục (chọn theo hash(source_id), tên khác nhau, giá > 0)\n")
by_ma = defaultdict(list)
for s_ in samples:
    by_ma[s_["ma"]].append(s_)
for r in out_items:
    L.append(f"### {r['ma']} — {r['ten_muc'][:80]} (mức {fmt(r['muc_thanh_toan_dong'])}, ĐV Phụ lục: {r['don_vi_tinh_phu_luc']}; cụm khớp: `{r['cum_khop']}`)\n")
    if not by_ma[r["ma"]]:
        L.append("(không có dòng mẫu)\n"); continue
    L.append("| Tên thiết bị | Hãng | Đơn vị (unit / unit_compare) | Đơn giá | so với mức |\n|---|---|---|---:|---:|")
    for s_ in by_ma[r["ma"]]:
        name = s_["equipment_name"].replace("|", "¦")[:90]
        L.append(f"| {name} | {(s_['manufacturer'] or '—')[:30]} | {s_['unit'] or '—'} / {s_['unit_compare'] or '—'} | {fmt(s_['unit_price'])} | {str(round(s_['unit_price']/r['muc_thanh_toan_dong'],2)).replace('.', ',')}× |")
    L.append("")
L.append("## Nhận xét sơ bộ của người viết khi đọc các dòng mẫu (chưa phải soát chính thức)\n")
L.append("Các nhận xét dưới đây viết tay sau khi đọc bảng mẫu ở trên, không do script sinh; chủ dự án soát lại.\n")
L.append("- **Khớp tốt (mẫu đúng loại, đúng đơn vị)**: N06.02.020, .030, .050, .080 (stent), N06.04.051, .052 (khớp háng), N06.03.010 (thủy tinh thể; giá trải rộng, vd thủy tinh thể đa tiêu 7,17× mức), N07.01.402, N06.02.030/.050/.080.")
L.append("- **Khớp lẫn mặt hàng khác**: N06.02.010 (5 mẫu: 3 stent có/bọc thuốc, 1 phụ kiện 'gòn chèn sheath', 1 stent không rõ loại) → trung vị và % > mức của mục này **không dùng được**; N06.04.054 khớp vai (5/5 mẫu là vít/neo chỉ khâu chóp xoay, không phải khớp vai) → không dùng được; N06.04.053 khớp gối (3/5 mẫu là nẹp/vít/dụng cụ tập); N06.06.090 (1/2 là dung dịch rửa máy xét nghiệm).")
L.append("- **Lẫn máy có khử/phá rung hoặc không dây**: N07.01.401 (2/5 mẫu: máy 1 buồng có khử rung 8,1× mức, máy không dây 8,3× mức) và N07.01.403 (2/5 mẫu là CRT-D có phá rung ≈ 1,6× mức; mục 404 mới là máy có phá rung). Mục 404 không gán được dòng nào vì cụm 'máy tạo nhịp' trùng với các mục cùng cụm → % > mức của 401/403 bị kéo lên bởi máy loại khác. N06.02.060/.070 có nhiều dòng 'loại bổ sung', 'nối dài' giá ≈ 0,25–0,28× mức (bộ phận phụ, không phải stent graft chính); N06.02.090 'khung giá đỡ' chủ yếu là stent mạch vành/ngoại biên thường, ít khung có màng bọc → % ≤ mức là kết quả của khớp rộng, không phải bằng chứng giá thấp; N07.06.030 (xi măng) mẫu 1 là kim chọc dò (phụ kiện, đơn vị cái).")
L.append("- Kết luận: chỉ nên dùng số trung vị/% > mức cho mục có mẫu đúng loại; các mục khớp lẫn cần thêm từ khóa loại trừ hoặc soát tay trước khi lên dashboard.\n")
L.append("## Hạn chế\n")
L.append("- Khớp theo cụm danh từ đầu của tên mục là thô: tên Silver ngắn hơn/khác cụm (vd 'Stent mạch vành' thiếu 'động') không khớp → số dòng là cận dưới; ngược lại cụm chung có thể kéo nhầm mặt hàng (phụ kiện, bộ dụng cụ…). Chưa đo độ chính xác ở cấp mục.")
L.append("- Đơn giá chưa quy đổi quy cách ('hộp 5 cái'…) trừ khi đã thành `unit_compare`; cột 'Cùng ĐV' chỉ giữ dòng có `unit_compare` đúng bằng đơn vị Phụ lục.")
L.append("- Không lọc outlier/`suspected_total`; trung vị đã giảm ảnh hưởng nhưng % > mức vẫn nhạy với giá nhập sai.")
(OUT / "BHYT_PAYMENT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("OK")
