"""Nhóm hàng 2 cấp (product_group_l1, product_group_l2) cho từng dòng Silver.

Khung và từ khóa nằm ở config/product_group_rules.json (sinh bởi reports/silver_final/build_product_group_rules.py
từ Phụ lục 01 TT 04/2017/TT-BYT, hợp nhất 14/VBHN-BYT 2025 + quyết định 31/10). Thứ tự gán:

1. maHs hợp lệ thuộc mã chắc chắn của một nhóm -> nhóm theo HS (source = hs). HS quyết định cấp 1; nếu HS cho
   "Vật tư y tế" thì cấp 2 theo từ khóa Phụ lục 01 (N01-N09) nếu có, nếu không thì cấp 2 mặc định của HS.
2. maHs thiếu/rác/mơ hồ -> từ khóa trên tên thiết bị đã làm sạch (source = keyword): khớp theo token nguyên vẹn,
   cụm dài nhất thắng, hòa theo priority_tie_break; nhóm Máy chỉ khi tên BẮT ĐẦU bằng từ khóa.
2b. Chưa gán và còn khớp từ khóa DỰ PHÒNG (mục keywords_fallback, keyword_start_only_fallback; chốt 23/11) -> source = keyword_fallback.
   Chỉ xét khi mọi luật ở bước 1-2 không khớp nên KHÔNG đổi nhóm của dòng đã có nhóm; dòng keyword_fallback không tính vào nhóm đa số.
3. Chưa gán -> nhóm đa số (>= 60%) trong cùng comparison_key, key có >= 2 dòng đã gán (source = key_majority).
   Bước này cần nhìn nhiều dòng nên chạy sau khi ghi xong mọi chunk (xem equipments_silver.apply_key_majority).
4. Còn lại -> Chưa phân loại (source = unclassified).
"""

import json
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from equipment_normalization import review_decisions

RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "product_group_rules.json"
PRODUCT_GROUP_RULES = None
_TONE = [("oá", "óa"), ("oà", "òa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"), ("oé", "óe"), ("oè", "òe"),
         ("uý", "úy"), ("uỳ", "ùy"), ("uỷ", "ủy"), ("uỹ", "ũy"), ("uỵ", "ụy")]
_HS_PATTERN = re.compile(r"^\d{4}(\d{2}(\d{2}(\d{2})?)?)?x*$")
_INVISIBLE = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d"))


def normalize_text(text):
    """NFC + casefold + thống nhất vị trí dấu thanh (hoá/hóa, thuỷ/thủy); không bỏ dấu."""
    text = unicodedata.normalize("NFC", (text or "").translate(_INVISIBLE).casefold())
    for old, new in _TONE:
        text = text.replace(old, new)
    return text


def tokenize(text):
    return tuple(re.findall(r"[^\W_]+", normalize_text(text)))


def parse_hs(value):
    """maHs hợp lệ (đúng định nghĩa reports/hs_survey): 4/6/8/10 chữ số, đuôi 'x' cho phép, chương 01-97.

    Trả về (hs4, hs6) hoặc (None, None); hs6 = None nếu mã chỉ có 4 số."""
    if value is None:
        return None, None
    compact = re.sub(r"[\s.\-]", "", str(value).casefold())
    if not _HS_PATTERN.match(compact) or not "01" <= compact[:2] <= "97":
        return None, None
    digits = compact.rstrip("x")
    return digits[:4], (digits[:6] if len(digits) >= 6 else None)


