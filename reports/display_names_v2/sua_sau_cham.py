"""Task 07/12, Việc 1 + kiểm tra 13: so các mẫu đã chấm (mau_soat_cham.csv, mau_soat_da_doi_cham.csv) với tên hiển thị tính lại bằng luật mới.
Bảng trước sửa o_hang/o_sp và sau sửa n_hang/n_sp cùng nằm trong data/work_display_0612.duckdb. Ghi sua_sau_cham.md.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/sua_sau_cham.py"""
import csv
from pathlib import Path

import duckdb

OUT = Path(__file__).resolve().parent
con = duckdb.connect(str(OUT.parents[1] / "data" / "work_display_0612.duckdb"), read_only=True)
con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
md = ["# Việc 1 của task ngày 07/12: bốn lỗi tên hiển thị (trước/sau sửa, toàn Silver run 20261206_022532_261903)", ""]


def q(sql, *a):
    return con.execute(sql, list(a)).fetchall()


UNBAL = "(len(regexp_replace(m, '[^(\\[]', '', 'g')) <> len(regexp_replace(m, '[^)\\]]', '', 'g')))"
def hang_count(where_old, where_new, label):
    r = q(f"select count(*), coalesce(sum(g.n_fact),0) from o_hang o join n_hang n using(manufacturer_key) join g_hang g using(manufacturer_key) where {where_old}")[0]
    s = q(f"select count(*), coalesce(sum(g.n_fact),0) from o_hang o join n_hang n using(manufacturer_key) join g_hang g using(manufacturer_key) where {where_new}")[0]
    return f"| {label} | {r[0]} / {r[1]} | {s[0]} / {s[1]} |"


md += ["| Lỗi (giá trị / dòng fact) | Trước | Sau |", "|---|---|---|"]
# 1. chỉ còn tên nước
md.append(hang_count("lower(o.ten_hien_thi) similar to '(xuất xứ|việt nam|pakistan|mua tại).*'", "lower(n.ten_hien_thi) similar to '(xuất xứ|việt nam|pakistan|mua tại).*'", "1. tên hãng bắt đầu bằng 'Xuất xứ', 'Việt Nam', 'Pakistan', 'Mua tại'"))
md.append(hang_count("true and o.ten_hien_thi <> n.ten_hien_thi and n.ten_hien_thi = 'Không rõ hãng'", "n.ten_hien_thi = 'Không rõ hãng' and o.ten_hien_thi <> n.ten_hien_thi", "1. đổi thành 'Không rõ hãng' (chỉ còn tên nước)") .replace("| " + "1. đổi thành 'Không rõ hãng' (chỉ còn tên nước)", "| 1. [số giá trị đổi sang 'Không rõ hãng']"))
# 2 và 4. model
for lab, cond in (("2. model hiển thị có ngoặc hở", UNBAL), ("4. model hiển thị kết thúc bằng / ; , - thừa trước '(+n mã)' hoặc cuối chuỗi", "(regexp_matches(m, '[/;,\\-–]\\s*(\\(\\+[0-9]+ mã\\))?$'))")):
    b = q(f"select count(*), coalesce(sum(g.n_fact),0) from (select comparison_key, model_hien_thi m from o_sp) o join g_sp g using(comparison_key) where m is not null and {cond}")[0]
    a = q(f"select count(*), coalesce(sum(g.n_fact),0) from (select comparison_key, model_hien_thi m from n_sp) o join g_sp g using(comparison_key) where m is not null and {cond}")[0]
    md.append(f"| {lab} | {b[0]} / {b[1]} | {a[0]} / {a[1]} |")
# 3. nhãn sót trong ô nhiều hãng
for lab, cond in (("3. ô nhiều hãng còn nhãn ('Hãng sản xuất', 'bước', 'Nhà sản xuất', 'Chủ sở hữu')", "n.la_nhieu_hang and regexp_matches(lower(n.ten_hien_thi), 'hãng sản xuất|bước|nhà sản xuất|chủ sở hữu|nước sản xuất')"),):
    b = q(f"select count(*), coalesce(sum(g.n_fact),0) from o_hang n join g_hang g using(manufacturer_key) where {cond}")[0]
    a = q(f"select count(*), coalesce(sum(g.n_fact),0) from n_hang n join g_hang g using(manufacturer_key) where {cond}")[0]
    md.append(f"| {lab} | {b[0]} / {b[1]} | {a[0]} / {a[1]} |")
