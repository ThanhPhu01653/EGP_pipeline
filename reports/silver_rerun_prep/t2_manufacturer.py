"""Mục 2: mô phỏng sửa HÃNG (chỉ đọc Silver + tính lại manufacturer_key bằng identity.manufacturer_key với alias đã vá trong bộ nhớ; không sửa config).
(0) kiểm tra khung mô phỏng: tính lại key bằng alias hiện hành phải trùng manufacturer_key trong Silver.
(a) An Phú: bỏ 3 alias ('an phú', 'dược phẩm và thiết bị y tế an phú', 'dược phẩm và tbyt an phú') -> mỗi key riêng; phương án a2: hai key dược phẩm gộp vào cụm 'cpdp và tbyt an phú' đã có.
(b) cờ ô hãng dạng danh sách đánh số ("1 1 eizo ... 1 2 ...", "1 arrow ... 2 arrow ...").
(c) tên đại diện: key đại diện là địa danh trần; tên hiển thị (mode manufacturer_raw) là địa danh trần hoặc thừa hậu tố pháp lý.
(d) Sterimed: bỏ alias của chuỗi ghép "s.r.o Séc ... SAS Pháp".
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/t2_manufacturer.py"""
import re, random, collections, copy
from common import *
from equipment_normalization import identity as ID
from equipment_normalization import identity_fixes as fx

ID.load_rules()
BASE_ALIASES = dict(ID.IDENTITY_RULES["aliases"])
con = connect()
raws = con.execute("select manufacturer_raw, manufacturer_key, count(*) c from silver where manufacturer_raw is not null group by 1,2").fetchall()
nrows_total = con.execute("select count(*) from silver").fetchone()[0]


def keys_with(aliases):
    ID.manufacturer_key.cache_clear()          # manufacturer_key có lru_cache: bắt buộc xóa khi đổi alias
    ID.IDENTITY_RULES["aliases"] = aliases
    cache = {}
    for raw, _, _ in raws:
        if raw not in cache:
            cache[raw] = ID.manufacturer_key(raw)
    ID.IDENTITY_RULES["aliases"] = BASE_ALIASES
    ID.manufacturer_key.cache_clear()
    return cache

out = []; P = out.append
P("# Mục 2 — Hãng (mô phỏng chỉ đọc)\n")
base = keys_with(BASE_ALIASES)
match = sum(c for raw, k, c in raws if base[raw]["manufacturer_key"] == k)
P(f"## 0. Kiểm tra khung mô phỏng\nTính lại `manufacturer_key` bằng `identity.manufacturer_key` với alias hiện hành: khớp Silver {match:,}/{sum(c for _, _, c in raws):,} dòng có hãng ({100*match/sum(c for _, _, c in raws):.3f}%). Phần lệch (nếu có) do Silver áp thêm bước sau khóa (sửa định danh) nên số dưới đây là mô phỏng gần đúng, không phải kết quả Silver.\n")
diff_k = [(raw, k, base[raw]["manufacturer_key"], c) for raw, k, c in raws if base[raw]["manufacturer_key"] != k]
if diff_k:
    P("Ví dụ lệch: " + "; ".join(f"`{r[:40]}`: Silver `{k}` vs tính lại `{n}` ({c})" for r, k, n, c in sorted(diff_k, key=lambda x: -x[3])[:6]) + "\n")

# comparison_key: cần model_loose, unit_compare theo từng (raw, model_loose, unit_compare)
ck = con.execute("""select manufacturer_raw, model_loose, unit_compare, comparison_key, identity_tier, count(*) c from silver
                    where manufacturer_raw is not null group by all""").fetchall()


