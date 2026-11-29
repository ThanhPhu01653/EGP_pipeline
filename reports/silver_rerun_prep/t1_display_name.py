"""Mục 1: mô phỏng làm sạch TÊN HIỂN THỊ hàng hóa (chỉ đọc Silver; không sửa code/config).
Luật mô phỏng clean_display_name(raw, model_raw):
  1. bỏ ký tự vô hình/BOM, nháy đầu chuỗi (' " ‘ ’ “ ”)
  2. nhiều dòng: chỉ lấy dòng đầu (sau khi bỏ dòng trống); (tùy chọn B, chỉ đo: nối các dòng nếu cả chuỗi <= 120 ký tự và không dòng sau nào mở đầu bằng gạch/số thứ tự -> tiêu đề bị ngắt dòng)
  3. gạch đầu dòng ( -, –, •, *, +, · ) + khoảng trắng; nếu ngay sau gạch là số đếm 1-3 chữ số rồi chữ cái ("- 02 Vít") thì bỏ luôn số đếm
  4. số thứ tự: "(30) ", "12. ", "7) " = 1-3 chữ số + [.)] + khoảng trắng + chữ cái (Unicode); hoặc "(30) " bất kể ký tự sau
  5. mã catalogue đứng đầu: token đầu (chữ-số, >= 4 ký tự, có chữ số) trùng model_raw (so sau khi bỏ ký tự không chữ-số) hoặc là một phần của model_raw -> bỏ
KHÔNG bỏ: tên hóa chất bắt đầu bằng số ("1-butanol", "1,10-phenanthroline", "1% ...", "2-MERCAPTOETHANOL", "4 - aminobenzen", "0,45% Sodium"):
tiêu chí phân biệt = chỉ bỏ số khi (a) đứng sau gạch đầu dòng, hoặc (b) có dạng "(n)", hoặc (c) dạng "n." / "n)" theo sau BỞI KHOẢNG TRẮNG rồi chữ cái;
mọi số dính liền với ký tự khác (",", "-", "%", "." + chữ số, "/") được giữ.
Đại diện sản phẩm: tên đã làm sạch xuất hiện nhiều nhất trong comparison_key (identified); hòa: tên NGẮN hơn, rồi thứ tự chữ. (Hiện tại: tên GỐC nhiều nhất, hòa theo thứ tự chữ: gold_load.build_products/mode_sql).
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/t1_display_name.py"""
import re, random, collections
from common import *

INVISIBLE = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d\u2060"))
QUOTES = "'\"‘’“”`´"
BULLET = re.compile(r"^[\s\-–—•*+·▪●○]+")
BULLET_COUNT = re.compile(r"^(\d{1,3})\s+(?=[^\W\d_])")
ORD_PAREN = re.compile(r"^\(\d{1,3}\)\s*")
ORD_DOT = re.compile(r"^\d{1,3}[.)]\s+(?=[^\W\d_])")
LIST_MARK = re.compile(r"^\s*([-–—•*+·]|\(?\d{1,3}[.)])\s")


def alnum(s):
    return re.sub(r"[\W_]+", "", (s or "").casefold())


def first_line(text):
    lines = [l.strip() for l in re.split(r"[\r\n]+", text) if l.strip()]
    return lines


import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else "first_line"   # first_line (A, theo yêu cầu) | join_short (B)


def clean_display_name(raw, model_raw=None, mode=None):
    mode = mode or MODE
    """Trả (tên đã làm sạch, danh sách luật đã áp). mode='first_line' (theo yêu cầu) hoặc 'join_short' (tùy chọn B, chỉ để đo)."""
    if raw is None:
        return None, []
    rules = []
    t = raw.translate(INVISIBLE)
    t0 = t
    t = t.lstrip(QUOTES + " \t")
    if t != t0.lstrip(" \t"):
        rules.append("nhay_dau")
    lines = first_line(t)
    if not lines:
        return "", rules
    if len(lines) > 1:
        if mode == "join_short" and len(" ".join(lines)) <= 120 and not any(LIST_MARK.match(l) for l in lines[1:]):
            t = " ".join(lines); rules.append("noi_dong_ngan")
        else:
            t = lines[0]; rules.append("dong_dau")
    else:
        t = lines[0]
    # lặp tối đa 2 lần: "- (3) Tên", "• 02 Tên"
    for _ in range(2):
        before = t
        m = BULLET.match(t)
        if m and m.end() > 0 and re.match(r"^[\s\-–—•*+·▪●○]*[\-–—•*+·▪●○]", t):
            t = t[m.end():]
            rules.append("gach_dau_dong")
            mc = BULLET_COUNT.match(t)
            if mc:
                t = t[mc.end():]; rules.append("so_dem_sau_gach")
        mp = ORD_PAREN.match(t)
        if mp:
            t = t[mp.end():]; rules.append("so_tt_ngoac")
        md = ORD_DOT.match(t)
        if md:
            t = t[md.end():]; rules.append("so_tt_cham")
        if t == before:
            break
    # mã catalogue đầu chuỗi trùng model
    if model_raw:
        parts = t.split(None, 1)
        if len(parts) == 2:
            tok = parts[0].strip(",;:()[]")
            at, am = alnum(tok), alnum(model_raw)
            ndig = sum(ch.isdigit() for ch in at)
            model_tokens = {alnum(x) for x in re.split(r"[\s,;/]+", model_raw) if x}
            code_like = (ndig >= 4 or ndig / max(len(at), 1) >= 0.4) and re.fullmatch(r"[\w\-./_*]+", tok)
            if len(at) >= 4 and code_like and (at == am or at in model_tokens) and re.search(r"[^\W\d_]", parts[1]):
                t = parts[1]; rules.append("ma_catalogue_trung_model")
    t = re.sub(r"\s+", " ", t).strip()
    return t, rules


