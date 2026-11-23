"""config/manufacturer_display_overrides.csv: ~200 hãng (manufacturer_key) nhiều dòng nhất trong Silver mới.
ten_hien_thi_regex = tên làm sạch bằng luật regex (dòng đầu, bỏ phần ' / nước', bỏ hậu tố pháp lý, bỏ danh sách/nhãn; cùng luật mô phỏng reports/silver_rerun_prep/t2_manufacturer.py).
ten_hien_thi_de_xuat = tên đề xuất sau rà tay (mặc định bằng regex; MANUAL ghi đè); duyet để trống cho chủ dự án. Chỉ ảnh hưởng TÊN HIỂN THỊ (Gold), không đổi key."""
import re, csv, collections
from common import *
SUF = re.compile(r"(?:[\s,.;&-]+(?:co\.?,?\s*ltd\.?|ltd\.?\s*[sş]ti\.?|[sş]ti\.?|ltd\.?|limited|pvt\.?|private|s\.?a\.?e\.?|s\.?a\.?s?\.?|s\.?r\.?l\.?|s\.?p\.?a\.?|gmbh(?:\s*&?\s*co\.?\s*kg)?|ag|kg|inc\.?|incorporated|llc\.?|corp(?:oration)?\.?|b\.?v\.?|n\.?v\.?|pte\.?|sdn\.?\s*bhd\.?|s\.?r\.?o\.?|oy|co\.?|san\.?|tic\.?|ticaret|sanayi|ve|anonim|[sş]irketi))+\s*$", re.I)
LABEL = re.compile(r"^(hãng|máy|số|nhà sản xuất|cơ sở|model|xuất xứ|\d+[.)]|\W)", re.I)
MANUAL = {   # manufacturer_key -> tên đề xuất, rà tay sau bước tự động (trường hợp tự động sai, cụt hoặc cụm gộp có tên thương hiệu khác)
    "roche diagnostic": "Roche Diagnostics", "b braun surgical": "B. Braun", "shenzhen mindray bio medical electronics": "Mindray",
    "abbott ireland": "Abbott Ireland Diagnostics Division", "abbott": "Abbott", "chỉ phẫu thuật cpt": "Chỉ phẫu thuật CPT",
    "biosystems": "BioSystems", "terumo việt nam": "Terumo", "egyptian company for biotechnology s a e": "Spectrum Diagnostics",
    "hameco hưng yên orbe": "Hameco Hưng Yên", "karl storz se co kg": "Karl Storz", "smi": "SMI", "uma": "UMA",
    "vật tư và thiết bị y tế mem": "Mem", "fujifilm": "Fujifilm", "3m": "3M", "aomori olympus": "Olympus", "usm healthcare": "USM Healthcare",
    "human gesellschaft für biochemica und di": "HUMAN", "nihon kohden tomioka": "Nihon Kohden", "becton dickinson and company bd": "BD (Becton Dickinson)",
    "becton dickinson caribe": "BD (Becton Dickinson)", "irene tianjin zhengtian medical instrument": "Irene (Tianjin Zhengtian)",
    "cpdp và tbyt an phú": "Dược phẩm và Thiết bị y tế An Phú", "đầu tư y tế an phú": "Đầu tư Y tế An Phú",
    "medtronic sofamor danek deggendorf": "Medtronic", "medtronic mexico s de r l de cv": "Medtronic",
    "micro therapeutics inc dba ev3 neurovasc": "ev3 Neurovascular (Medtronic)", "hitachi high tech": "Hitachi High-Tech",
    "asahi intecc": "Asahi Intecc", "aysam ortopedi ve tibbi aletler san tic": "Aysam", "aysam ortopedi ve tibbi aletler sanayi v": "Aysam",
    "johnson johnson medical": "Johnson & Johnson", "fresenius medical care": "Fresenius Medical Care", "gold tier medical instrument": "Gold Tier Medical Instruments",
    "normmed medikal sanayi ve ticaret anonim": "Normmed Medikal", "shenzhen new industries biomedical engin": "Shenzhen New Industries Biomedical Engineering",
    "sản xuất và thương mại thiết bị y tế hoà": "Hoàng Sơn", "thương mại và sản xuất thiết bị y tế hoà": "Hoàng Nguyễn", "nhựa y tế việt nam": "Nhựa y tế Việt Nam (MPV)",
    "hóa chất và trang thiết bị y tế thuận ph": "Thuận Phát", "chi công ty tnhh dược phẩm quốc tế tại l": "Chi nhánh Dược phẩm Quốc Tế",
    "sản xuất đầu tư thương mại tân hương": "Sản xuất Đầu tư Thương mại Tân Hương", "dược phẩm và sinh học y tế": "Dược phẩm và Sinh học Y tế",
    "diagnostic grifols": "Grifols", "sekisui diagnostic p e i": "Sekisui Diagnostics", "immunotech": "Immunotech", "diasorin italia": "DiaSorin",
    "beckman coulter": "Beckman Coulter", "microgenics": "Microgenics", "denka": "Denka", "techno medica": "Techno Medica",
}
COUNTRY = r"(?:Mỹ|USA|Đức|Nhật Bản|Nhật|Hàn Quốc|Trung Quốc|Ý|Pháp|Tây Ban Nha|Anh|Thụy Sĩ|Ireland|Canada|Ấn Độ|Thái Lan|Đài Loan)"
VNPREFIX = re.compile(r"^(?:chi nhánh\s+)?(?:công ty|cty)\s+(?:cổ phần|cp|tnhh\s+mtv|tnhh|trách nhiệm hữu hạn|tm|thương mại)?\s*", re.I)
TAIL = re.compile(r"(?:[\s,.;&-]+(?:company|corporation|corp\.?|inc\.?|co\.?,?|ltd\.?|pvt\.?|\(pvt\.?\)|\(p\)|s\.?a\.?s?|gmbh|ag|ab|kft|s\.?p\.?a|b\.?v|llc|pty|apS|a\.g))+\s*$", re.I)

