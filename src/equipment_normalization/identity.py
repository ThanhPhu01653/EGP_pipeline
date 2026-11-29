"""Chuẩn hóa định danh sản phẩm bước 1: manufacturer_key và model_status.

Chỉ phân loại và tạo khóa chuẩn hóa xác định (deterministic); không fuzzy,
không tự gộp alias ngoài config duyệt sẵn, không sửa giá trị gốc của
manufacturer hay model. Từ điển quốc gia dùng lại từ origins.py, không tạo
danh sách quốc gia mới.
"""

import json
import logging
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from equipment_normalization import origins as origin_normalization
from equipment_normalization import review_decisions


logger = logging.getLogger(__name__)
RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "identity_rules.json"
ALIAS_RULES_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "manufacturer_aliases.json"
)
DECISIONS_PATH = review_decisions.DECISIONS_PATH     # config/review_decisions.csv: alias duyệt theo NỘI DUNG (alias_cum, alias_don)
IDENTITY_RULES = None


# Ký tự vô hình hay lẫn trong dữ liệu nguồn: BOM và ký tự độ rộng 0.
_INVISIBLE_CHARS = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d"))


def _clean_text(text):
    # "İ" (chữ I hoa có chấm, tiếng Thổ Nhĩ Kỳ) -> "I" TRƯỚC casefold, nếu không casefold
    # cho "i" + U+0307 và khóa khác với cùng hãng viết "I". Silver đã hạ chữ thường bằng
    # str.lower() nên "İ" tới đây thường là "i" + U+0307: bỏ U+0307 đứng ngay sau "i".
    text = text.translate(_INVISIBLE_CHARS).replace("İ", "I")
    text = unicodedata.normalize("NFC", text)
    text = text.replace("i\u0307", "i").replace("I\u0307", "I")
    return " ".join(text.casefold().split())


def _alnum_text(text):
    """Chỉ chữ/số (giữ dấu tiếng Việt), cách nhau một khoảng trắng; dùng để khớp cụm tham chiếu."""
    folded = unicodedata.normalize("NFC", text).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in folded).split())