def load_rules():
    """Kiểm tra config nhóm hàng trước khi dùng."""
    global PRODUCT_GROUP_RULES
    config = json.loads(RULES_PATH.read_bytes().decode("utf-8-sig"))
    groups = config.get("groups")
    if not isinstance(groups, dict) or not groups:
        raise ValueError("groups phải là object không rỗng")
    for gid, spec in groups.items():
        if not isinstance(spec, dict) or not spec.get("l1") or not spec.get("l2"):
            raise ValueError(f"Nhóm thiếu l1/l2: {gid}")
    unclassified = config.get("unclassified_group")
    if unclassified not in groups:
        raise ValueError("unclassified_group không thuộc groups")

    def check_group(gid, where):
        if gid not in groups:
            raise ValueError(f"{where}: nhóm không tồn tại: {gid}")
        return gid

    hs4 = {code: check_group(gid, "hs_certain_hs4") for code, gid in config["hs_certain_hs4"].items()}
    hs6 = {code: check_group(gid, "hs_certain_hs6") for code, gid in config["hs_certain_hs6"].items()}
    if any(len(code) != 4 or not code.isdigit() for code in hs4) or any(len(code) != 6 or not code.isdigit() for code in hs6):
        raise ValueError("Mã HS trong config phải là 4 hoặc 6 chữ số")
    conditional = {
        code: (check_group(spec["group"], "hs_conditional"), check_group(spec["require_keyword_group"], "hs_conditional"))
        for code, spec in config["hs_conditional_hs4"].items()
    }
    phrases = defaultdict(list)           # tuple token -> [group]
    for gid, lst in config["keywords"].items():
        check_group(gid, "keywords")
        for phrase in lst:
            tokens = tokenize(phrase)
            if not tokens:
                raise ValueError(f"Từ khóa rỗng trong {gid}")
            if gid not in phrases[tokens]:
                phrases[tokens].append(gid)
    requires = {}
    for key, needs in config.get("keyword_requires_any", {}).items():
        gid, _, phrase = key.partition("|")
        check_group(gid, "keyword_requires_any")
        requires[(gid, tokenize(phrase))] = [tokenize(n) for n in needs]
    starts = {check_group(gid, "keyword_start_only"): [tokenize(p) for p in lst] for gid, lst in config["keyword_start_only"].items()}
    fallback_phrases = defaultdict(list)     # tuple token -> [group]; chỉ dùng khi luật chính không khớp
    for gid, lst in config.get("keywords_fallback", {}).items():
        check_group(gid, "keywords_fallback")
        for phrase in lst:
            tokens = tokenize(phrase)
            if not tokens:
                raise ValueError(f"Từ khóa dự phòng rỗng trong {gid}")
            if gid not in fallback_phrases[tokens]:
                fallback_phrases[tokens].append(gid)
    fallback_starts = {check_group(gid, "keyword_start_only_fallback"): [tokenize(p) for p in lst]
                       for gid, lst in config.get("keyword_start_only_fallback", {}).items()}
    priority = {check_group(gid, "priority_tie_break"): index for index, gid in enumerate(config["priority_tie_break"])}
    vt_groups = {gid for gid, spec in groups.items() if spec["l1"] == "Vật tư y tế"}
    n09 = [gid for gid in vt_groups if groups[gid]["l2"] == "N09"][0]
    n01 = [gid for gid in vt_groups if groups[gid]["l2"] == "N01"][0]
    override_n09_groups, override_n01_groups, override_n01_phrases = review_decisions.hs_overrides(review_decisions.load_decisions())   # ngoại lệ HS: config/review_decisions.csv
    threshold = config["key_majority_threshold"]
    if not isinstance(threshold, (int, float)) or not 0 < threshold <= 1:
        raise ValueError("key_majority_threshold phải trong (0, 1]")
    PRODUCT_GROUP_RULES = {
        "groups": groups, "unclassified": unclassified, "hs4": hs4, "hs6": hs6, "conditional": conditional,
        "phrases": dict(phrases), "max_tokens": max(len(t) for t in phrases), "requires": requires, "starts": starts,
        "fallback_phrases": dict(fallback_phrases), "fallback_max_tokens": max((len(t) for t in fallback_phrases), default=0),
        "fallback_starts": fallback_starts,
        "priority": priority, "vt_groups": vt_groups, "n09": n09, "n01": n01,
        "override_n09_for": set(override_n09_groups),
        "override_n01_for": set(override_n01_groups),
        "override_n01_phrases": [tokenize(p) for p in override_n01_phrases],
        "threshold": threshold, "min_rows": config["key_majority_min_rows"],
    }
    classify_name.cache_clear()
    return PRODUCT_GROUP_RULES


def _require_rules():
    if PRODUCT_GROUP_RULES is None:
        load_rules()        # nạp lười; Silver vẫn gọi load_rules() tường minh ở đầu lượt chạy


def _contains(tokens, needle):
    width = len(needle)
    return any(tokens[i:i + width] == needle for i in range(len(tokens) - width + 1))


def keyword_match(name, only=None):
    """Khớp từ khóa trên tên. Trả về (group, phrase) hoặc (None, None). `only`: giới hạn tập nhóm."""
    _require_rules()
    rules = PRODUCT_GROUP_RULES
    tokens = tokenize(name)
    best = None
    for width in range(min(rules["max_tokens"], len(tokens)), 0, -1):
        for i in range(len(tokens) - width + 1):
            span = tokens[i:i + width]
            for gid in rules["phrases"].get(span, ()):
                if only is not None and gid not in only:
                    continue
                needs = rules["requires"].get((gid, span))
                if needs and not any(_contains(tokens, n) for n in needs):
                    continue
                score = (width, sum(map(len, span)), -rules["priority"][gid])
                if best is None or score > best[0]:
                    best = (score, gid, " ".join(span))
        if best and best[0][0] == width:
            break
    if best:
        return best[1], best[2]
    for gid, prefixes in rules["starts"].items():
        if only is not None and gid not in only:
            continue
        for prefix in prefixes:
            if tokens[:len(prefix)] == prefix:
                return gid, "^" + " ".join(prefix)
    return None, None


