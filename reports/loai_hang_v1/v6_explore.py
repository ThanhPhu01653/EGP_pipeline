"""Khảo sát v6 (task 29/11 (4), phần B): chạy trên work db (Silver 23/11 run 20261123_231420_184449), chỉ đọc.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v6_explore.py <chủ đề>"""
import sys, re, collections
import loai_hang as L
from common import ROOT, connect
cat = L.default_catalog(ROOT)
con = connect(read_only=True)
prods = con.execute("select p.comparison_key, p.base_unit, p.n_rows, p4.ten_hien_thi from prod p join prod4 p4 using(comparison_key)").fetchall()
res = {}
cache = {}
for k, u, n, name in prods:
    name = name or ""
    if name not in cache:
        cache[name] = cat.classify(name)
    res[k] = cache[name]
topic = sys.argv[1] if len(sys.argv) > 1 else "heads"
if topic == "heads":
    c = collections.Counter()
    ex = {}
    for k, u, n, name in prods:
        r = res[k]
        if r.ma_ho in ("SH", "SH-DTS"):
            h = cat.head_noun(L.norm(L.strip_list_label(name or "")))
            c[h] += 1
            ex.setdefault(h, name[:90])
    for h, n in c.most_common(70):
        print(n, h, "|", ex[h])
if topic == "ong":
    for k, u, n, name in prods:
        r = res[k]
        if r.ma_ho in ("SH", "SH-DTS") and cat.head_noun(L.norm(L.strip_list_label(name or ""))) in ("ong", "chi", "duong"):
            print(r.ma_loai_hang, n, "|", (name or "")[:100])
if topic == "title":
    # thử: mã Latin ngắn (2-4 ký tự ASCII) viết Hoa chữ đầu + thường (Alt, Glu, Cre) không phải mã
    orig = L.norm_latin
    TITLE = re.compile(r"(?<![^\W_])[A-Z][a-z]{1,3}(?![^\W_])")
    def nl2(text):
        if text is None:
            return ""
        t = re.sub(r"[^\W_]+", lambda m: "§" if TITLE.fullmatch(m.group(0)) else m.group(0), str(text))
        return orig(t)
    L.norm_latin = nl2
    cat2 = L.default_catalog(ROOT)
    cache2 = {}
    diff = []
    for k, u, n, name in prods:
        name = name or ""
        if name not in cache2:
            cache2[name] = cat2.classify(name)
        a, b = res[k], cache2[name]
        if a.ma_loai_hang != b.ma_loai_hang:
            diff.append((n, k, name, a.ma_loai_hang, b.ma_loai_hang, b.ly_do))
    print("sản phẩm đổi:", len(diff), "dòng:", sum(d[0] for d in diff))
    toks = collections.Counter()
    for n, k, name, a, b, why in diff:
        for m in re.finditer(r"[^\W_]+", name):
            if TITLE.fullmatch(m.group(0)):
                toks[m.group(0)] += 1
    print(toks.most_common(25))
    for d in sorted(diff, key=lambda d: -d[0])[:25]:
        print(d[0], "|", d[2][:90], "|", d[3], "->", d[4], d[5])
if topic == "cal":
    c = collections.Counter(); ex = {}; sh = collections.Counter()
    for k, u, n, name in prods:
        t = L.norm(L.strip_list_label(name or ""))
        for m in re.finditer(r"[a-z0-9]+", t):
            w = m.group(0)
            if "cal" in w and w != "cal":
                c[w] += 1; ex.setdefault(w, (name or "")[:80])
                if res[k].ma_ho in ("SH", "SH-DTS"):
                    sh[w] += 1
    print("tổng token khác nhau chứa 'cal':", len(c))
    for w, n in c.most_common(80):
        pos = "đầu" if w.startswith("cal") else ("cuối" if w.endswith("cal") else "giữa")
        print(f"{n:5d} sh={sh[w]:4d} {pos:5s} {w:22s} | {ex[w]}")
if topic == "multi":
    import random
    L.FEATURES["nhieu_chat_cau_truc"] = False
    c0 = L.default_catalog(ROOT); cc = {}
    before = {}
    for k, u, n, name in prods:
        name = name or ""
        if name not in cc:
            cc[name] = c0.classify(name)
        before[k] = cc[name]
    L.FEATURES["nhieu_chat_cau_truc"] = True
    changed = [(k, n, name) for k, u, n, name in prods if res[k].ma_loai_hang != before[k].ma_loai_hang]
    print("đổi:", len(changed))
    kinds = collections.Counter(((before[k].ma_loai_hang or "(" + (before[k].ly_do or "") + ")").split(".")[0], (res[k].ma_loai_hang or "(" + (res[k].ly_do or "") + ")").split(".")[0]) for k, n, name in changed)
    print(kinds.most_common(12))
    print("--- 90 ca đổi loại (đã có loại hàng trước đó)")
    for k, n, name in changed:
        if before[k].ma_loai_hang and res[k].ma_loai_hang:
            print(f"  {before[k].ma_loai_hang} -> {res[k].ma_loai_hang} | {(name or '')[:120]}")
    rng = random.Random(1)
    gained = [x for x in changed if not before[x[0]].ma_loai_hang]
    print("--- 40 ca ngẫu nhiên gán thêm (", len(gained), ")")
    for k, n, name in rng.sample(gained, min(40, len(gained))):
        print(f"  {res[k].ma_loai_hang} | {(name or '')[:140]}")
    tok = collections.Counter()
    for k, n, name in changed:
        t = L.norm(L.strip_list_label(name or ""))
        seg = t.rsplit(":", 1)[1] if ":" in t else t
        for part in re.split(r"\s*[,;/]\s*|\s+va\s+", seg):
            m = re.match(r"\s*([a-z][a-z0-9.\-]*)", part)
            if m: tok[m.group(1)] += 1
    print("từ đầu mục hay gặp:", tok.most_common(60))