def load_rules():
    """Kiểm tra toàn bộ config identity trước khi cho phép dùng."""
    global IDENTITY_RULES
    config = json.loads(RULES_PATH.read_bytes().decode("utf-8-sig"))
    if not isinstance(config, dict):
        raise ValueError("Config định danh phải là JSON object")

    def checked_names(values, name):
        if not isinstance(values, list) or not values or any(
            not isinstance(value, str) or not value or value != _clean_text(value)
            for value in values
        ):
            raise ValueError(f"{name} phải là danh sách chuỗi NFC, chữ thường, không rỗng")
        if len(set(values)) != len(values):
            raise ValueError(f"{name} có giá trị bị lặp")
        return values

    latin_tokens = checked_names(
        config.get("legal_entity_tokens_latin_suffix"), "legal_entity_tokens_latin_suffix"
    )
    vn_tokens = checked_names(
        config.get("legal_entity_tokens_vn_both_ends"), "legal_entity_tokens_vn_both_ends"
    )
    overlap_latin_vn = set(latin_tokens) & set(vn_tokens)
    if overlap_latin_vn:
        raise ValueError(f"Token trùng giữa nhóm Latin và nhóm Việt: {sorted(overlap_latin_vn)}")
    phrases = checked_names(config.get("legal_entity_phrases"), "legal_entity_phrases")
    singular_words = checked_names(
        config.get("singular_common_words"), "singular_common_words"
    )
    oem_markers = checked_names(config.get("oem_markers"), "oem_markers")
    placeholders = checked_names(config.get("model_placeholders"), "model_placeholders")
    all_entity = set(latin_tokens) | set(vn_tokens) | set(phrases)
    overlap = all_entity & set(placeholders)
    if overlap:
        raise ValueError(f"Trùng giữa danh sách pháp nhân và model_placeholders: {sorted(overlap)}")

    reference_phrases = checked_names(config.get("reference_phrases"), "reference_phrases")
    if any(phrase != _alnum_text(phrase) for phrase in reference_phrases):
        raise ValueError("reference_phrases phải ở dạng chữ/số cách nhau một khoảng trắng (vd 'theo e hsdt')")
    # Cờ riêng từng cụm tham chiếu (vd "mua tại": chi_khi_chiem_phan_chinh = chỉ tính là câu tham chiếu khi sau khi bỏ cụm, từ nối, tên nước, số
    # không còn từ riêng nào, để "Harris / Mua tại Việt Nam" vẫn là tên hãng). Cụm không có cờ giữ hành vi cũ: có mặt là bắt.
    phrase_options = config.get("reference_phrase_options", {})
    if not isinstance(phrase_options, dict) or any(
        phrase not in reference_phrases or not isinstance(opts, dict)
        or any(name != "chi_khi_chiem_phan_chinh" or not isinstance(flag, bool) for name, flag in opts.items())
        for phrase, opts in phrase_options.items()
    ):
        raise ValueError("reference_phrase_options: khóa phải là cụm trong reference_phrases, giá trị {chi_khi_chiem_phan_chinh: true/false}")
    residual_ignore = checked_names(config["reference_residual_ignore_tokens"], "reference_residual_ignore_tokens") if phrase_options else []
    # Lỗi gõ token pháp nhân Latin: token CUỐI cách một token pháp nhân Latin dài >= min_legal_chars không quá max_distance sửa thì coi là token pháp nhân.
    typo_config = config.get("legal_entity_typo")
    if typo_config is not None:
        if (not isinstance(typo_config, dict) or set(typo_config) != {"min_legal_chars", "max_distance"}
                or any(type(typo_config[key]) is not int or typo_config[key] <= 0 for key in typo_config)):
            raise ValueError("legal_entity_typo cần min_legal_chars và max_distance là số nguyên dương")

    min_chars = config.get("min_manufacturer_characters")
    if isinstance(min_chars, bool) or type(min_chars) is not int or min_chars <= 0:
        raise ValueError("min_manufacturer_characters phải là số nguyên dương")

    manufacturer_ids = config.get("manufacturer_rule_ids")
    if not isinstance(manufacturer_ids, dict) or any(
        not isinstance(manufacturer_ids.get(key), str) or not manufacturer_ids[key].strip()
        for key in ("accepted", "empty", "needs_review", "country_only",
                    "country_strip", "oem_relationship", "alias", "reference")
    ):
        raise ValueError(
            "manufacturer_rule_ids cần accepted, empty, needs_review, country_only, "
            "country_strip, oem_relationship, alias, reference"
        )
    model_ids = config.get("model_rule_ids")
    if not isinstance(model_ids, dict) or any(
        not isinstance(model_ids.get(key), str) or not model_ids[key].strip()
        for key in ("placeholder", "empty", "present", "reference")
    ):
        raise ValueError("model_rule_ids cần placeholder, empty, present, reference")

    # Từ điển quốc gia dùng lại từ origins; không tạo danh sách quốc gia mới.
    origin_normalization.load_rules()
    country_names = set(origin_normalization.ORIGIN_RULES["names"])

    aliases_path = ALIAS_RULES_PATH
    if aliases_path.exists():
        alias_config = json.loads(aliases_path.read_bytes().decode("utf-8-sig"))
    else:
        alias_config = {}
        logger.info("Không có file alias hãng: %s (dùng rỗng)", aliases_path)
    # Alias duyệt riêng lẻ và alias sinh từ cụm nằm trong bảng quyết định (cột lý do, người duyệt); gộp với alias từ điển ở manufacturer_aliases.json.
    if isinstance(alias_config, dict):
        alias_config = review_decisions.merge_aliases(alias_config, review_decisions.load_decisions(DECISIONS_PATH))
    if not isinstance(alias_config, dict) or any(
        not isinstance(key, str) or not key or key != _clean_text(key)
        or not isinstance(value, str) or not value or value != _clean_text(value)
        for key, value in alias_config.items()
    ):
        raise ValueError("manufacturer_aliases.json phải ánh xạ chuỗi NFC/chữ thường sang chuỗi NFC/chữ thường")

    IDENTITY_RULES = {
        "latin_tokens": set(latin_tokens),
        "vn_tokens": set(vn_tokens),
        "vn_token_seqs": {
            tuple(name.split()) for name in vn_tokens
        },
        "phrase_patterns": [
            re.compile(rf"(?<!\w){re.escape(phrase)}(?!\w)")
            for phrase in sorted(phrases, key=lambda x: (-len(x), x))
        ],
        "oem_markers": tuple(oem_markers),
        "reference_patterns": [
            (phrase, re.compile(rf"(?<!\w){re.escape(phrase)}(?!\w)"))
            for phrase in reference_phrases
        ],
        "reference_main_only": {phrase for phrase, opts in phrase_options.items() if opts.get("chi_khi_chiem_phan_chinh")},
        "reference_ignore": set(residual_ignore),
        "legal_typo": None if typo_config is None else {
            "max_distance": typo_config["max_distance"],
            "tokens": sorted(token for token in latin_tokens if " " not in token and len(token) >= typo_config["min_legal_chars"]),
        },
        "placeholders": set(placeholders),
        "singular_words": set(singular_words),
        "min_chars": min_chars,
        "country_names": country_names,
        "country_token_seqs": {
            tuple(name.split()): name for name in country_names if name
        },
        "manufacturer_rule_ids": manufacturer_ids,
        "model_rule_ids": model_ids,
        "aliases": dict(alias_config),
    }
    logger.info(
        "Đã nạp config định danh: %s | %s token Latin (cuối) | %s token Việt (đầu/cuối) | "
        "%s placeholder | %s tên quốc gia (từ origins) | %s alias hãng",
        RULES_PATH, len(latin_tokens), len(vn_tokens), len(placeholders),
        len(country_names), len(alias_config),
    )
    return IDENTITY_RULES


