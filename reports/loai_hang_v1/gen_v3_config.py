"""Sinh 3 file cấu hình mới của loại hàng v3 từ DỮ LIỆU (task_2311_loai_hang_v3.md, mục 1 và 2) + file review. Chỉ đọc Silver/bảng làm việc.

  config/loai_hang_tu_mo_dau.csv     từ mở đầu chung (một chỗ, dùng chung mọi họ): các cụm đứng đầu tên ở nhiều họ nhưng không phải danh từ đầu của họ nào
  config/loai_hang_dau_danh_tu.csv   danh từ đầu của từng họ: cho_phep = 1 khi chiếm >= X (X_SHARE) số sản phẩm của họ; chỉ họ có danh từ đầu chủ đạo mới bị kiểm
  config/loai_hang_tu_viet.csv       mã ngắn toàn ASCII mà phần lớn xuất hiện dưới dạng từ tiếng Việt CÓ DẤU (>= VIET_SHARE) + vài dòng tay có lý do
  reports/loai_hang_v1/dau_danh_tu_review.csv   mọi danh từ đầu dưới X và các họ không áp dụng, để chủ dự án duyệt

Đầu vào danh từ đầu = gán loại hàng của bản v2 (bảng assign2 trong data/work_loai_hang.duckdb, đã dựng bằng evaluate_v2.py), tên hiển thị prod2.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/gen_v3_config.py"""
import collections
import csv
import re
import unicodedata

from common import *

X_SHARE = 0.10          # một danh từ đầu vào danh sách được phép khi chiếm >= 10% số sản phẩm của họ, HOẶC là từ đầu của chính từ khóa chủ dự án khai báo cho họ
DOMINANT = 0.50         # họ chỉ bị kiểm danh từ đầu khi có một danh từ đầu chiếm >= 50% (họ theo chất phân tích như SH thì không có)
MIN_FAMILY = 30         # và có >= 30 sản phẩm (ít hơn: số liệu chưa đủ để rút danh sách)
OPEN_MIN_FAMILIES, OPEN_MIN_PRODUCTS = 5, 100
VIET_SHARE = 0.5
OPENERS = ["bo", "hoa chat", "thuoc thu", "dung dich", "dinh luong", "xet nghiem"]        # theo mục 1 của prompt + 'xet nghiem' (6 họ, 109 sản phẩm)
VIET_MANUAL = {"tip": "típ là cách viết có dấu của từ mượn tip (156 sản phẩm); đầu típ có lọc", "oxy": "ôxy là cách viết có dấu của oxy", "iot": "iốt là cách viết có dấu của iot"}

con = connect(read_only=True)
rows = con.execute("""select p2.ten_hien_thi, a.ma_ho from prod2 p2 join assign2 a using(comparison_key) where a.ma_loai_hang is not null""").fetchall()


def toks(n):
    t = re.sub(r"^[^a-z0-9]+", "", norm(n))
    return [x for x in re.split(r"[^a-z0-9]+", t) if x]


openers = sorted((tuple(o.split()) for o in OPENERS), key=lambda t: -len(t))


def head(n):
    t = toks(n)
    i = 0
    while i < len(t):
        for o in openers:
            if tuple(t[i:i + len(o)]) == o and i + len(o) < len(t):
                i += len(o)
                break
        else:
            break
    return t[i] if i < len(t) else ""


def write_csv_crlf(path, header, data):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(header)
        w.writerows(data)


# --- 1. từ mở đầu: số họ / sản phẩm mà tên bắt đầu bằng cụm ---
fam_names = collections.defaultdict(list)
for n, h in rows:
    fam_names[h].append(n)
opener_rows = []
for o in OPENERS:
    ot = o.split()
    fams, prods = set(), 0
    for n, h in rows:
        t = toks(n)
        if t[:len(ot)] == ot:
            fams.add(h)
            prods += 1
    note = f"theo prompt v3 mục 1" if o in ("bo", "hoa chat", "thuoc thu", "dung dich", "dinh luong") else "bằng chứng dữ liệu"
    opener_rows.append((o, len(fams), prods, f"{note}: tên bắt đầu bằng cụm này ở {len(fams)} họ, {prods} sản phẩm (gán loại hàng v2)"))
write_csv_crlf(ROOT / "config" / "loai_hang_tu_mo_dau.csv", ["tu_mo_dau", "so_ho", "so_san_pham", "ghi_chu"], opener_rows)

# --- 2. danh từ đầu theo họ ---
fam_cfg = {r["ma_ho"]: r for r in csv.DictReader(open(ROOT / "config" / "loai_hang_rules.csv", encoding="utf-8-sig"))}


def declared_heads(code):
    """Từ đầu của các lựa chọn trong MỤC ĐẦU của tu_bat_buoc (từ khóa nêu loại hàng, vd 'day noi' hoặc 'hbsag') và của tên họ: chủ dự án đã khai báo."""
    r = fam_cfg[code]
    out = set()
    first_item = (r["tu_bat_buoc"] or "").split(";")[0]
    for alt in first_item.split("|"):
        if alt.strip() and not alt.strip().startswith("re:"):
            t = toks(alt)
            if t:
                out.add(t[0])
    t = toks(r["ten_ho"])
    if t:
        out.add(t[0])
    return out


