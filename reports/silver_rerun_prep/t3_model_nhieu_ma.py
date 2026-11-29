"""Mục 3: model chứa nhiều mã — đếm chính xác + hai phương án (CHƯA chọn). Chỉ đọc.
Luật tách (mô phỏng, để chủ dự án duyệt):
  1. bỏ nhãn đầu phần ("Chuôi khớp: 0106808" -> "0106808"); tách theo xuống dòng, ';', dấu phẩy KHÔNG nằm giữa hai chữ số, " hoặc ", " và ", " or ", " and ".
  2. một phần là "mã" nếu <= 40 ký tự, có chữ số (hoặc dạng ...xxx), không có từ thường >= 3 chữ cái ("dài 22 mm", "kim tròn" không phải mã), <= 4 từ.
  3. số mã = số mã phân biệt (so theo model_loose). Dấu "/" KHÔNG tách mã: "9003/003", "5/0", "HIV 1/2", "SL.144.L/R.03" là MỘT mã.
  4. riêng "A / B" (dấu / có khoảng trắng, hai vế đều là mã) báo riêng là NHẬP NHẰNG (hai tên gọi của một mặt hàng, hay hai mặt hàng?), không đếm vào số mã.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/t3_model_nhieu_ma.py"""
import re, os, random, collections, statistics
from common import *
from equipment_normalization import identity as ID

LABEL = re.compile(r"^[^\d;,]{0,40}:\s*")
SPLIT = re.compile(r"[\n;]|(?<!\d),|,(?!\d)|\s(?:hoặc|và|or|and)\s|\s->\s|…")
LOWER_WORD = re.compile(r"(?<![\w])(?!x{2,}\b)[a-zà-ỹ]{3,}(?![\w])")
LABELED = re.compile(r"(?:^|[\n;])\s*[-•*+]?\s*([^\n;:]{2,40}):\s*([^\n;]*(?:;[^\n:]*)*)")
CODE_LABEL = re.compile(r"mã|model|code|ref|cat|p/n|ký hiệu|chủng loại|\bsku\b", re.I)


def code_like(p):
    if not p or len(p) > 40 or len(p.split()) > 4: return False
    if not (re.search(r"\d", p) or re.search(r"[A-Za-z]{2,}x{2,}", p, re.I) or re.fullmatch(r"(?=.*[A-Z]{2})[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)+", p)): return False
    if LOWER_WORD.search(p) and not re.search(r"\d", p.split()[0]) and not re.fullmatch(r"[\w\-./]+", p): return False
    if LOWER_WORD.search(p): return False
    return True


def split_codes(model_raw):
    """-> (danh sách mã phân biệt theo model_loose, cờ nhập nhằng ' / ')."""
    if not model_raw: return [], False
    t = model_raw.replace("\r", "\n").strip()
    t = re.sub(r"\n+-(?=[A-Za-z0-9])", "-", t)                  # "ITP01102\n-DS50" là MỘT mã bị ngắt dòng
    labelled = [m for m in re.finditer(r"(?:^|\n)\s*[-•*+]?\s*([^\n;:]{2,40}):\s*(.*)", t)]
    if len(labelled) >= 2:                                          # mô tả có nhãn ("Tên: ..., Mã hàng: ..., Quy cách: ...") -> chỉ đếm mã trong phần có nhãn mã
        t = "\n".join(m.group(2) for m in labelled if CODE_LABEL.search(m.group(1))) or ""
    parts = []
    for seg in SPLIT.split(t):
        seg = LABEL.sub("", seg.strip(" .:-\t"))
        seg = seg.strip(" .:-\t")
        if seg: parts.append(seg)
    codes = {}
    for p in parts:
        if code_like(p):
            loose = ID.model_loose_key(ID._clean_text(p))
            if loose: codes.setdefault(loose, p)
    amb = False
    if len(codes) == 1:
        only = next(iter(codes.values()))
        m = re.search(r"\s/\s?|\s?/\s", only)
        if m:
            a, b = only[:m.start()].strip(), only[m.end():].strip()
            amb = code_like(a) and code_like(b)
    return list(codes.values()), amb