def _require_rules():
    if IDENTITY_RULES is None:
        raise RuntimeError("Cần gọi identity.load_rules() trước")


def _join_separated_latin_tokens(tokens, spans):
    """1a: gom token Latin viết rời thành dạng liền, CHỈ các mục đã biết.

    Chỉ áp ở CUỐI chuỗi — đúng quy tắc vị trí của token pháp nhân Latin.
    Ví dụ thật giữa chuỗi giữ nguyên: 'egyptian company for biotechnology
    s a e spectrum diagnostics' ("s a" không nằm cuối, không ghép).
    Token mới giữ span của token đầu; sau khi ghép, dạng liền thuộc danh
    sách token Latin cắt ở cuối.
    """
    result_tokens = list(tokens)
    result_spans = list(spans)
    for width in (5, 4, 3, 2):
        if len(result_tokens) < width:
            continue
        candidate = tuple(result_tokens[-width:])
        if candidate in _SEPARATED_FORMS:
            joined = _SEPARATED_FORMS[candidate]
            result_tokens = result_tokens[:-width] + [joined]
            result_spans = result_spans[:-width] + [result_spans[-width]]
            break
    return result_tokens, result_spans


_SEPARATED_FORMS = {
    ("s", "a", "s"): "sas",
    ("s", "a"): "sa",
    ("s", "r", "l"): "srl",
    ("s", "p", "a"): "spa",
    ("b", "v"): "bv",
    ("n", "v"): "nv",
    ("s", "l"): "sl",
    ("s", "r", "o"): "sro",
    ("s", "a", "u"): "sau",
    ("s", "a", "r", "l"): "sarl",
    ("s", "p", "z", "o", "o"): "spzoo",
    ("sp", "z", "o", "o"): "spzoo",
    ("sp", "zo", "o"): "spzoo",
}


def _singularize_common_words(tokens, rules):
    """1c: đưa về số nguyên CHỈ cho danh sách từ chung trong identity_rules.json."""
    singular = rules["singular_words"]
    return [token[:-1] if token in singular else token for token in tokens]