md.append("")

# đổi so với bản trước: tổng và kiểu
tot = q("select count(*), coalesce(sum(g.n_fact),0) from o_hang o join n_hang n using(manufacturer_key) join g_hang g using(manufacturer_key) where o.ten_hien_thi is distinct from n.ten_hien_thi")[0]
md.append(f"Hãng đổi tên hiển thị so với bản trước sửa: {tot[0]} giá trị / {tot[1]} dòng fact.")
totm = q("select count(*), coalesce(sum(g.n_fact),0) from o_sp o join n_sp n using(comparison_key) join g_sp g using(comparison_key) where o.model_hien_thi is distinct from n.model_hien_thi")[0]
md.append(f"Model đổi hiển thị so với bản trước sửa: {totm[0]} sản phẩm / {totm[1]} dòng fact.")
tott = q("select count(*) from o_sp o join n_sp n using(comparison_key) where o.ten_moi is distinct from n.ten_moi")[0]
md.append(f"Tên sản phẩm đổi so với bản trước sửa: {tott[0]} (kỳ vọng 0).")
tims = q("select count(*) from o_sp o join n_sp n using(comparison_key) where o.ten_tim_kiem_gold is distinct from n.ten_tim_kiem_gold")[0]
md.append(f"Cột tìm kiếm tên đổi: {tims[0]} (kỳ vọng 0).")
md.append("")
md.append("## Ví dụ đổi hãng (20 đầu, theo số dòng)")
for r in q("select o.ten_hien_thi, n.ten_hien_thi, g.n_fact from o_hang o join n_hang n using(manufacturer_key) join g_hang g using(manufacturer_key) where o.ten_hien_thi is distinct from n.ten_hien_thi order by g.n_fact desc limit 20"):
    md.append(f"- ({r[2]}) `{r[0][:90]}` -> `{r[1][:90]}`")
md.append("")
md.append("## Ví dụ đổi model (20 đầu, theo số dòng)")
for r in q("select o.model_hien_thi, n.model_hien_thi, g.n_fact from o_sp o join n_sp n using(comparison_key) join g_sp g using(comparison_key) where o.model_hien_thi is distinct from n.model_hien_thi order by g.n_fact desc limit 20"):
    md.append(f"- ({r[2]}) `{r[0]}` -> `{r[1]}`")
md.append("")

# kiểm tra 13: các mẫu đã chấm
def hang_new(raw):
    r = q("select n.ten_hien_thi from hang_raw h join n_hang n using(manufacturer_key) where h.manufacturer_raw = ? limit 1", raw)
    return r[0][0] if r else None


def model_new(raw):
    r = q("select n.model_hien_thi from model_flags m join n_sp n using(comparison_key) where m.model_raw_mode = ? limit 1", raw)
    return r[0][0] if r else None


def name_new(raw):
    r = q("select n.ten_moi from name_rows m join n_sp n using(comparison_key) where m.name_raw = ? limit 1", raw)
    return r[0][0] if r else None


fn = {"hãng": hang_new, "model": model_new, "tên": lambda raw: None}      # tên: tra theo chữ gốc không duy nhất; số tên đổi (0) đã đo ở trên
for fname in ("mau_soat_cham.csv", "mau_soat_da_doi_cham.csv"):
    rows = list(csv.DictReader(open(OUT / fname, encoding="utf-8-sig")))
    lab = [c for c in rows[0] if c.startswith("nhan")][0]
    stats = {"đúng": [0, 0, []], "sai": [0, 0, []], "chưa rõ": [0, 0, []]}
    for r in rows:
        n = r[lab].strip() or "chưa rõ"
        new = fn[r["truong"]](r["gia_tri_goc"])
        old = r["hien_thi_moi"]
        if new is None:
            stats[n][1] += 1
            continue
        if new != old:
            stats[n][0] += 1
            stats[n][2].append((r["truong"], r["gia_tri_goc"][:70], old[:60], new[:60]))
        else:
            stats[n][1] += 1
    md.append(f"## {fname}: hiển thị tính lại so với hiển thị lúc chấm")
    for n, (chg, same, ex) in stats.items():
        md.append(f"- nhãn {n}: đổi {chg}, giữ nguyên hoặc không tra được {same}")
        for e in ex:
            md.append(f"  - {e[0]}: `{e[1]}` | lúc chấm `{e[2]}` -> nay `{e[3]}`")
    md.append("")
(OUT / "sua_sau_cham.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