head_rows, review, not_applied = [], [], []
for h, names in sorted(fam_names.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    N = len(names)
    c = collections.Counter(head(n) for n in names)
    ex = {}
    for n in names:
        ex.setdefault(head(n), n)
    declared = declared_heads(h)
    top_share = c.most_common(1)[0][1] / N
    applies = N >= MIN_FAMILY and top_share >= DOMINANT
    if not applies:
        why = f"ít sản phẩm ({N} < {MIN_FAMILY})" if N < MIN_FAMILY else f"danh từ đầu phân tán (cụm đầu chiếm {100*top_share:.0f}% < {100*DOMINANT:.0f}%)"
        not_applied.append((h, N, round(top_share, 3), why))
    for w, v in c.most_common():
        if not w:
            continue
        share = v / N
        by_share, by_decl = share >= X_SHARE, w in declared
        allowed = int(applies and (by_share or by_decl))
        if v >= 3 or allowed:
            why = ("ty_le" if by_share else "tu_khoa_ho") if allowed else ""
            head_rows.append((h, w, v, round(share, 4), allowed if applies else "", f"{why + '; ' if why else ''}v2: {N} sản phẩm của họ; ví dụ: {ex[w][:60]}"))
        if applies and not allowed and v >= 2:
            review.append((h, w, v, round(share, 4), N, ex[w][:100], ""))
write_csv_crlf(ROOT / "config" / "loai_hang_dau_danh_tu.csv", ["ma_ho", "dau_danh_tu", "so_san_pham", "ty_le", "cho_phep", "ghi_chu"], head_rows)
review.sort(key=lambda r: -r[2])
write_csv_crlf(OUT / "dau_danh_tu_review.csv", ["ma_ho", "dau_danh_tu", "so_san_pham", "ty_le_trong_ho", "so_san_pham_cua_ho", "vi_du", "duyet (1 = cho phép, để trống = giữ loại)"], review)
write_csv_crlf(OUT / "dau_danh_tu_ho_khong_ap_dung.csv", ["ma_ho", "so_san_pham", "ty_le_cum_dau_lon_nhat", "ly_do_khong_kiem"], not_applied)

# --- 3. mã ngắn là từ tiếng Việt ---
alts = set()
RX = re.compile(r"(?=[a-z0-9]*[a-z])[a-z0-9]{2,4}")
for fn, cols in (("loai_hang_rules.csv", ("tu_bat_buoc", "tu_loai_tru")), ("loai_hang_truc.csv", ("mau_nhan_dien", "mau_loai_tru"))):
    for r in csv.DictReader(open(ROOT / "config" / fn, encoding="utf-8-sig")):
        for col in cols:
            for item in (r[col] or "").split(";"):
                if item.strip().startswith("re:"):
                    continue
                for a in item.split("|"):
                    a = norm(a)
                    if RX.fullmatch(a):
                        alts.add(a)
names = [r[0] for r in con.execute("select ten_hien_thi from prod2 where ten_hien_thi is not null").fetchall()]


def has_dia(tok):
    return "đ" in tok or any(unicodedata.category(ch) == "Mn" for ch in unicodedata.normalize("NFD", tok))


tot, acc = collections.Counter(), collections.Counter()
for n in names:
    seen = {}
    for tok in re.findall(r"[^\W_]+", n.lower()):
        nt = norm(tok)
        if nt in alts:
            seen[nt] = seen.get(nt, False) or has_dia(tok)
    for a, d in seen.items():
        tot[a] += 1
        acc[a] += d
viet_rows = []
for a in sorted(alts):
    share = acc[a] / tot[a] if tot[a] else 0.0
    if share >= VIET_SHARE:
        viet_rows.append((a, tot[a], acc[a], round(share, 3), "dữ liệu", f"{100*share:.0f}% sản phẩm chứa từ này có dạng CÓ DẤU (đây là từ tiếng Việt viết không dấu trong luật)"))
for a, why in VIET_MANUAL.items():
    viet_rows.append((a, tot[a], acc[a], round(acc[a] / tot[a], 3) if tot[a] else 0, "tay", why))
write_csv_crlf(ROOT / "config" / "loai_hang_tu_viet.csv", ["tu", "so_san_pham", "so_san_pham_co_dau", "ty_le_co_dau", "nguon", "ghi_chu"], viet_rows)
print(f"mở đầu {len(opener_rows)}; danh từ đầu {len(head_rows)} dòng ({sum(1 for r in head_rows if r[4] == 1)} được phép, {len({r[0] for r in head_rows if r[4] == 1})} họ bị kiểm); "
      f"review {len(review)}; họ không áp dụng {len(not_applied)}; mã ngắn {len(alts)} (từ Việt {len(viet_rows)})")