def _strip_entity_tokens(tokens, spans, rules):
    """Cắt token pháp nhân: Latin chỉ ở cuối (lặp được), Việt ở đầu hoặc cuối.

    `tokens` và `spans` song song (spans[i] = vị trí ký tự đầu của tokens[i]
    trong chuỗi đã fold); cắt token phải cắt cả hai để giữ ánh xạ vị trí.
    """
    latin, vn_seqs = rules["latin_tokens"], rules["vn_token_seqs"]
    changed = True
    while changed and tokens:
        changed = False
        # Cụm tiếng Việt: đầu hoặc cuối (so khớp nhiều từ theo token).
        for side in ("start", "end"):
            for width in (3, 2, 1):
                if len(tokens) < width:
                    continue
                candidate = tuple(tokens[:width]) if side == "start" else tuple(tokens[-width:])
                if candidate in vn_seqs:
                    if side == "start":
                        tokens, spans = tokens[width:], spans[width:]
                    else:
                        tokens, spans = tokens[:-width], spans[:-width]
                    changed = True
                    break
            if changed:
                break
        if changed:
            continue
        # Token Latin: chỉ ở cuối, có thể lặp (ví dụ 'co ltd'); hỗ trợ token
        # nhiều từ (ví dụ 'sdn bhd') khớp theo chuỗi token ở cuối.
        stripped = False
        if tokens[-1] in latin:
            tokens, spans = tokens[:-1], spans[:-1]
            stripped = True
        else:
            for width in (2, 3):
                if len(tokens) >= width and " ".join(tokens[-width:]) in latin:
                    tokens, spans = tokens[:-width], spans[:-width]
                    stripped = True
                    break
        if not stripped and len(tokens) >= 2 and _is_legal_typo(tokens[-1], rules):
            tokens, spans = tokens[:-1], spans[:-1]
            stripped = True
        if stripped:
            changed = True
    return tokens, spans


def _within_edits(a, b, limit):
    """Khoảng cách Levenshtein(a, b) <= limit (thay, thêm, bớt một ký tự mỗi bước), tính trực tiếp, không phụ thuộc thư viện ngoài."""
    if abs(len(a) - len(b)) > limit:
        return False
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1] <= limit


def _is_legal_typo(token, rules):
    """Token cuối là token pháp nhân Latin gõ sai (vd 'coporation', 'limidted'): chữ Latin thuần, KHÔNG đúng bằng token pháp nhân, cách một token dài >= min_legal_chars <= max_distance sửa."""
    typo = rules["legal_typo"]
    if typo is None or token in rules["latin_tokens"] or not (token.isascii() and token.isalpha()):
        return False
    return any(_within_edits(token, legal, typo["max_distance"]) for legal in typo["tokens"])


def _reference_phrase(value):
    """Cụm tham chiếu hồ sơ đầu tiên có trong giá trị (khớp nguyên từ), hoặc None."""
    text = _alnum_text(value)
    rules = IDENTITY_RULES
    for phrase, pattern in rules["reference_patterns"]:
        if pattern.search(text):
            if phrase in rules["reference_main_only"] and _has_own_tokens(text, rules):
                continue                # cụm yếu ("mua tại") đi kèm tên riêng: đây là tên hãng/model có ghi chú, không phải câu tham chiếu
            return phrase
    return None


def _has_own_tokens(text, rules):
    """Sau khi bỏ MỌI cụm tham chiếu, từ nối/ký hiệu trong reference_residual_ignore_tokens, tên nước và số: còn token nào thì giá trị có phần riêng."""
    for _phrase, pattern in rules["reference_patterns"]:
        text = pattern.sub(" ", text)
    country_tokens = {token for name in rules["country_names"] for token in name.split()}
    return any(token not in rules["reference_ignore"] and token not in country_tokens and not token.isdigit() for token in text.split())


def _separator_before_country(folded, country_start):
    """Có dấu phân cách trong chuỗi gốc ngay TRƯỚC tên nước (bỏ qua khoảng trắng)?

    Lùi từ vị trí ký tự đầu của tên nước trong chuỗi gốc; dấu gạch NẰM BÊN
    TRONG tên nước (vd 'ai-len') không bao giờ được xét vì quét dừng trước
    ký tự đầu của tên nước.
    """
    index = country_start - 1
    while index >= 0 and folded[index].isspace():
        index -= 1
    if index < 0:
        return False
    return not folded[index].isalnum()


def _strip_country_suffix(tokens, rules):
    """Cắt tên quốc gia ở cuối nếu phần còn lại vẫn đạt độ dài tối thiểu."""
    seq_map = rules["country_token_seqs"]
    min_chars = rules["min_chars"]
    for width in (3, 2, 1):
        if len(tokens) <= width:
            continue
        candidate = tuple(tokens[-width:])
        if candidate in seq_map:
            remaining = tokens[:-width]
            text = " ".join(remaining)
            if len(text) >= min_chars:
                return remaining, seq_map[candidate]
    return tokens, None