def impact(new_map, title, focus_old_keys):
    """So sánh key cũ (Silver) với key mới cho các dòng thuộc focus_old_keys. Trả markdown + thống kê."""
    moved = collections.Counter(); rows_moved = 0; rows_ident_moved = 0
    old_ck = set(); new_ck = set(); split = collections.defaultdict(set); example = {}
    old_by_new = collections.defaultdict(set); pairs = collections.Counter()
    for raw, ml, uc, oldck, tier, c in ck:
        ok = base[raw]["manufacturer_key"]
        nk = new_map[raw]["manufacturer_key"]
        silver_key = oldck.split("|")[0] if oldck else None
        if ok in focus_old_keys or nk in focus_old_keys:
            pass
        if ok != nk:
            rows_moved += c
            moved[(ok, nk)] += c
            if tier == "identified":
                rows_ident_moved += c
                old_ck.add(oldck); new_ck.add(f"{nk}|{ml}|{uc}")
                split[oldck].add(nk)
                old_by_new[f"{nk}|{ml}|{uc}"].add(oldck)
                example.setdefault(oldck, raw); pairs[(oldck, f"{nk}|{ml}|{uc}")] += c
    nsplit = sum(1 for v in split.values() if len(v) > 1)
    s = [f"### {title}", f"- Dòng đổi `manufacturer_key`: {rows_moved:,} ({100*rows_moved/nrows_total:.3f}% Silver); trong đó identified: {rows_ident_moved:,}.",
         f"- `comparison_key` bị ảnh hưởng (identified): {len(old_ck):,} key cũ → {len(new_ck):,} key mới; key cũ tách thành ≥ 2 key mới: {nsplit:,}."]
    s.append("- Chuyển key (cũ → mới: dòng), 12 lớn nhất: " + "; ".join(f"`{o}`→`{n}`: {c:,}" for (o, n), c in moved.most_common(12)))
    impact.pairs = pairs
    return "\n".join(s), moved, old_ck, new_ck, split

# ---------------- (a) An Phú ----------------
P("## (a) Cụm An Phú\n")
AP_REMOVE = ["an phú", "dược phẩm và thiết bị y tế an phú", "dược phẩm và tbyt an phú"]
al_a = {k: v for k, v in BASE_ALIASES.items() if k not in AP_REMOVE}
map_a = keys_with(al_a)
ap_focus = {k for k, v in BASE_ALIASES.items() if "an phú" in k or "an phú" in v} | {"đầu tư y tế an phú"}
txt, moved_a, oc, nc, split = impact(map_a, "Phương án a1: chỉ bỏ 3 alias (mỗi tên thành key riêng)", ap_focus)
P(txt)
al_a2 = dict(al_a); al_a2.update({"dược phẩm và thiết bị y tế an phú": "cpdp và tbyt an phú", "dược phẩm và tbyt an phú": "cpdp và tbyt an phú"})
map_a2 = keys_with(al_a2)
txt2, moved_a2, _, _, _ = impact(map_a2, "Phương án a2: bỏ 'an phú'; hai tên dược phẩm gộp vào cụm `cpdp và tbyt an phú` (pháp nhân Cổ phần Dược phẩm và TBYT An Phú đã có 69 dòng ở key này)", ap_focus)
P(txt2)
pairs_a1 = None
txt_tmp, _, _, _, _ = impact(map_a, "tmp", ap_focus); pairs_a1 = impact.pairs
random.seed(SEED)
for lab, pr in (("a1", pairs_a1),):
    items = sorted(pr.items(), key=lambda kv: kv[0])
    rnd = random.sample(items, min(50, len(items))); top = sorted(pr.items(), key=lambda kv: -kv[1])[:30]
    for title, smp in ((f"50 mẫu ngẫu nhiên (seed {SEED}) — comparison_key cũ → mới, phương án {lab}", rnd), (f"30 cặp nhiều dòng nhất — phương án {lab}", top)):
        P(f"\n{title}\n\n| dòng | key cũ | key mới |\n|---|---|---|")
        for (o, n), c in smp: P(f"| {c} | `{o[:60]}` | `{n[:60]}` |")
# raw đang ở key đầu tư y tế an phú nhưng trông là pháp nhân dược phẩm
cur = [(raw, c) for raw, k, c in raws if map_a[raw]["manufacturer_key"] == "đầu tư y tế an phú"]
dp = [(r, c) for r, c in cur if re.search(r"dược phẩm|dp|cpdp|tbyt|thiết bị y tế", r, re.I) and not re.search(r"đầu tư", r, re.I)]
P(f"Sau a1, key `đầu tư y tế an phú` còn {sum(c for _, c in cur):,} dòng / {len(cur)} chuỗi gốc; trong đó {sum(c for _, c in dp):,} dòng ({len(dp)} chuỗi) có chữ 'dược phẩm / DP / TBYT' và không có 'đầu tư' trong chuỗi gốc — nghi vẫn là pháp nhân dược phẩm:")
P("  " + "; ".join(f"`{r[:60]}` ({c})" for r, c in sorted(dp, key=lambda x: -x[1])[:8]))
keep = [(r, c) for r, c in cur if re.search(r"đầu tư", r, re.I)]
P(f"  Chuỗi gốc có chữ 'đầu tư' (đúng pháp nhân Đầu tư Y tế An Phú): {sum(c for _, c in keep):,} dòng ({len(keep)} chuỗi). Chuỗi gốc chỉ là 'An Phú' trần: {sum(c for r, c in cur if r.strip().lower() in ('an phú','an phu')):,} dòng (không phân biệt được).\n")
if len(sys.argv) > 99: pass