if __name__ == "__main__":
    con = connect()
    pg = os.environ.get("PGHOST") or "localhost"
    cfg = g.read_env_file(ROOT / ".env")
    ci = " ".join([f"host={g.libpq_quote(pg)}", f"port={g.libpq_quote(cfg.get('PGPORT') or '5432')}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}", f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
    con.execute("LOAD postgres"); con.execute("ATTACH " + g.sql_literal(ci) + " AS pg (TYPE postgres, READ_ONLY)")
    con.execute("""create table w as select s.source_id, s.model_raw, s.model_mo_ta, s.comparison_key, s.manufacturer_key, s.unit_compare, s.identity_tier,
                   f.price_flag, f.don_gia::double don_gia, f.product_key
                   from silver s join pg.gold.fact_trung_thau f using(source_id)""")
    n_all = con.execute("select count(*) from w").fetchone()[0]
    ident = con.execute("select count(*) from w where identity_tier='identified'").fetchone()[0]
    distinct = con.execute("select model_raw, bool_or(model_mo_ta), count(*) c, count(*) filter (where identity_tier='identified') ci from w where model_raw is not null and trim(model_raw)<>'' group by 1").fetchall()
    info = {}
    for mr, mota, c, ci_ in distinct:
        codes, amb = split_codes(mr)
        info[mr] = (len(codes), amb, mota, c, ci_)
    dist = collections.Counter(); dist_rows = collections.Counter()
    for mr, (n, amb, mota, c, ci_) in info.items():
        b = "0-1" if n <= 1 else "2" if n == 2 else "3-5" if n <= 5 else "6-20" if n <= 20 else ">20"
        dist[b] += 1; dist_rows[b] += c
    multi = {mr for mr, v in info.items() if v[0] >= 2}
    multi_nm = {mr for mr in multi if not info[mr][2]}       # không phải mô tả
    amb_set = {mr for mr, v in info.items() if v[1]}
    out = []; P = out.append
    P("# Mục 3 — Model nhiều mã (đo chính xác; hai phương án, CHƯA chọn)\n")
    P(f"Dòng Silver {n_all:,}; identified {ident:,}; model_raw phân biệt có giá trị {len(info):,}.\n")
    P("## Đếm\n")
    P("Số mã trong ô model (theo luật tách ở đầu file) — số model_raw phân biệt | số dòng:")
    for b in ("0-1", "2", "3-5", "6-20", ">20"): P(f"- {b} mã: {dist[b]:,} | {dist_rows[b]:,}")
    rows_multi = sum(info[m][3] for m in multi); rows_multi_id = sum(info[m][4] for m in multi)
    P(f"\n- **Model nhiều mã (≥ 2): {len(multi):,} model_raw, {rows_multi:,} dòng ({100*rows_multi/n_all:.2f}% Silver; identified {rows_multi_id:,} = {100*rows_multi_id/ident:.2f}% identified).** Trong đó đã bị cờ `model_mo_ta` (câu mô tả): {len(multi)-len(multi_nm):,} model_raw.")
    rows_amb = sum(info[m][3] for m in amb_set)
    P(f"- Nhập nhằng ' / ' (một mã nhưng dạng 'A / B', hai vế đều là mã): {len(amb_set):,} model_raw, {rows_amb:,} dòng; KHÔNG tính vào số trên.")
    # so với regex thô đã dùng ở báo cáo 17/11
    naive = re.compile(r"[^\s][\s]*[,;/\n\r][\s]*[^\s]")
    nv = [m for m in info if naive.search(m)]
    P(f"- So với regex thô của khảo sát 17/11 (`[,;/\\n]` giữa hai đoạn chữ): {len(nv):,} model_raw / {sum(info[m][3] for m in nv):,} dòng; tức regex thô tính thừa {sum(info[m][3] for m in nv) - rows_multi:,} dòng (mô tả, '/' trong một mã, xuống dòng cuối, dấu phẩy trong tên).")
    # kiểm tra độ chính xác bằng mắt: 50 mẫu dương, 30 mẫu lớn nhất, 30 mẫu âm có ký tự phân tách
    random.seed(SEED)
    pos = sorted(multi); neg = sorted(m for m in nv if m not in multi)
    P("\n## Mẫu kiểm tra (để chủ dự án xem luật có đúng không)\n")
    P("### 50 model_raw bị coi là nhiều mã (ngẫu nhiên, seed %d): số mã tách được | chuỗi gốc" % SEED)
    for m in random.sample(pos, min(50, len(pos))): P(f"- {info[m][0]} | {info[m][3]} dòng | `{m[:110]!r}`")
    P("\n### 30 model_raw nhiều mã có nhiều dòng nhất")
    for m in sorted(pos, key=lambda m: -info[m][3])[:30]: P(f"- {info[m][0]} mã | {info[m][3]} dòng | `{m[:110]!r}`")
    P("\n### 50 model_raw có dấu phân tách nhưng KHÔNG bị coi là nhiều mã (ngẫu nhiên): kiểm tra bỏ sót")
    for m in random.sample(neg, min(50, len(neg))): P(f"- {info[m][3]} dòng | `{m[:110]!r}`")
    P("\n### 20 mẫu nhập nhằng 'A / B' (ngẫu nhiên)")
    for m in random.sample(sorted(amb_set), min(20, len(amb_set))): P(f"- {info[m][3]} dòng | `{m[:110]!r}`")
    # ---------- Phương án 1: cờ ----------
    con.execute("create table mflag(model_raw varchar, n int)")
    con.executemany("insert into mflag values (?,?)", [(m, info[m][0]) for m in multi])
    P("\n## Phương án 1 — chỉ gắn cờ `model_nhieu_ma` (+ `so_ma_model`); không đổi key, không đổi giá\n")
    r = con.execute("""select count(distinct product_key) filter (where identity_tier='identified'),
          count(distinct product_key) filter (where identity_tier='identified' and f.model_raw is not null),
          count(*) filter (where identity_tier='identified' and f.model_raw is not null)
          from w left join mflag f using(model_raw)""").fetchone()
    pk = con.execute("""with x as (select product_key, count(*) n, count(*) filter (where m.model_raw is not null) nf,
                                    count(*) filter (where price_flag='none') sach, count(*) filter (where price_flag='none' and m.model_raw is null) sach_khong_co
                           from w left join mflag m using(model_raw) where identity_tier='identified' and product_key<>-1 group by 1)
                        select count(*), count(*) filter (where nf>0), count(*) filter (where nf*2>=n), count(*) filter (where sach>=3),
                               count(*) filter (where sach>=3 and nf*2<n), count(*) filter (where sach>=3 and nf=0), count(*) filter (where sach_khong_co>=3)
                        from x""").fetchone()
    P(f"- Sản phẩm identified: {pk[0]:,}. Có ít nhất 1 dòng model nhiều mã: {pk[1]:,} ({100*pk[1]/pk[0]:.2f}%); từ 50% dòng trở lên: {pk[2]:,}.")
    P(f"- Điều kiện hiện giá tham khảo (quyết định 23/11: ≥ 3 dòng sạch VÀ model không nhiều mã): chỉ ≥ 3 dòng sạch: {pk[3]:,} sản phẩm; thêm điều kiện 'dưới 50% dòng nhiều mã': {pk[4]:,} (mất {pk[3]-pk[4]:,}); 'không dòng nào nhiều mã': {pk[5]:,} (mất {pk[3]-pk[5]:,}); đếm ≥ 3 dòng sạch chỉ trong số dòng KHÔNG nhiều mã: {pk[6]:,}.")
    # ---------- Phương án 2: tách có trọng số ----------
    P("\n## Phương án 2 — tách thành nhiều mã, mỗi mã trọng số 1/n\n")
    P("Mỗi dòng nhiều mã (n mã, đặt giới hạn n ≤ 50 để tránh bảng cỡ) → n dòng ảo `(manufacturer_key, mã_loose, unit_compare)` trọng số 1/n, giá giữ nguyên `don_gia` (GIẢ ĐỊNH: mã trong danh sách cùng mức giá; sai khi các cỡ khác giá).")
    ex = con.execute("select source_id, model_raw, manufacturer_key, unit_compare, comparison_key, don_gia, price_flag from w where identity_tier='identified' and model_raw in (select model_raw from mflag where n<=50)").fetchall()
    new_rows = []; sk = 0
    for sid, mr, mk, uc, ock, price, pf in ex:
        codes, _ = split_codes(mr)
        for cc in codes:
            lc = ID.model_loose_key(ID._clean_text(cc))
            new_rows.append((f"{mk}|{lc}|{uc}", ock, price, 1 / len(codes), pf))
    big = con.execute("select count(*) from w where identity_tier='identified' and model_raw in (select model_raw from mflag where n>50)").fetchone()[0]
    existing = set(r[0] for r in con.execute("select distinct comparison_key from w where identity_tier='identified'").fetchall())
    newkeys = collections.Counter(k for k, *_ in new_rows)
    n_exist = sum(1 for k in newkeys if k in existing); n_new = len(newkeys) - n_exist
    P(f"- Dòng identified nhiều mã tách được (n ≤ 50): {len(ex):,} → {len(new_rows):,} dòng ảo (+{len(new_rows)-len(ex):,}); còn {big:,} dòng n > 50 chưa tách (danh sách cỡ/phụ kiện).")
    n_new3 = sum(1 for k, c in newkeys.items() if k not in existing and c >= 3)
    P(f"- Trong {n_new:,} key mới, số key có ≥ 3 dòng ảo: {n_new3:,} (còn lại chỉ 1–2 dòng ảo, chưa đủ để hiện giá tham khảo).")
    P(f"- Key tạo ra: {len(newkeys):,}; trùng key đang có: {n_exist:,}; key MỚI: {n_new:,} (so với {len(existing):,} key hiện tại → khoảng {len(existing)+n_new:,}, trong khi {len(set(r[1] for r in new_rows)):,} key cũ chứa dòng nhiều mã sẽ mất phần dòng đó).")
    # ảnh hưởng trung vị: key đã có và nhận thêm dòng
    price_by_key = collections.defaultdict(list)
    for k, p in con.execute("select comparison_key, don_gia from w where identity_tier='identified' and price_flag='none' and don_gia>0").fetchall(): price_by_key[k].append(p)

    def wmedian(vals):
        vals = sorted(vals); tot = sum(w for _, w in vals); acc = 0
        for v, w in vals:
            acc += w
            if acc >= tot / 2: return v
    shifts = []
    add = collections.defaultdict(list)
    for k, ock, price, w_, pf in new_rows:
        if k in price_by_key and pf == "none" and price: add[k].append((price, w_))
    for k, extra in add.items():
        base = [(p, 1.0) for p in price_by_key[k]]
        m0 = statistics.median(price_by_key[k]); m1 = wmedian(base + extra)
        if m0: shifts.append((abs(m1 / m0 - 1), k, m0, m1, len(base), len(extra)))
    P(f"- Key đã có nhận thêm dòng ảo sạch: {len(shifts):,}; trung vị đổi > 5%: {sum(1 for s in shifts if s[0] > 0.05):,} key; > 20%: {sum(1 for s in shifts if s[0] > 0.2):,} key. 15 key đổi nhiều nhất:")
    for s in sorted(shifts, reverse=True)[:15]: P(f"  - `{s[1][:70]}`: trung vị {s[2]:,.0f} → {s[3]:,.0f} (dòng thật {s[4]}, dòng ảo {s[5]})")
    P("\nNhận xét (để duyệt, không chọn thay): PA1 an toàn, không đổi số key/giá, chỉ ẩn giá tham khảo; PA2 tạo thêm rất nhiều key (xem số key mới ≥ 3 dòng ảo ở trên), tăng số dòng fact khoảng +441 nghìn (đổi hạt của fact: một dòng Silver thành nhiều dòng), dựa vào giả định cùng giá cho mọi mã trong ô và làm đổi trung vị của một phần key; cần quyết định cách tính trọng số khi tính trung vị và có cho key 'ảo' vào Gold hay không.")
    (OUT / "t3_model_nhieu_ma.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:40]))