def fallback_match(name):
    """Từ khóa DỰ PHÒNG: gọi SAU khi hs và keyword_match đều không khớp. Cụm dài nhất thắng (hòa theo priority_tie_break);
    nhóm Máy theo cụm 'bắt đầu bằng'. Trả về (group, phrase) hoặc (None, None)."""
    _require_rules()
    rules = PRODUCT_GROUP_RULES
    tokens = tokenize(name)
    best = None
    for width in range(min(rules["fallback_max_tokens"], len(tokens)), 0, -1):
        for i in range(len(tokens) - width + 1):
            span = tokens[i:i + width]
            for gid in rules["fallback_phrases"].get(span, ()):
                score = (width, sum(map(len, span)), -rules["priority"][gid])
                if best is None or score > best[0]:
                    best = (score, gid, " ".join(span))
        if best and best[0][0] == width:
            break
    if best:
        return best[1], best[2]
    for gid, prefixes in rules["fallback_starts"].items():
        for prefix in prefixes:
            if tokens[:len(prefix)] == prefix:
                return gid, "^" + " ".join(prefix)
    return None, None


def hs_group(hs4, hs6, name):
    """Nhóm theo maHs hợp lệ: (group, rule) hoặc (None, None) nếu mã mơ hồ/ngoài khung."""
    _require_rules()
    rules = PRODUCT_GROUP_RULES
    group = rule = None
    if hs6 in rules["hs6"]:
        group, rule = rules["hs6"][hs6], "hs6"
    elif hs4 in rules["hs4"]:
        group, rule = rules["hs4"][hs4], "hs4"
    elif hs4 in rules["conditional"]:
        target, needed = rules["conditional"][hs4]
        if keyword_match(name, only={needed})[0]:
            return target, "hs4_conditional"
        return None, None
    else:
        return None, None
    if group in rules["vt_groups"]:
        # HS quyết định cấp 1; trong Vật tư y tế cấp 2 theo từ khóa Phụ lục 01 thắng HS.
        keyword_group, _ = keyword_match(name, only=rules["vt_groups"])
        if keyword_group:
            return keyword_group, rule + "+phu_luc_01"
        return group, rule
    if group in rules["override_n09_for"] and keyword_match(name, only={rules["n09"]})[0]:
        return rules["n09"], rule + "+n09"
    if group in rules["override_n01_for"]:
        tokens = tokenize(name)
        if any(_contains(tokens, phrase) for phrase in rules["override_n01_phrases"]):
            return rules["n01"], rule + "+n01"
    return group, rule


@lru_cache(maxsize=300000)
def classify_name(name, hs4, hs6):
    """Bước 1-2 cho một (tên đã làm sạch, hs4, hs6): (group, source, detail)."""
    _require_rules()
    if hs4:
        group, rule = hs_group(hs4, hs6, name)
        if group:
            return group, "hs", rule
    if name:
        group, phrase = keyword_match(name)
        if group:
            return group, "keyword", phrase
        group, phrase = fallback_match(name)
        if group:
            return group, "keyword_fallback", phrase
    return None, "unclassified", None


def classify_row(name, hs_raw):
    """Bước 1-2 cho một dòng: trả về dict product_group_l1/l2/source (+ detail). Chưa có bước đa số."""
    _require_rules()
    hs4, hs6 = parse_hs(hs_raw)
    group, source, detail = classify_name(name, hs4, hs6)
    if group is None:
        group = PRODUCT_GROUP_RULES["unclassified"]
    spec = PRODUCT_GROUP_RULES["groups"][group]
    return {"product_group_l1": spec["l1"], "product_group_l2": spec["l2"], "product_group_source": source, "product_group_detail": detail}


def group_id(l1, l2):
    return f"{l1} / {l2}"


def key_majority(counts_by_key):
    """counts_by_key: {comparison_key: Counter({group_id: số dòng đã gán bước 1-2})} -> {key: group_id}.

    Chỉ khi key có >= min_rows dòng đã gán và nhóm đứng đầu chiếm >= threshold (hòa thì không gán)."""
    _require_rules()
    threshold, min_rows = PRODUCT_GROUP_RULES["threshold"], PRODUCT_GROUP_RULES["min_rows"]
    result = {}
    for key, counter in counts_by_key.items():
        total = sum(counter.values())
        if total < min_rows:
            continue
        ranked = counter.most_common(2)
        if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            continue
        if ranked[0][1] / total >= threshold:
            result[key] = ranked[0][0]
    return result


def split_group_id(gid):
    spec = PRODUCT_GROUP_RULES["groups"][gid]
    return spec["l1"], spec["l2"]