# ---------------- (d) Sterimed ----------------
P("## (d) Sterimed\n")
ST_REMOVE = ["sterimed s r o séc eu sterimed sas pháp eu"]
al_d = {k: v for k, v in BASE_ALIASES.items() if k not in ST_REMOVE}
map_d = keys_with(al_d)
txtd, moved_d, _, _, _ = impact(map_d, "Bỏ alias chuỗi ghép s.r.o Séc / SAS Pháp", {k for k in BASE_ALIASES if "sterimed" in k} | {"sterimed surgicals india"})
P(txtd)
st_raw = [(r, base[r]["manufacturer_key"], map_d[r]["manufacturer_key"], c) for r, k, c in raws if re.search(r"sterimed", r, re.I)]
P("Chuỗi gốc chứa 'sterimed' (key hiện tại → key sau sửa: dòng):\n")
for r, k0, k1, c in sorted(st_raw, key=lambda x: -x[3])[:14]: P(f"  - `{r.strip()[:70]!r}`: `{k0}` → `{k1}`: {c}")
P("\nHạn chế: chuỗi `STERIMED s.r.o` (3 dòng) và `Sterimed` (19 dòng, xuất xứ Ấn Độ) cùng ra core key `sterimed`, nên bỏ alias không tách được hai chuỗi này; cần luật theo chuỗi gốc (config mới) nếu muốn tách. 13 dòng, ảnh hưởng nhỏ.\n")

# ---------------- (b) danh sách đánh số ----------------
P("## (b) Ô hãng dạng danh sách đánh số\n")
NUMLIST = re.compile(r"(?:^|[\s;,(])1\s*[.)\-:]?\s+\S.*?[\s;,(]2\s*[.)\-:]?\s+\S", re.S)
hits = [(r, c) for r, k, c in raws if NUMLIST.search(r)]
tier = {}
for raw, ml, uc, oldck, t, c in ck:
    if NUMLIST.search(raw): tier[t] = tier.get(t, 0) + c
P(f"Chuỗi gốc khớp mẫu 'số 1 ... số 2 ...': {len(hits):,} chuỗi / {sum(c for _, c in hits):,} dòng ({100*sum(c for _, c in hits)/nrows_total:.3f}%); theo tier: {tier}.")
random.seed(SEED)
P("Mẫu 15 chuỗi (ngẫu nhiên, seed): " + "; ".join(f"`{r.replace(chr(10),' ')[:80]}`" for r, c in random.sample(hits, min(15, len(hits)))))
# kiểm tra dương tính giả: khớp nhưng không có chữ trước số 2 giống chữ sau số 1
fp = [(r, c) for r, c in hits if not re.search(r"(?:^|[\s;,(])1\s*[.)\-:]?\s+\D{4,}.*[\s;,(]2\s*[.)\-:]?\s+\D{4,}", r, re.S)]
P(f"\nTrong đó không có ≥ 4 ký tự chữ giữa/sau mỗi số (nghi dương tính giả, vd 'Model 1 2'): {len(fp)} chuỗi: " + "; ".join(f"`{r[:50]}`" for r, c in fp[:6]))
big = sorted(hits, key=lambda x: -x[1])[:15]
P("\n15 chuỗi nhiều dòng nhất:\n")
for r, c in big: P(f"  - ({c}) `{r.replace(chr(10),' ')[:100]}` → key `{base[r]['manufacturer_key'][:70]}`")
P("\nĐề xuất: chỉ GẮN CỜ `manufacturer_nhieu_hang` (không đổi key); tách hãng từng phần là việc khác.\n")

