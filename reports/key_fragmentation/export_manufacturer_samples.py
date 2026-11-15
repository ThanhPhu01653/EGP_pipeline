"""Xuất dữ liệu về hãng và sản phẩm (CHỈ XUẤT, không đề xuất sửa quy tắc). CHỈ ĐỌC Silver run 20261031_222552_210629.

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/key_fragmentation/export_manufacturer_samples.py
Ghi cùng thư mục: manufacturer_top.csv, manufacturer_patterns.csv, manufacturer_patterns_summary.csv,
product_split.csv, random_identified.csv, EXPORT_NOTES.md. Seed cố định SEED.
"""
import csv
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/key_fragmentation"
SILVER = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
SEED = 20261112
PERIOD_FROM = "2024-10-01"
fmt = lambda n: f"{n:,}".replace(",", ".")

con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=2")
con.execute(f"create view s as select * from read_parquet('{SILVER}', union_by_name=true)")
runs = [r[0] for r in con.execute("select distinct transform_run_id from s").fetchall()]
if runs != [RUN]:
    raise SystemExit(f"DỪNG: Silver không chỉ có run {RUN}: {runs}")
q = lambda sql, *a: con.execute(sql, list(a)).fetchall()


def write_csv(name, headers, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    return len(rows)


n_all = q("select count(*) from s")[0][0]
n_id_all = q("select count(*) from s where identity_tier='identified'")[0][0]
notes = [f"# Ghi chú xuất dữ liệu hãng/sản phẩm", "",
         f"Nguồn: Silver run `{RUN}` ({fmt(n_all)} dòng; identified {fmt(n_id_all)}). Script `export_manufacturer_samples.py`, seed {SEED}. Chỉ xuất dữ liệu, không đề xuất sửa quy tắc.", ""]

# ---------- 1. manufacturer_top.csv
top = q("""select manufacturer_raw, mode(manufacturer_key), mode(manufacturer_status), mode(manufacturer_rule), count(*) n,
                  count(distinct model_loose) from s
           where manufacturer_raw is not null and trim(manufacturer_raw) <> ''
           group by manufacturer_raw order by n desc, manufacturer_raw limit 3000""")
write_csv("manufacturer_top.csv", ["manufacturer_raw", "manufacturer_key", "manufacturer_status", "manufacturer_rule", "so_dong", "so_model_loose"], top)
n_raw_nonempty = q("select count(*) from s where manufacturer_raw is not null and trim(manufacturer_raw) <> ''")[0][0]
n_distinct_raw = q("select count(distinct manufacturer_raw) from s where manufacturer_raw is not null and trim(manufacturer_raw) <> ''")[0][0]
multi = q("""select count(*) from (select manufacturer_raw from s where manufacturer_raw is not null and trim(manufacturer_raw) <> ''
             group by 1 having count(distinct manufacturer_key) > 1 or count(distinct manufacturer_rule) > 1)""")[0][0]
notes += ["## 1. manufacturer_top.csv", "",
          f"3.000 `manufacturer_raw` nhiều dòng nhất, tính trên dòng có `manufacturer_raw` không rỗng ({fmt(n_raw_nonempty)} dòng, {fmt(n_distinct_raw)} giá trị khác nhau; 3.000 giá trị đầu chiếm {fmt(sum(r[4] for r in top))} dòng). "
          "`manufacturer_key/status/rule` lấy giá trị phổ biến nhất (mode) của giá trị đó; "
          f"{fmt(multi)} giá trị raw có hơn một key hoặc rule (cùng raw nhưng key phụ thuộc ngữ cảnh khác). `so_model_loose` = số `model_loose` khác nhau (bỏ NULL) trên mọi dòng của raw đó.", ""]

# ---------- 2. manufacturer_patterns.csv
# gộp theo từng giá trị manufacturer_raw; phân loại bằng regex Python (unicode, casefold)
vals = q("""select manufacturer_raw, mode(manufacturer_key), mode(manufacturer_status), count(*) n,
                   count(*) filter (where identity_tier='identified') n_id from s
            where manufacturer_raw is not null and trim(manufacturer_raw) <> '' group by 1""")
RX_A = re.compile(r"(^|[\s:;,])1\s?[.)]\s*\S.*[\s:;,]2\s?[.)]\s*\S", re.S)
LABELS = {  # nhãn -> regex (so khớp trên chữ thường)
    "hãng sản xuất": r"hãng sản xuất", "nhà sản xuất": r"nhà sản xuất", "hãng sở hữu": r"hãng sở hữu", "chủ sở hữu": r"chủ sở hữu",
    "nước sản xuất": r"nước sản xuất", "nước chủ sở hữu": r"nước chủ sở hữu", "hãng chủ sở hữu": r"hãng chủ sở hữu",
    "xuất xứ": r"xuất xứ", "manufacturer": r"manufactur", "owner": r"\bowner", "country of origin": r"country of origin",
    "made in": r"made in", "nước": r"(^|[\s:;,.(])nước\s*:", "hãng": r"(^|[\s:;,.(])hãng\s*:",
}
LABEL_RX = {k: re.compile(v) for k, v in LABELS.items()}
RX_C_EN = re.compile(r"\b\d+[a-z]?(/\d+)?[,\s]+(?:[^\W\d_]+[\s.,]+){0,4}?(ave|avenue|street|st|road|rd|building|bldg|blvd|boulevard|floor|lane|drive|district)\b")
RX_C_VN = re.compile(r"\d[^\n]{0,25}\b(đường|(?<!thành )phố|quận|phường|huyện|tầng)\b|\b(đường|(?<!thành )phố|quận|phường|huyện|tầng)\b[^\n]{0,15}\d")


def is_a(r):
    return bool(RX_A.search(r))


def label_count(r):
    low = r.casefold()
    return sum(1 for rx in LABEL_RX.values() if rx.search(low))


def is_b(r):
    return label_count(r) >= 2


def is_c(r):
    low = r.casefold()
    return bool(RX_C_EN.search(low) or RX_C_VN.search(low))


def is_d(key):
    return key is not None and (key.strip().isdigit() or len(key.strip()) < 3)


# e: từ đầu của key, tính trên các key khác nhau (mọi dòng có manufacturer_key)
first_tok = defaultdict(set)
for (k,) in q("select distinct manufacturer_key from s where manufacturer_key is not null"):
    t = k.split()
    if t:
        first_tok[t[0]].add(k)
big_first = {t for t, ks in first_tok.items() if len(ks) >= 5}


def is_e(key):
    if key is None:
        return False
    t = key.split()
    return bool(t) and t[0] in big_first


PATTERNS = [("a_danh_sach_danh_so", "raw", is_a), ("b_tu_2_nhan_tro_len", "raw", is_b), ("c_co_dia_chi", "raw", is_c),
            ("d_key_so_hoac_duoi_3_ky_tu", "key", is_d), ("e_thuong_hieu_dau_>=5_key", "key", is_e)]
rng = random.Random(SEED)
out_rows, summ = [], []
for name, on, fn in PATTERNS:
    hit = [v for v in vals if fn(v[0] if on == "raw" else v[1])]
    hit.sort(key=lambda v: (-v[3], v[0]))
    tot, tot_id = sum(v[3] for v in hit), sum(v[4] for v in hit)
    keys_n = len({v[1] for v in hit})
    topn = hit[:100]
    rest = hit[100:]
    rnd = sorted(rng.sample(rest, min(50, len(rest))), key=lambda v: (-v[3], v[0]))
    for sel, lst in (("top100", topn), ("ngau_nhien50", rnd)):
        for v in lst:
            out_rows.append((name, sel, v[0], v[3], v[1], v[2]))
    summ.append((name, len(hit), keys_n, tot, tot_id, f"{100 * tot / n_all:.2f}", f"{100 * tot_id / n_id_all:.2f}", len(topn), len(rnd)))
write_csv("manufacturer_patterns.csv", ["kieu", "chon", "manufacturer_raw", "so_dong", "manufacturer_key", "manufacturer_status"], out_rows)
write_csv("manufacturer_patterns_summary.csv", ["kieu", "so_gia_tri_raw", "so_manufacturer_key", "tong_so_dong", "so_dong_identified",
                                                "pct_tong_dong_silver", "pct_dong_identified", "so_mau_top", "so_mau_ngau_nhien"], summ)
notes += ["## 2. manufacturer_patterns.csv và manufacturer_patterns_summary.csv", "",
          "Mỗi kiểu: 100 giá trị `manufacturer_raw` nhiều dòng nhất + 50 giá trị ngẫu nhiên (`random.Random(" + str(SEED) + ")`, lấy từ phần còn lại, không trùng top 100). Đơn vị đếm: giá trị `manufacturer_raw` khác nhau; `so_dong` = số dòng Silver của giá trị đó; `manufacturer_key/status` = mode. "
          "Tổng dòng và dòng identified của từng kiểu ở `manufacturer_patterns_summary.csv`; kiểu có thể chồng lấn (một giá trị thuộc nhiều kiểu), nên không cộng các kiểu.", "",
          "Định nghĩa dùng (regex trên chữ thường, heuristic, chưa soát tay):",
          "- a: có `1.`/`1)` rồi `2.`/`2)` sau đó, mỗi số đứng sau đầu chuỗi/khoảng trắng/dấu `:;,` và theo sau là chữ.",
          "- b: khớp ≥2 trong 14 nhãn: " + ", ".join(f"`{k}`" for k in LABELS) + " (nhãn `nước`/`hãng` chỉ tính khi có dấu `:` ngay sau).",
          "- c: tiếng Anh: số nhà rồi (≤4 từ) rồi ave/avenue/street/st/road/rd/building/bldg/blvd/boulevard/floor/lane/drive/district; tiếng Việt: từ đường/phố (không tính 'thành phố')/quận/phường/huyện/tầng có chữ số trong khoảng 25 ký tự trước hoặc 15 ký tự sau. Không tính 'số <chữ số>' (trùng 'Mẫu số 21') và từ đơn lẻ như tên công ty 'Tuệ Hải Đường'. Heuristic còn nhiễu (vd 'Van chặn đường ống D28' là đường ống, không phải địa chỉ).",
          "- d: `manufacturer_key` toàn chữ số hoặc dài <3 ký tự (key không NULL).",
          f"- e: từ đầu của `manufacturer_key` có ≥5 `manufacturer_key` khác nhau trên toàn Silver ({fmt(len(big_first))} từ đầu thỏa); tính trên dòng có key thuộc các từ đầu đó.", ""]

# ---------- 3. product_split.csv
con.execute(f"""create table p as select lower(trim(regexp_replace(equipment_name, '\\s+', ' ', 'g'))) eq, comparison_key ck, manufacturer_raw, model_raw, unit_raw, identity_tier
               from s where published_date >= DATE '{PERIOD_FROM}' and equipment_name is not null and trim(equipment_name) <> ''""")
n_p = q("select count(*) from p")[0][0]
top_names = q("select eq, count(*) n, count(*) filter (where identity_tier='identified') n_id from p group by 1 order by n desc, eq limit 100")
rows3 = []
for rk, (eq, n, n_id) in enumerate(top_names, 1):
    for ck, nk, mraw, modraw, uraw in q("""select ck, count(*) n, mode(manufacturer_raw), mode(model_raw), mode(unit_raw) from p
                                           where eq = ? and identity_tier = 'identified' group by ck order by n desc, ck""", eq):
        rows3.append((rk, eq, n, n_id, ck, nk, mraw, modraw, uraw))
write_csv("product_split.csv", ["hang_muc_rank", "equipment_name", "so_dong_ten_tu_2024_10", "so_dong_identified_cua_ten", "comparison_key",
                                "so_dong_cua_key_trong_ten", "manufacturer_raw_pho_bien", "model_raw_pho_bien", "unit_raw_pho_bien"], rows3)
n_keys_total = len({r[4] for r in rows3})
notes += ["## 3. product_split.csv", "",
          f"Giai đoạn `published_date` ≥ {PERIOD_FROM} ({fmt(n_p)} dòng). 100 `equipment_name` nhiều dòng nhất (hạ chữ thường, gộp khoảng trắng; đúng chuỗi, chưa gộp biến thể; xếp theo mọi dòng trong giai đoạn, không chỉ identified). "
          "Mỗi tên liệt kê các `comparison_key` của dòng identified thuộc tên đó trong giai đoạn: tổng " + f"{fmt(len(rows3))} dòng CSV, {fmt(n_keys_total)} key khác nhau. "
          "`so_dong_cua_key_trong_ten` chỉ đếm dòng của key nằm trong tên đó và giai đoạn đó (key có thể có thêm dòng ở tên khác hoặc trước 2024-10). `*_pho_bien` = mode trong cùng phạm vi.", ""]

# ---------- 4. random_identified.csv
sample = q(f"""select equipment_name, manufacturer_raw, manufacturer_key, model_raw, model_loose, unit_raw, unit_compare from s
               where identity_tier = 'identified' order by hash(source_id || '{SEED}') limit 500""")
write_csv("random_identified.csv", ["equipment_name", "manufacturer_raw", "manufacturer_key", "model_raw", "model_loose", "unit_raw", "unit_compare"], sample)
notes += ["## 4. random_identified.csv", "",
          f"500 dòng identified chọn theo `hash(source_id || '{SEED}')` nhỏ nhất (cố định, lặp lại được); lấy từ toàn kỳ (2024-01-17 đến 2026-10-17).", ""]
(OUT / "EXPORT_NOTES.md").write_text("\n".join(notes), encoding="utf-8")
print("\n".join(" | ".join(map(str, r)) for r in summ))
print(len(top), len(out_rows), len(rows3), len(sample), "multi", multi)