if __name__ == "__main__":
    con = connect()
    rows = con.execute("""select comparison_key, equipment_name_raw, coalesce(model_raw,''), count(*) c from silver
                          where identity_tier='identified' and equipment_name_raw is not null and trim(equipment_name_raw)<>''
                          group by 1,2,3""").fetchall()
    allrows = con.execute("select count(*) from silver").fetchone()[0]
    # ---- đo theo dòng (chỉ identified vì Gold chỉ lấy tên đại diện cho sản phẩm identified); đo thêm theo dòng toàn Silver ----
    rule_rows = collections.Counter(); rule_names = collections.Counter(); changed_rows = 0; ident_rows = 0
    per_key_old = collections.defaultdict(collections.Counter); per_key_new = collections.defaultdict(collections.Counter)
    ex_rule = collections.defaultdict(list); model_of = {}
    digit_start_total = digit_start_changed = 0
    for key, name, model, c in rows:
        new, rules = clean_display_name(name, model)
        ident_rows += c
        per_key_old[key][name] += c; model_of.setdefault((key, name), model)
        per_key_new[key][new or name] += c
        base = re.sub(r"\s+", " ", name).strip()
        if new != base:
            changed_rows += c
        for r in set(rules):
            rule_rows[r] += c; rule_names[r] += 1
            if len(ex_rule[r]) < 400: ex_rule[r].append((name, new, model, c))
        if re.match(r"^\s*\d", name):
            digit_start_total += c
            if new != base: digit_start_changed += c
    def rep_old(cnt):
        return sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    def rep_new(cnt):
        return sorted(cnt.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]
    changed_keys = []
    def rep_alpha(cnt):
        return sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    n_alpha = sum(1 for k in per_key_old if re.sub(r"\s+", " ", rep_old(per_key_old[k])).strip() != rep_alpha(per_key_new[k]))
    for k in per_key_old:
        o, n = rep_old(per_key_old[k]), rep_new(per_key_new[k])
        on = re.sub(r"\s+", " ", o).strip()
        if on != n:
            cause = "làm sạch" if clean_display_name(o, model_of[(k, o)])[0] != on else "gộp/hòa"
            changed_keys.append((k, o, n, sum(per_key_old[k].values()), cause))
    out = []
    P = out.append
    P(f"# Mục 1 — Tên hiển thị hàng hóa (mô phỏng chỉ đọc), phương án nhiều dòng = {MODE}\n")
    P(f"Silver run hiện hành, dòng identified {ident_rows:,}; sản phẩm (comparison_key) {len(per_key_old):,}; tên gốc phân biệt (key, tên, model) {len(rows):,}.\n")
    P("## Ảnh hưởng\n")
    P(f"- Dòng identified có tên đổi sau làm sạch (so với tên gốc chỉ gộp khoảng trắng): {changed_rows:,} ({100*changed_rows/ident_rows:.2f}%).")
    by = collections.Counter(x[4] for x in changed_keys)
    P(f"- Sản phẩm đổi TÊN ĐẠI DIỆN: {len(changed_keys):,} / {len(per_key_old):,} ({100*len(changed_keys)/len(per_key_old):.2f}%); số dòng thuộc các sản phẩm đó: {sum(x[3] for x in changed_keys):,}. Theo nguyên nhân: tên đại diện CŨ bị làm sạch = {by['làm sạch']:,}; đại diện cũ sạch nhưng đổi vì đếm lại sau làm sạch (các biến thể gộp) hoặc hòa chọn tên ngắn hơn = {by['gộp/hòa']:,}.")
    P(f"- Nếu hòa vẫn theo THỨ TỰ CHỮ như hiện tại (không ưu tiên tên ngắn): sản phẩm đổi tên đại diện = {n_alpha:,} (chỉ do làm sạch/đếm lại); phần còn lại ({len(changed_keys)-n_alpha:,}) đổi chỉ vì luật 'hòa → tên ngắn hơn'.")
    P("- Theo luật (dòng identified | số tên gốc phân biệt):")
    for r, v in rule_rows.most_common(): P(f"  - `{r}`: {v:,} dòng | {rule_names[r]:,} tên")
    P(f"- Tên bắt đầu bằng chữ số (identified): {digit_start_total:,} dòng; trong đó bị luật đổi: {digit_start_changed:,} ({100*digit_start_changed/max(digit_start_total,1):.1f}%). Phần còn lại giữ nguyên (hóa chất, kích cỡ...).\n")
    # kiểm tra làm hỏng: tên đổi mà phần bị bỏ trông như chất hóa học / kích cỡ
    P("## Trường hợp luật có thể làm hỏng dữ liệu đúng (kiểm tra tất cả tên bắt đầu bằng chữ số bị đổi)\n")
    risky = []
    for key, name, model, c in rows:
        if re.match(r"^\s*\d", name):
            new, rules = clean_display_name(name, model)
            if new != re.sub(r"\s+", " ", name).strip():
                risky.append((c, name, new, rules))
    risky.sort(key=lambda x: -x[0])
    P(f"Tên bắt đầu bằng chữ số mà bị đổi: {len(risky):,} tên phân biệt. 40 tên nhiều dòng nhất:\n")
    P("| dòng | tên gốc | sau làm sạch | luật |\n|---|---|---|---|")
    for c, n, nn, r in risky[:40]: P(f"| {c} | `{n[:70]!r}` | `{nn[:60]}` | {','.join(sorted(set(r)))} |")
    # tên hóa chất được giữ
    kept = [(c, n) for key, n, m, c in rows if re.match(r"^\s*\d+[,\-%]|^\s*\d+\s*-\s|^\s*\d+\.\d", n) ]
    kept_changed = sum(1 for c, n in kept if clean_display_name(n)[0] != re.sub(r"\s+", " ", n).strip())
    P(f"\nTên dạng hóa chất/kích cỡ (số + `,` `-` `%` hoặc số thập phân ở đầu): {len(kept):,} tên phân biệt; bị luật đổi: {kept_changed:,}.")
    P("Ví dụ GIỮ nguyên: " + "; ".join(f"`{n[:40]}`" for c, n in sorted(kept, reverse=True)[:12]))
    ncat = [(c, n, m) for key, n, m, c in rows if re.match(r"^\s*\d{6,}\s+\S", n)]
    ncat_kept = [(c, n) for c, n, m in ncat if clean_display_name(n, m)[0] == re.sub(r"\s+", " ", n).strip()]
    ncat_dropped = [(c, n) for c, n, m in ncat if clean_display_name(n, m)[0] != re.sub(r"\s+", " ", n).strip()]
    P(f"\nMã >= 6 chữ số đứng đầu tên: {len(ncat):,} tên; luật bỏ vì trùng model: {len(ncat_dropped):,}; giữ vì không trùng model: {len(ncat_kept):,}. Ví dụ giữ: " + "; ".join(f"`{n[:45]}`" for c, n in sorted(ncat_kept, reverse=True)[:5]) + ". Ví dụ bỏ: " + "; ".join(f"`{n[:45]}`" for c, n in sorted(ncat_dropped, reverse=True)[:5]))
    # nhiều dòng: so sánh hai phương án
    ml = [(c, n) for key, n, m, c in rows if re.search(r"[\r\n]", n)]
    diff = [(c, n, clean_display_name(n, None, "first_line")[0], clean_display_name(n, None, "join_short")[0]) for c, n in ml]
    diff = [d for d in diff if d[2] != d[3]]
    P(f"\nTên nhiều dòng: {len(ml):,} tên ({sum(c for c, n in ml):,} dòng). Phương án B (nối dòng nếu ngắn <= 120 ký tự và dòng sau không phải gạch/số thứ tự) khác 'chỉ dòng đầu' ở {len(diff):,} tên. Ví dụ tiêu đề bị ngắt dòng mà 'dòng đầu' làm cụt:")
    for c, n, a, b in sorted(diff, reverse=True)[:8]: P(f"  - {n[:80]!r}: dòng đầu = `{a}` | nối = `{b}`")
    # ---- mẫu trước/sau ----
    random.seed(SEED)
    ck = sorted(changed_keys, key=lambda x: x[0])
    rnd = random.sample(ck, min(50, len(ck)))
    top = sorted(changed_keys, key=lambda x: -x[3])[:30]
    for title, sample in (("50 sản phẩm đổi tên đại diện, ngẫu nhiên (seed %d)" % SEED, rnd), ("30 sản phẩm đổi tên đại diện có nhiều dòng nhất", top)):
        P(f"\n## {title}\n")
        P("| dòng | nguyên nhân | trước | sau |\n|---|---|---|---|")
        for k, o, n, c, cz in sample: P(f"| {c} | {cz} | `{o[:80]!r}` | `{n[:80]}` |")
    # tên đại diện còn chứa gạch/số thứ tự sau luật?
    left = [(sum(per_key_new[k].values()), rep_new(per_key_new[k])) for k in per_key_new]
    left_bad = [x for x in left if re.match(r"^\s*[-–•*+·'\"]|^\(\d+\)|^\d{1,3}[.)]\s", x[1])]
    P(f"\n## Còn sót sau luật\nTên đại diện còn mở đầu bằng gạch/nháy/số thứ tự: {len(left_bad):,} sản phẩm. Ví dụ: " + "; ".join(f"`{n[:50]}`" for c, n in sorted(left_bad, reverse=True)[:8]))
    (OUT / f"t1_display_name_{MODE}.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:22]))
