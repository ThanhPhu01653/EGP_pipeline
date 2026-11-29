"""Q2: trường Bronze nào mang thông tin nhóm TBYT / phân loại A-B-C-D / số lưu hành. Đọc streaming toàn bộ 183 file JSONL (chỉ đọc)."""
import json, re, glob, collections
files = sorted(glob.glob("data/bronze/equipments/**/*.jsonl", recursive=True))
n = 0
present = collections.Counter(); nonempty = collections.Counter()
types = collections.Counter(); tabs = collections.Counter(); chung = collections.Counter(); bid = collections.Counter()
hits = collections.Counter(); ex = collections.defaultdict(list)
R = {"nhom_1_6": re.compile(r"\bnhóm\s*[1-6]\b", re.I), "loai_ABCD": re.compile(r"\b(loại|lớp|phân loại|class)\s*:?\s*[ABCD]\b"), "phan_loai": re.compile(r"phân loại\s+(trang thiết bị|TTBYT|A|B|C|D)", re.I),
     "tieu_chuan_ISO_CE": re.compile(r"\b(ISO\s*13485|CE\b|FDA)", re.I), "so_dang_ky": re.compile(r"(số đăng ký|SĐK|GPLH|GPNK|VS-|VD-|VN-)", re.I)}
for f in files:
    for line in open(f, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        d = json.loads(line); n += 1
        for k, v in d.items():
            present[k] += 1
            if v not in (None, "", [], {}) and not (isinstance(v, str) and not v.strip()): nonempty[k] += 1
        types[d.get("type")] += 1; tabs[d.get("tab")] += 1; bid[d.get("bidForm")] += 1
        c = (d.get("chungLoai") or "").strip()
        if c: chung[c[:60]] += 1
        for fld in ("tenThietBi", "cauHinh", "chungLoai", "kyMaHieu", "nhanHieu"):
            t = d.get(fld) or ""
            for name, rx in R.items():
                if rx.search(t):
                    hits[(fld, name)] += 1
                    if len(ex[(fld, name)]) < 2: ex[(fld, name)].append((m := rx.search(t)) and t[max(0, m.start()-40): m.end()+40].replace("\n", " "))
print("files", len(files), "dòng", n)
print("\ntrường | có khóa | khác rỗng | % khác rỗng")
for k in sorted(present, key=lambda k: -nonempty[k]): print(f"{k:24s} {present[k]:8d} {nonempty[k]:8d} {100*nonempty[k]/n:6.2f}%")
print("\ntype", types.most_common(5)); print("tab", tabs.most_common(5)); print("bidForm", bid.most_common(8))
print("\nchungLoai top 25 (khác rỗng)", sum(chung.values())); [print("  ", x) for x in chung.most_common(25)]
print("\nkhớp regex trong văn bản (trường, mẫu) -> số dòng và %"); 
for k, v in sorted(hits.items(), key=lambda kv: -kv[1]): print(" ", k, v, f"{100*v/n:.2f}%", ex[k])
