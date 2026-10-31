"""Sinh product_group_rules_draft.json từ khung đã duyệt + từ khóa N01-N09 lấy từ Phụ lục 01 (bhyt_phu_luc_01.csv). Chỉ ghi file này."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, json, re, unicodedata
OUT = (project_root() / "reports/product_group_sim").as_posix()
TONE = [("oá", "óa"), ("oà", "òa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"), ("oé", "óe"), ("oè", "òe"), ("uý", "úy"), ("uỳ", "ùy"), ("uỷ", "ủy"), ("uỹ", "ũy"), ("uỵ", "ụy")]
def norm(s):
    s = unicodedata.normalize("NFC", (s or "").casefold())
    for a, b in TONE: s = s.replace(a, b)
    return s
def toks(s): return re.findall(r"[^\W_]+", norm(s))
CUT = re.compile(r"\s*(?:,|;|:|\(|\s-\s|\s(?:các loại|các cỡ|dùng|sử dụng|bao gồm|có|kèm|gồm|loại|làm bằng|bằng|cho|để|trong|của)(?=\s|$))")
def head(name):
    n = re.sub(r"\s+", " ", name.casefold()).strip()
    m = CUT.search(n); h = n[:m.start()] if m else n
    h = re.sub(r"(\s+(các loại|các cỡ|dùng|sử dụng))+$", "", h.strip(" .-"))
    return h.strip(" .-")
def main():
    # cụm quá chung: không dùng làm từ khóa một mình (chỉ dùng khi dài hơn)
    STOP = {"ống", "túi", "dụng cụ", "kim", "bơm", "vật liệu", "thông", "bộ", "keo", "khóa", "dây", "miếng", "cái", "thiết bị", "hệ thống", "dung dịch", "máy", "đầu", "van", "bóng", "nắp", "bút", "các", "bộ dụng cụ"}
    EXCLUDE_N01 = {"dung dịch tẩy rửa dụng cụ"}   # trùng từ khóa 'tẩy rửa' của nhóm Dung dịch rửa máy (khung đã duyệt: dung dịch rửa máy thuộc nhóm khác)
    rows = list(csv.DictReader(open(f"{OUT}/bhyt_phu_luc_01.csv", encoding="utf-8-sig")))
    vt_kw = {}; dropped = []
    for r in rows:
        h = head(r["ten_muc"]); n = r["nhom"]
        if not h or h in STOP or len(h) < 3: dropped.append((r["ma"], h, "cụm quá chung/ngắn")); continue
        if n == "N01" and h in EXCLUDE_N01: dropped.append((r["ma"], h, "nhường nhóm Dung dịch rửa máy")); continue
        vt_kw.setdefault(n, [])
        if h not in vt_kw[n]: vt_kw[n].append(h)
    L = lambda l1, l2: f"{l1} / {l2}"
    HC, VT, MAY, KHAC = "Hóa chất, sinh phẩm xét nghiệm", "Vật tư y tế", "Máy, thiết bị y tế", "Vật tư, vật phẩm khác"
    PXN, PHIM, DDR, VAI, LK, CPL = "Vật tư phòng xét nghiệm", "Phim, giấy in", "Dung dịch rửa máy, khử khuẩn dụng cụ", "Đồ vải, trang phục", "Linh kiện, phụ kiện máy", "Chưa phân loại"
    groups = {L(HC, HC): {"l1": HC, "l2": HC}, **{L(VT, n): {"l1": VT, "l2": n} for n in [f"N0{i}" for i in range(1, 10)]},
              L(MAY, MAY): {"l1": MAY, "l2": MAY}, **{L(KHAC, x): {"l1": KHAC, "l2": x} for x in (PXN, PHIM, DDR, VAI, LK, CPL)}}
    hs4 = {"3822": L(HC, HC), "3002": L(HC, HC), "3821": L(HC, HC), "3005": L(VT, "N02"), "4015": L(VT, "N03"), "9021": L(VT, "N06"),
           "9022": L(MAY, MAY), "9027": L(MAY, MAY), "9019": L(MAY, MAY), "8419": L(MAY, MAY), "8421": L(MAY, MAY), "9402": L(MAY, MAY),
           "7017": L(KHAC, PXN), "3923": L(KHAC, PXN), "3701": L(KHAC, PHIM), "4823": L(KHAC, PHIM), "3402": L(KHAC, DDR), "3808": L(KHAC, DDR), "2828": L(KHAC, DDR),
           "6307": L(KHAC, VAI), "6211": L(KHAC, VAI), "6505": L(KHAC, VAI), "8545": L(KHAC, LK), "8539": L(KHAC, LK), "4014": L(KHAC, LK)}
    kw = {L(HC, HC): ["hóa chất", "thuốc thử", "chất hiệu chuẩn", "chất chuẩn", "chất kiểm", "vật liệu kiểm", "môi trường", "test nhanh", "que thử", "sinh phẩm"],
          L(KHAC, PXN): ["ống nghiệm", "ống lấy máu", "đầu côn", "pipet", "lam kính", "cóng"],
          L(KHAC, PHIM): ["phim", "giấy in", "giấy điện tim"],
          L(KHAC, DDR): ["dung dịch rửa", "khử khuẩn dụng cụ", "tẩy rửa"],
          L(KHAC, VAI): ["khẩu trang", "áo", "khăn", "mũ"],
          L(KHAC, LK): ["điện cực", "bóng đèn", "dây bơm", "cảm biến"]}
    for n, v in vt_kw.items(): kw[L(VT, n)] = v
    priority = [L(VT, "N09"), L(KHAC, LK), L(HC, HC), L(VT, "N01"), L(KHAC, DDR), L(KHAC, PHIM), L(KHAC, PXN)] + [L(VT, f"N0{i}") for i in range(2, 9)] + [L(KHAC, VAI), L(MAY, MAY)]
    rules = {"_trang_thai": "NHÁP - mô phỏng chỉ đọc, chưa áp vào pipeline", "_nguon_khung": "khung 2 cấp đã duyệt (phiên 31/10) + Phụ lục 01 VBHN 14/2025 (bhyt_phu_luc_01.csv)",
     "groups": groups,
     "hs_certain_hs4": hs4, "hs_certain_hs6": {"300610": L(VT, "N05")},
     "hs_conditional_hs4": {"3926": {"group": L(KHAC, PXN), "dieu_kien": "tên thiết bị khớp từ khóa nhóm Vật tư phòng xét nghiệm; không khớp -> bước từ khóa"}},
     "hs_ambiguous_note": ["9018", "3006 (trừ 300610)", "3926 khi tên không khớp", "9033", "mã ngoài khung"],
     "hs_override_n09": "dòng có HS thuộc Linh kiện (8545, 8539, 4014) mà tên khớp từ khóa N09 -> N09 (ưu tiên N09)",
     "keywords": kw, "keyword_start_only": {L(MAY, MAY): ["máy", "hệ thống", "giường", "xe", "nồi hấp"]},
     "keyword_match": "khớp cụm từ theo token nguyên vẹn (casefold, NFC, bỏ dấu câu, thống nhất vị trí dấu thanh hoá/hóa, thuỷ/thủy); nhiều khớp -> chọn cụm dài nhất (số token, rồi số ký tự); hòa -> theo priority; nhóm Máy chỉ xét khi tên bắt đầu bằng từ khóa và có điểm thấp nhất",
     "priority_tie_break": priority, "key_majority_threshold": 0.6,
     "n_vt_keywords_dropped": [{"ma": a, "cum": b, "ly_do": c} for a, b, c in dropped], "stoplist_cum_qua_chung": sorted(STOP)}
    json.dump(rules, open(f"{OUT}/product_group_rules_draft.json", "w"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in vt_kw.items()}, len(dropped))
    for n in sorted(vt_kw): print(n, vt_kw[n][:60])
    print(dropped)

if __name__ == '__main__':
    main()