# Nhãn đứng đầu giá trị hãng (không phải tên hãng): bỏ nhãn + phần ngoặc ngay sau nhãn
# + dấu ":" hoặc "/" (bắt buộc, để không bắt nhầm tên công ty bắt đầu bằng chữ "hãng ...").
_LABEL_PATTERN = re.compile(
    r"^[\s\-–•*]*(?:cơ sở\s*-\s*hãng sản xuất|cơ sở sản xuất|hãng sản xuất|nhà sản xuất|hãng sx)"
    r"\s*(?:\([^)]*\)|máy chính)?\s*[:/]\s*"
)
_OWNER_MARKER = "chủ sở hữu"
_OWNER_TAIL = re.compile(r"[\s;,/:(\-]*(?:tên(?:\s*hãng)?|hãng\s*[,/]?\s*(?:nước)?|nước)?[\s;,/:(\-]*$")


_OWNER_LABEL_AFTER_MANUFACTURER = re.compile(r"^\s*(?:hãng\s*)?chủ sở hữu\s*[:/]\s*")


def strip_manufacturer_labels(folded):
    """Đã fold (casefold/NFC). Trả về (chuỗi đã bỏ nhãn, danh sách tên bước đã áp).

    1) Bỏ nhãn đầu giá trị (lặp tối đa 3 lần: "hãng sản xuất/ cơ sở sản xuất: ...").
       Nếu nhãn nhà sản xuất đi liền nhãn chủ sở hữu ("hãng sản xuất/ chủ sở hữu: X") thì
       bỏ luôn nhãn chủ sở hữu đó (cùng một tên cho cả hai vai).
    2) Nếu còn "chủ sở hữu": chỉ lấy phần TRƯỚC nhãn đó (bỏ "hãng", "hãng/nước", "tên", dấu cuối);
       phần trước không có chữ/số (giá trị bắt đầu bằng "chủ sở hữu") thì giữ nguyên.
    """
    steps, text = [], folded
    for _ in range(3):
        match = _LABEL_PATTERN.match(text)
        if not match and "label" in steps:
            match = _OWNER_LABEL_AFTER_MANUFACTURER.match(text)
        if not match or not text[match.end():].strip():
            break
        text = text[match.end():]
        if "label" not in steps:
            steps.append("label")
    index = text.find(_OWNER_MARKER)
    if index > 0:
        head = _OWNER_TAIL.sub("", text[:index]).strip()
        if any(character.isalnum() for character in head):
            text = head
            steps.append("owner")
    return text, steps