def manual_for(k):
    """Khớp chính xác; hoặc tiền tố khi khóa trong MANUAL là bản cắt (>= 38 ký tự) của key thật."""
    if k in MANUAL: return MANUAL[k]
    for mk, v in MANUAL.items():
        if len(mk) >= 38 and k.startswith(mk): return v
    return None


def propose(name):
    t = re.sub(r"\s+", " ", name).strip()
    t = re.sub(r"\s*,\s*" + COUNTRY + r"\s*$", "", t)
    t = VNPREFIX.sub("", t) if re.search(r"[À-ỹ]", t) else t
    for _ in range(3):
        n = TAIL.sub("", t).strip(" ,.;&-")
        if n == t or len(n) < 3: break
        t = n
    return (t[:1].upper() + t[1:]) if t else name

def strip_suffix(name):
    s_ = name.strip()
    for _ in range(3):
        n = SUF.sub("", s_).strip(" ,.;/&-")
        if n == s_ or len(n) < 3: break
        s_ = n
    return s_

def clean_raw(r):
    if not r: return None
    first = [l.strip() for l in re.split(r"[\r\n]+", r) if l.strip()]
    if not first: return None
    t = re.sub(r"^[\s\-–•*+·]+", "", first[0])
    if ":" in t or LABEL.match(t) or re.search(r"\b[12]\.\s", t): return None
    t = re.split(r"\s+/\s*|/\s+(?=[A-ZĐÀ-Ỹ])", t)[0]
    t = strip_suffix(t)
    return t if len(t) >= 4 else None

if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from equipment_normalization import identity as ID, identity_fixes as fx
    ID.load_rules()
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    rows = con.execute(f"""select manufacturer_key, manufacturer_raw, count(*) from read_parquet('{SILVER}/**/*.parquet', union_by_name=true)
        where manufacturer_key is not null and manufacturer_status='accepted' group by 1,2""").fetchall()
    key_rows = collections.Counter(); raws = collections.defaultdict(collections.Counter)
    for k, r, c in rows:
        key_rows[k] += c; raws[k][r or ""] += c
    def current(k): return sorted(raws[k].items(), key=lambda kv: (-kv[1], kv[0]))[0][0].strip()
    def regex_name(k):
        best = collections.Counter()
        for r, c in raws[k].items():
            t = clean_raw(r)
            if t and not fx.is_bare_name(ID.manufacturer_key(t)["manufacturer_key"] or ""): best[t] += c
        return sorted(best.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0] if best else current(k)
    top = key_rows.most_common(200)
    out = []
    for k, c in top:
        rg = regex_name(k)
        out.append(dict(manufacturer_key=k, ten_hien_thi_regex=rg, ten_hien_thi_de_xuat=manual_for(k) or propose(rg), so_dong=c, duyet=""))
    with open(ROOT / "config" / "manufacturer_display_overrides_draft.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["manufacturer_key", "ten_hien_thi_regex", "ten_hien_thi_de_xuat", "so_dong", "duyet"]); w.writeheader(); w.writerows(out)
    tot = sum(key_rows.values())
    print(len(out), "hãng; phủ", f"{100*sum(r['so_dong'] for r in out)/tot:.1f}% dòng có hãng accepted ({tot:,})")
    diff = [o for o in out if o["ten_hien_thi_regex"] != o["ten_hien_thi_de_xuat"]]
    print(len(diff), "hãng có tên đề xuất khác tên regex;", sum(1 for k in MANUAL if k in {o["manufacturer_key"] for o in out}), "ghi đè tay")
    for o in out: print(o["so_dong"], "|", o["manufacturer_key"][:38], "|", o["ten_hien_thi_regex"][:52], "|", o["ten_hien_thi_de_xuat"][:52])