# ---------------- (c) tên đại diện ----------------
P("## (c) Tên đại diện\n")
alias_targets = collections.Counter(BASE_ALIASES.values())
tgt_bare = [(t, n) for t, n in alias_targets.items() if fx.is_bare_name(t)]
P(f"- Đích alias (key đại diện) là địa danh/từ chung trần: {len(tgt_bare)} / {len(alias_targets)} cụm: " + "; ".join(f"`{t}` (gồm {n} alias)" for t, n in sorted(tgt_bare, key=lambda x: -x[1])[:10]))
key_rows = collections.Counter(); key_raws = collections.defaultdict(collections.Counter)
for raw, k, c in raws:
    key_rows[k] += c; key_raws[k][raw] += c
bare_keys = [(k, key_rows[k]) for k in key_rows if k and fx.is_bare_name(k)]
P(f"- Key hãng (toàn Silver, kể cả không alias) là địa danh/từ chung trần: {len(bare_keys)} key, {sum(c for _, c in bare_keys):,} dòng (vd " + "; ".join(f"`{k}` {c}" for k, c in sorted(bare_keys, key=lambda x: -x[1])[:8]) + ").")
# đại diện thay thế: thành viên không bare, nhiều dòng nhất, trong cụm alias
cl = collections.defaultdict(set)
for a, t in BASE_ALIASES.items(): cl[t].add(a); cl[t].add(t)
rep_changes = []
for t, mem in cl.items():
    if fx.is_bare_name(t):
        elig = [m for m in mem if not fx.is_bare_name(m) and m in key_rows]
        if elig: rep_changes.append((t, sorted(elig, key=lambda m: (-key_rows[m], m))[0], key_rows[t]))
P(f"- Cụm có đích là địa danh trần và còn thành viên khác: {len(rep_changes)}; đại diện thay thế đề xuất: " + "; ".join(f"`{t}`→`{n}` ({c})" for t, n, c in sorted(rep_changes, key=lambda x: -x[2])[:8]))
# ứng viên địa danh trần: key một token, là token đầu của >= 5 key khác (thành phố/tỉnh thường như vậy; thương hiệu cũng có thể) -> chủ dự án duyệt tay
first_tok = collections.Counter()
for k in key_rows:
    if k: first_tok[k.split()[0]] += 1
cand = [(k, key_rows[k], first_tok[k] - 1) for k in key_rows if k and len(k.split()) == 1 and first_tok[k] - 1 >= 5 and not fx.is_bare_name(k)]
cand.sort(key=lambda x: -x[1])
P(f"\n- Ứng viên địa danh trần CHƯA nằm trong `PLACE_NAMES` (key một từ và là từ đầu của >= 5 key khác): {len(cand)} key, {sum(c for _, c, _ in cand):,} dòng. Danh sách 40 key nhiều dòng nhất để chủ dự án duyệt (có cả thương hiệu thật như `abbott`, `mindray`, không tự đưa vào luật): " + "; ".join(f"`{k}` ({c})" for k, c, n in cand[:40]))
SUF = re.compile(r"(?:[\s,.;&-]+(?:co\.?,?\s*ltd\.?|ltd\.?\s*[sş]ti\.?|[sş]ti\.?|ltd\.?|limited|pvt\.?|private|s\.?a\.?e\.?|s\.?a\.?s?\.?|s\.?r\.?l\.?|s\.?p\.?a\.?|gmbh(?:\s*&?\s*co\.?\s*kg)?|ag|kg|inc\.?|incorporated|llc\.?|corp(?:oration)?\.?|b\.?v\.?|n\.?v\.?|pte\.?|sdn\.?\s*bhd\.?|s\.?r\.?o\.?|oy|co\.?|san\.?|tic\.?|ticaret|sanayi|ve|anonim|[sş]irketi))+\s*$", re.I)
LABEL = re.compile(r"^(hãng|máy|số|nhà sản xuất|cơ sở|model|xuất xứ|\d+[.)]|\W)", re.I)


def strip_suffix(name):
    s_ = name.strip()
    for _ in range(3):
        n = SUF.sub("", s_).strip(" ,.;/&-")
        if n == s_ or len(n) < 3: break
        s_ = n
    return s_