@lru_cache(maxsize=None)
def manufacturer_key(value):
    """Chuẩn hóa xác định tên hãng; không fuzzy, giữ giá trị gốc.

    Cắt tên quốc gia ở CUỐI key chỉ khi giá trị GỐC có dấu phân cách
    (dấu câu, bỏ qua khoảng trắng) ngay trước tên nước — phương án B, hành vi
    duy nhất từ v1.4. Dấu gạch nằm bên trong tên nước (vd 'ai-len') không
    phải dấu phân cách. Alias duyệt áp sau cùng.
    """
    _require_rules()
    rules = IDENTITY_RULES
    ids = rules["manufacturer_rule_ids"]
    if value is None:
        return {
            "manufacturer_key": None, "manufacturer_status": "empty",
            "manufacturer_rule": ids["empty"], "manufacturer_reason": "Thiếu hãng sản xuất",
            "manufacturer_country_cut": None, "manufacturer_key_pre_country": None,
        }
    if not isinstance(value, str):
        raise TypeError(f"Can chuoi, nhan {type(value).__name__}")
    folded = _clean_text(value)
    if not folded:
        return {
            "manufacturer_key": None, "manufacturer_status": "empty",
            "manufacturer_rule": ids["empty"], "manufacturer_reason": "Hãng sản xuất rỗng",
            "manufacturer_country_cut": None, "manufacturer_key_pre_country": None,
        }

    # Bỏ nhãn đầu giá trị ("hãng sản xuất:", "cơ sở sản xuất:"...) và phần "chủ sở hữu ...".
    folded, _label_steps = strip_manufacturer_labels(folded)
    reference = _reference_phrase(folded)
    if reference is not None:
        # Giá trị là câu tham chiếu hồ sơ ("Tham chiếu bảng chào giá"), không phải tên hãng.
        return {
            "manufacturer_key": None, "manufacturer_status": "needs_review",
            "manufacturer_rule": ids["reference"],
            "manufacturer_reason": f"Giá trị là câu tham chiếu hồ sơ: chứa cụm '{reference}'",
            "manufacturer_country_cut": None, "manufacturer_key_pre_country": None,
        }

    oem_marker = next((marker for marker in rules["oem_markers"] if marker in folded), None)

    # Bỏ cụm có dấu câu riêng (vd 's.a.') TRƯỚC khi dấu câu bị thay bằng
    # khoảng trắng; thay bằng khoảng trắng CÙNG ĐỘ DÀI để giữ ánh xạ vị trí.
    text = folded
    for pattern in rules["phrase_patterns"]:
        text = pattern.sub(lambda match: " " * (match.end() - match.start()), text)
    # Chỉ giữ chữ/số (giữ nguyên dấu tiếng Việt); ký tự khác thành khoảng trắng.
    # Chuỗi kết quả cùng độ dài với `text` (và `folded`) nên vị trí token trong
    # chuỗi này chính là vị trí trong chuỗi gốc đã fold.
    normalized = "".join(character if character.isalnum() else " " for character in text)
    tokens, spans = [], []
    for match in re.finditer(r"\S+", normalized):
        tokens.append(match.group())
        spans.append(match.start())
    # Bỏ chuỗi token của marker OEM khỏi key thống kê (khớp lần đầu, giá trị gốc không đụng).
    for marker in rules["oem_markers"]:
        marker_tokens = tuple(marker.split())
        width = len(marker_tokens)
        for start in range(len(tokens) - width + 1):
            if tuple(tokens[start:start + width]) == marker_tokens:
                tokens = tokens[:start] + tokens[start + width:]
                spans = spans[:start] + spans[start + width:]
                break
    tokens, spans = _join_separated_latin_tokens(tokens, spans)
    tokens, spans = _strip_entity_tokens(tokens, spans, rules)

    pre_country = " ".join(tokens)
    core_tokens, core_spans = list(tokens), list(spans)
    country_cut = None
    if core_tokens and " ".join(core_tokens) not in rules["country_names"]:
        candidate_tokens, candidate_cut = _strip_country_suffix(core_tokens, rules)
        if candidate_cut is not None:
            width = len(core_tokens) - len(candidate_tokens)
            country_start = core_spans[-width]
            # Chỉ cắt khi có dấu phân cách trong chuỗi gốc ngay trước tên nước.
            if _separator_before_country(folded, country_start):
                core_tokens = candidate_tokens
                core_spans = core_spans[:-width]
                country_cut = candidate_cut
                # Sau khi cắt quốc gia có thể lộ token pháp nhân mới ở cuối.
                core_tokens, core_spans = _strip_entity_tokens(core_tokens, core_spans, rules)
                # Lộ dạng rời mới ở cuối (vd 'erba lachema s r o séc' -> 'erba lachema s r o').
                core_tokens, core_spans = _join_separated_latin_tokens(core_tokens, core_spans)
                # Dạng liền vừa ghép ('sro', 'spa', 'sas'...) thuộc danh sách token
                # Latin nên phải cắt tiếp; thiếu bước này key còn hậu tố pháp nhân.
                core_tokens, core_spans = _strip_entity_tokens(core_tokens, core_spans, rules)
    core_tokens = _singularize_common_words(core_tokens, rules)
    core = " ".join(core_tokens)

    if oem_marker is not None:
        return {
            # Vẫn tính key để thống kê nhưng đánh dấu không dùng cho so sánh.
            "manufacturer_key": core or None,
            "manufacturer_status": "needs_review",
            "manufacturer_rule": ids["oem_relationship"],
            "manufacturer_reason": f"Chứa quan hệ OEM: '{oem_marker}'",
            "manufacturer_country_cut": country_cut,
            "manufacturer_key_pre_country": pre_country or None,
        }
    if not core:
        return {
            "manufacturer_key": None, "manufacturer_status": "needs_review",
            "manufacturer_rule": ids["needs_review"],
            "manufacturer_reason": "Chỉ còn hậu tố pháp nhân sau khi chuẩn hóa",
            "manufacturer_country_cut": country_cut,
            "manufacturer_key_pre_country": pre_country or None,
        }
    if core in rules["country_names"]:
        return {
            "manufacturer_key": None, "manufacturer_status": "country_only",
            "manufacturer_rule": ids["country_only"],
            "manufacturer_reason": f"Giá trị hãng chỉ là tên một quốc gia: '{core}'",
            "manufacturer_country_cut": None,
            "manufacturer_key_pre_country": core,
        }
    if len(core) < rules["min_chars"]:
        return {
            "manufacturer_key": core, "manufacturer_status": "needs_review",
            "manufacturer_rule": ids["needs_review"],
            "manufacturer_reason": f"Khóa hãng quá ngắn (< {rules['min_chars']} ký tự)",
            "manufacturer_country_cut": country_cut,
            "manufacturer_key_pre_country": pre_country or None,
        }
    result = {
        "manufacturer_key": core, "manufacturer_status": "accepted",
        "manufacturer_rule": ids["accepted"],
        "manufacturer_reason": "NFC + casefold + token pháp nhân đúng vị trí",
        "manufacturer_country_cut": country_cut,
        "manufacturer_key_pre_country": pre_country or None,
    }
    if country_cut is not None:
        result["manufacturer_rule"] = ids["country_strip"]
        result["manufacturer_reason"] = f"Cắt tên quốc gia ở cuối: '{country_cut}'"
    # Alias duyệt sẵn áp CUỐI CÙNG, sau mọi quy tắc tự động; đích alias không
    # bị chuẩn hóa/cắt tiếp (giữ nguyên như người dùng đã duyệt).
    alias_target = rules["aliases"].get(core)
    if alias_target is not None and alias_target != core:
        result["manufacturer_key"] = alias_target
        result["manufacturer_rule"] = ids["alias"]
        result["manufacturer_reason"] = (
            f"Áp alias duyệt sẵn: '{core}' -> '{alias_target}'"
        )
    return result


