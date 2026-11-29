"""Sinh config/product_group_rules.json từ khung đã duyệt + Phụ lục 01 (config/reference/bhyt_phu_luc_01.csv).
Chạy một lần khi đổi khung: cd /project && .venv-docker/bin/python reports/silver_final/build_product_group_rules.py
Silver KHÔNG chạy script này (chỉ đọc JSON đã sinh)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, json, re, unicodedata
from pathlib import Path
ROOT = project_root()
TONE = [("oá", "óa"), ("oà", "òa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"), ("oé", "óe"), ("oè", "òe"), ("uý", "úy"), ("uỳ", "ùy"), ("uỷ", "ủy"), ("uỹ", "ũy"), ("uỵ", "ụy")]
def norm(s):
    s = unicodedata.normalize("NFC", (s or "").casefold())
    for a, b in TONE: s = s.replace(a, b)
    return s
def toks(s): return re.findall(r"[^\W_]+", norm(s))
ALT_WHITELIST = {"nẹp", "vít", "ghim", "lồng"}
MARK = re.compile(r"\s*(?:;|:|\(|\s-\s|\s(?:các loại|các cỡ|dùng|sử dụng|bao gồm|có|kèm|gồm|loại|làm bằng|bằng|cho|để|trong|của)(?=\s|$))")
def alternatives(name):
    """Các cụm danh từ đầu tên mục: cắt ở dấu hiệu mô tả (không cắt ở dấu phẩy), rồi tách theo dấu phẩy.
    Cụm đầu = cụm danh từ đầu tên mục (đúng mô phỏng trước); các cụm sau dấu phẩy là phương án đồng nghĩa trong tên mục."""
    n = re.sub(r"\s+", " ", name.casefold()).strip()
    m = MARK.search(n); clause = n[:m.start()] if m else n
    out = []
    for a in clause.split(","):
        a = re.sub(r"(\s+(các loại|các cỡ|dùng|sử dụng))+$", "", a.strip(" .-")).strip(" .-")
        if a: out.append(a)
    # Chỉ giữ cụm đầu + vài cụm sau dấu phẩy được chọn tay (đinh, nẹp, vít -> N07 theo quyết định 31/10);
    # các cụm sau dấu phẩy khác trong Phụ lục là mảnh liệt kê ("dị vật", "bệnh phẩm", "thành bụng"...), không dùng.
    return out[:1] + [a for a in out[1:] if a in ALT_WHITELIST]
STOP = {"ống", "túi", "dụng cụ", "kim", "bơm", "vật liệu", "thông", "bộ", "keo", "khóa", "dây", "miếng", "cái", "thiết bị", "hệ thống", "dung dịch", "máy", "đầu", "van", "bóng", "nắp", "bút", "các", "bộ dụng cụ",
        "khung", "đai", "lọ", "hộp", "bao", "da", "rọ", "tấm", "màng", "mặt nạ", "kìm", "đè lưỡi"}
STOP -= {"mặt nạ", "kìm", "đè lưỡi"}      # 3 cụm này đủ cụ thể, dùng ở bản mô phỏng trước
EXCLUDE_N01 = {"dung dịch tẩy rửa dụng cụ"}
L = lambda a, b: f"{a} / {b}"
HC, VT, MAY, KHAC = "Hóa chất, sinh phẩm xét nghiệm", "Vật tư y tế", "Máy, thiết bị y tế", "Vật tư, vật phẩm khác"
PXN, PHIM, DDR, VAI, LK = "Vật tư phòng xét nghiệm", "Phim, giấy in", "Dung dịch rửa máy, khử khuẩn dụng cụ", "Đồ vải, trang phục", "Linh kiện, phụ kiện máy"
DCPT, KHI, KHAC2, CPL = "Dụng cụ phẫu thuật, thủ thuật", "Khí y tế", "Khác", "Chưa phân loại"
G = lambda l1, l2: L(l1, l2)
groups = {G(HC, HC): {"l1": HC, "l2": HC}, **{G(VT, f"N0{i}"): {"l1": VT, "l2": f"N0{i}"} for i in range(1, 10)}, G(MAY, MAY): {"l1": MAY, "l2": MAY},
          **{G(KHAC, x): {"l1": KHAC, "l2": x} for x in (PXN, PHIM, DDR, VAI, LK, DCPT, KHI, KHAC2, CPL)}}
rows = list(csv.DictReader(open(ROOT / "config/reference/bhyt_phu_luc_01.csv", encoding="utf-8-sig")))
assert len(rows) == 351
kw, origin = {}, {}
def add(g, phrase, src):
    t = " ".join(toks(phrase))
    if not t: return
    lst = kw.setdefault(g, [])
    if t not in lst: lst.append(t); origin[f"{g}|{t}"] = src
dropped = []
for r in rows:
    g = G(VT, r["nhom"])
    for i, a in enumerate(alternatives(r["ten_muc"])):
        if a in STOP or len(a) < 3: dropped.append([r["ma"], a, "cụm quá chung/ngắn"]); continue
        if r["nhom"] == "N01" and a in EXCLUDE_N01: dropped.append([r["ma"], a, "nhường nhóm Dung dịch rửa"]); continue
        add(g, a, "phu_luc_01:cum_dau" if i == 0 else "phu_luc_01:cum_sau_dau_phay")
def addall(g, lst, src):
    for p in lst: add(g, p, src)
FW = "khung_da_duyet"; D = "quyet_dinh_31_10"
addall(G(HC, HC), ["hóa chất", "thuốc thử", "chất hiệu chuẩn", "chất chuẩn", "chất kiểm", "vật liệu kiểm", "môi trường", "test nhanh", "que thử", "sinh phẩm"], FW)
addall(G(KHAC, PXN), ["ống nghiệm", "ống lấy máu", "đầu côn", "pipet", "lam kính", "cóng"], FW)
addall(G(KHAC, PHIM), ["phim", "giấy in", "giấy điện tim"], FW)
addall(G(KHAC, DDR), ["dung dịch rửa", "khử khuẩn dụng cụ", "tẩy rửa"], FW)
addall(G(KHAC, VAI), ["khẩu trang", "áo", "khăn", "mũ"], FW)
addall(G(KHAC, LK), ["điện cực", "bóng đèn", "dây bơm", "cảm biến"], FW)
addall(G(KHAC, DCPT), ["kẹp phẫu tích", "kéo phẫu thuật", "dụng cụ", "bộ dụng cụ", "mỏ vịt"], D)
addall(G(KHAC, KHI), ["khí oxy"], D)
addall(G(KHAC, KHAC2), ["gel siêu âm", "gel điện tim", "gel bôi trơn", "vôi soda", "bao cao su"], D + ":khong_co_muc_phu_luc_01")
addall(G(VT, "N05"), ["chỉ phẫu thuật", "chỉ không tiêu", "chỉ không tan", "chỉ tan", "chỉ tiêu", "chỉ nylon", "chỉ khâu", "dao mổ", "tay dao", "dao cắt"], D)
addall(G(VT, "N03"), ["kim luồn", "kim lấy thuốc", "kim chạy thận", "dây truyền", "dây truyền máu", "dây garo", "khóa 3 ngã", "túi đựng nước tiểu", "túi nước tiểu"], D)
addall(G(VT, "N04"), ["catheter", "sonde", "ống thông", "ống đặt nội khí quản", "ống hút", "dây hút", "dây thở", "dây oxy", "dây nối"], D)
addall(G(VT, "N07"), ["dung dịch thẩm phân máu"], D)
addall(G(VT, "N01"), ["cồn", "nước cất", "cloramin b"], D)
addall(G(VT, "N01"), ["sát khuẩn tay", "dung dịch sát khuẩn tay", "rửa tay", "dung dịch rửa tay", "sát khuẩn vết thương", "rửa vết thương"], D + ":sat_khuan_tay_rua_vet_thuong")
addall(G(HC, HC), ["khoanh giấy", "kháng thể", "huyết thanh", "anti a", "anti b", "anti ab", "bộ nhuộm gram", "dung dịch ly giải", "dung dịch pha loãng", "test thử", "chất thử"], D)
addall(G(KHAC, PXN), ["lamen", "cốc đựng mẫu", "lọ đựng", "đầu col"], D)
priority = [G(VT, "N09"), G(KHAC, LK), G(HC, HC), G(VT, "N01"), G(KHAC, DDR), G(KHAC, PHIM), G(KHAC, PXN)] + [G(VT, f"N0{i}") for i in range(2, 9)] + [G(KHAC, VAI), G(KHAC, KHI), G(KHAC, KHAC2), G(KHAC, DCPT), G(MAY, MAY)]
hs4 = {"3822": G(HC, HC), "3002": G(HC, HC), "3821": G(HC, HC), "3005": G(VT, "N02"), "4015": G(VT, "N03"), "9021": G(VT, "N06"),
       "9022": G(MAY, MAY), "9027": G(MAY, MAY), "9019": G(MAY, MAY), "8419": G(MAY, MAY), "8421": G(MAY, MAY), "9402": G(MAY, MAY),
       "7017": G(KHAC, PXN), "3923": G(KHAC, PXN), "3701": G(KHAC, PHIM), "4823": G(KHAC, PHIM), "3402": G(KHAC, DDR), "3808": G(KHAC, DDR), "2828": G(KHAC, DDR),
       "6307": G(KHAC, VAI), "6211": G(KHAC, VAI), "6505": G(KHAC, VAI), "8545": G(KHAC, LK), "8539": G(KHAC, LK), "4014": G(KHAC, LK)}
cfg = {
 "_mo_ta": "Khung nhóm hàng 2 cấp (đã duyệt 31/10). HS quyết định cấp 1; trong Vật tư y tế cấp 2 theo từ khóa Phụ lục 01 thắng HS. Sinh bởi reports/silver_final/build_product_group_rules.py.",
 "reference_csv": "config/reference/bhyt_phu_luc_01.csv", "reference_rows": len(rows),
 "groups": groups, "unclassified_group": G(KHAC, CPL),
 "hs_certain_hs4": hs4, "hs_certain_hs6": {"300610": G(VT, "N05")},
 "hs_conditional_hs4": {"3926": {"group": G(KHAC, PXN), "require_keyword_group": G(KHAC, PXN)}},
 "hs_vt_keyword_overrides_hs": True,
 "keywords": kw, "keyword_requires_any": {G(HC, HC) + "|dung dịch pha loãng": ["xét nghiệm"]},
 "keyword_start_only": {G(MAY, MAY): ["máy", "hệ thống", "giường", "xe", "nồi hấp", "nhiệt kế", "ống nghe", "huyết áp kế", "đồng hồ oxy", "tủ"]},
 "priority_tie_break": priority, "key_majority_threshold": 0.6, "key_majority_min_rows": 2,
 "keyword_origin": origin, "dropped_phu_luc_phrases": dropped, "stoplist_phu_luc": sorted(STOP),
}
# 23/11: hai mục dự phòng duyệt tay (reports/silver_rerun_prep/t4_group_rules_proposal.json) KHÔNG do script này sinh; giữ nguyên từ file hiện có để chạy lại không làm mất chúng.
_prev_path = ROOT / "config/product_group_rules.json"
if _prev_path.exists():
    _prev = json.loads(_prev_path.read_text(encoding="utf-8"))
    for _k in ("keywords_fallback", "keyword_start_only_fallback"):
        if _k in _prev:
            cfg[_k] = _prev[_k]
    if "keywords_fallback" in _prev and "_mo_ta" in _prev:
        cfg["_mo_ta"] += _prev["_mo_ta"][_prev["_mo_ta"].find(" Từ 23/11:"):] if " Từ 23/11:" in _prev["_mo_ta"] else ""
json.dump(cfg, open(ROOT / "config/product_group_rules.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print({g: len(v) for g, v in kw.items()}, len(dropped))