def clean_raw(r):
    """Chuỗi gốc -> tên hiển thị gọn: dòng đầu, bỏ gạch đầu, cắt phần sau ' / ' hoặc '/ ' (kèm nước), bỏ hậu tố pháp lý. Trả None nếu trông như nhãn/danh sách (giữ nguyên chuỗi gốc)."""
    if not r: return None
    first = [l.strip() for l in re.split(r"[\r\n]+", r) if l.strip()]
    if not first: return None
    t = re.sub(r"^[\s\-–•*+·]+", "", first[0])
    if ":" in t or LABEL.match(t) or re.search(r"\b[12]\.\s", t): return None
    t = re.split(r"\s+/\s*|/\s+(?=[A-ZĐÀ-Ỹ])", t)[0]
    t = strip_suffix(t)
    return t if len(t) >= 4 else None


def display_old(k):
    return sorted(key_raws[k].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def display_new(k):
    best = collections.Counter()
    for r, c in key_raws[k].items():
        t = clean_raw(r)
        if t and not fx.is_bare_name(ID.manufacturer_key(t)["manufacturer_key"] or ""): best[t] += c
    if not best: return display_old(k).strip()
    return sorted(best.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]

chg = []
for k in [k for k in key_rows if k]:
    o, n = display_old(k), display_new(k)
    if re.sub(r"\s+", " ", o).strip() != n: chg.append((k, o, n, key_rows[k]))
suf_old = [x for x in chg if SUF.search(re.split(r"\s+/\s*", x[1].strip())[0])]
P(f"- Tên hiển thị (mode chuỗi gốc, như `dim_hang.ten_hien_thi`) → đề xuất: dòng đầu, bỏ phần sau ' / ' (nước), bỏ hậu tố pháp lý (Co., Ltd, Sti, S.A.E, GmbH & Co. KG...), bỏ nhãn/danh sách (giữ nguyên nếu không làm sạch được), tránh chuỗi gốc là địa danh trần. Key đổi tên hiển thị: {len(chg):,} / {sum(1 for k in key_rows if k):,}; dòng: {sum(c for *_, c in chg):,}; bản cũ có hậu tố pháp lý: {len(suf_old):,} key.")
random.seed(SEED)
P("\n50 key ngẫu nhiên đổi tên hiển thị (seed):\n\n| dòng | trước | sau |\n|---|---|---|")
for k, o, n, c in random.sample(chg, min(50, len(chg))): P(f"| {c} | `{o.strip()[:60]!r}` | `{n[:60]}` |")
P("\n30 key nhiều dòng nhất đổi tên hiển thị:\n\n| dòng | trước | sau |\n|---|---|---|")
for k, o, n, c in sorted(chg, key=lambda x: -x[3])[:30]: P(f"| {c} | `{o.strip()[:60]!r}` | `{n[:60]}` |")
for k in ("đầu tư y tế an phú", "wujiang", "tianjin", "aysam ortopedi ve tibbi aletler san tic ltd sti", "pharmaplast s a e"):
    if k in key_rows: P(f"- Ca đã biết `{k}` ({key_rows[k]} dòng): `{display_old(k).strip()}` → `{display_new(k)}`")
allk = sorted(key_rows.items(), key=lambda kv: -kv[1]); tot_k = sum(c for _, c in allk)
P("\nĐộ phủ nếu làm danh sách tên hiển thị THỦ CÔNG theo key nhiều dòng nhất: " + "; ".join(f"top {n}: {100*sum(c for _, c in allk[:n])/tot_k:.1f}% dòng có hãng" for n in (100, 300, 500, 1000, 3000)))
P("\nCa thất bại của regex (nhìn thấy ở các ca đã biết ở trên): key `wujiang` ra tên hiển thị `Wujiang` (chuỗi gốc trần 'Wujiang' thắng vì không nằm trong PLACE_NAMES); `Aysam ... San. Tic. Ltd. Sti` còn sót 'San. Tic' nếu danh sách hậu tố thiếu từ Thổ Nhĩ Kỳ; cụm An Phú vẫn hiện 'An Phú' (chuỗi gốc phổ biến nhất). Kết luận: regex một mình chưa đủ; cần danh sách ghi đè cho key lớn hoặc chủ dự án chọn phương án.")
P("\nHạn chế: bỏ hậu tố bằng regex có thể cắt nhầm; kiểm 50 mẫu trước khi áp. Chỉ áp cho TÊN HIỂN THỊ, không đổi key. Chuỗi gốc là danh sách/nhãn không được làm sạch (giữ nguyên) — xem mục (b).")
(OUT / "t2_manufacturer.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:60]))