def model_loose_key(match_key):
    """model_match_key bỏ mọi ký tự không phải chữ/số (dấu cách, chấm, gạch, '/', ...); rỗng -> None."""
    if match_key is None:
        return None
    return "".join(character for character in match_key if character.isalnum()) or None


@lru_cache(maxsize=None)
def model_status(value):
    """Phân loại model: placeholder | empty | present; không sửa giá trị gốc."""
    _require_rules()
    rules = IDENTITY_RULES
    ids = rules["model_rule_ids"]
    if value is None:
        return {
            "model_status": "empty", "model_rule": ids["empty"],
            "model_reason": "Thiếu model", "model_match_key": None, "model_loose": None,
        }
    if not isinstance(value, str):
        raise TypeError(f"Can chuoi, nhan {type(value).__name__}")
    text = value.strip()
    if not text:
        return {
            "model_status": "empty", "model_rule": ids["empty"],
            "model_reason": "Model rỗng", "model_match_key": None, "model_loose": None,
        }
    match_key = _clean_text(text)
    reference = _reference_phrase(match_key)
    if reference is not None:
        return {
            "model_status": "placeholder", "model_rule": ids["reference"],
            "model_reason": f"Giá trị là câu tham chiếu hồ sơ: chứa cụm '{reference}'",
            "model_match_key": match_key, "model_loose": model_loose_key(match_key),
        }
    if match_key in rules["placeholders"]:
        return {
            "model_status": "placeholder", "model_rule": ids["placeholder"],
            "model_reason": f"Khớp placeholder config: '{match_key}'",
            "model_match_key": match_key, "model_loose": model_loose_key(match_key),
        }
    return {
        "model_status": "present", "model_rule": ids["present"],
        "model_reason": "Giá trị model giữ nguyên, không phải placeholder",
        "model_match_key": match_key, "model_loose": model_loose_key(match_key),
    }


def normalize_identity_fields(manufacturer, model):
    """Kết hợp chuẩn hóa hãng và phân loại model cho một dòng."""
    result = manufacturer_key(manufacturer)
    result.update(model_status(model))
    return result
