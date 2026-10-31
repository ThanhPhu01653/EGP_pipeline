"""Nhận diện ứng viên xuất xứ và quyết định gán chuẩn bằng quy tắc config."""

import hashlib
import json
import logging
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path


logger = logging.getLogger(__name__)
RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "origin_rules.json"
ORIGIN_RULES = None


def _clean_text(text):
    return " ".join(unicodedata.normalize("NFC", text).lower().split())


def _phrase_pattern(names):
    # Tên là dữ liệu, không được diễn giải thành cú pháp regex.
    alternatives = "|".join(re.escape(name) for name in sorted(names, key=lambda x: (-len(x), x)))
    return rf"(?<!\w)(?:{alternatives})(?!\w)"


def load_rules():
    """Kiểm tra toàn bộ config và compile regex một lần trước khi thay rules."""
    global ORIGIN_RULES
    config_bytes = RULES_PATH.read_bytes()
    config = json.loads(config_bytes.decode("utf-8-sig"))
    if not isinstance(config, dict):
        raise ValueError("Config xuất xứ phải là JSON object")

    def checked_names(values, name):
        if not isinstance(values, list) or not values or any(
            not isinstance(value, str) or not value or value != _clean_text(value)
            for value in values
        ):
            raise ValueError(f"{name} phải là danh sách chuỗi NFC, chữ thường, không rỗng")
        if len(set(values)) != len(values):
            raise ValueError(f"{name} có giá trị bị lặp")
        return values

    accepted = set(checked_names(config.get("accepted"), "accepted"))
    aliases = config.get("aliases")
    if not isinstance(aliases, dict) or not aliases:
        raise ValueError("aliases phải là object ánh xạ tên sang tên chuẩn")
    checked_names(list(aliases), "aliases.keys")
    if any(not isinstance(value, str) or value not in accepted for value in aliases.values()):
        raise ValueError("Đích alias phải có trong accepted")
    if accepted & set(aliases):
        raise ValueError("Tên xuất xứ trùng giữa accepted và aliases")
    typo = config.get("typo_rules")
    if not isinstance(typo, dict):
        raise ValueError("Thiếu typo_rules")
    for key in ("threshold", "min_margin"):
        value = typo.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"typo_rules.{key} phải là số từ 0 đến 1")
    for key in ("min_characters", "max_words"):
        if type(typo.get(key)) is not int or typo[key] <= 0:
            raise ValueError(f"typo_rules.{key} phải là số nguyên dương")
    if not isinstance(typo.get("rule_id"), str) or not typo["rule_id"].strip():
        raise ValueError("Thiếu typo_rules.rule_id")
    rule_id = config.get("rule_id")
    if not isinstance(rule_id, str) or not rule_id.strip():
        raise ValueError("Thiếu rule_id")

    names = {**{name: name for name in accepted}, **aliases}
    review_values = config.get("review_values")
    if not isinstance(review_values, dict) or any(
        not isinstance(key, str) or not key or key != _clean_text(key)
        or not isinstance(value, str) or not value.strip()
        for key, value in review_values.items()
    ):
        raise ValueError("review_values phải ánh xạ tên/mã chưa chắc chắn sang lý do")
    if set(review_values) & set(names):
        raise ValueError("review_values không được trùng accepted/aliases")

    context = config.get("candidate_rules")
    if not isinstance(context, dict):
        raise ValueError("Thiếu candidate_rules dạng object")
    for key in ("restricted_names", "list_connectors", "origin_labels", "scope_terms",
                "context_prefixes", "conditional_terms", "review_terms", "organization_markers",
                "short_code_names"):
        checked_names(context.get(key), f"candidate_rules.{key}")
    if set(context["restricted_names"]) - set(names):
        raise ValueError("restricted_names chứa tên chưa có trong từ điển")
    if set(context["short_code_names"]) - set(context["restricted_names"]):
        raise ValueError("short_code_names phải thuộc restricted_names")
    for key in ("segment_separator_pattern", "segment_trim_characters", "manufacturer_prefix_reject_pattern",
                "clear_separator_pattern", "country_tail_trim_characters", "manufacturer_model_pattern"):
        if not isinstance(context.get(key), str) or not context[key]:
            raise ValueError(f"Thiếu candidate_rules.{key}")
    exempt_terms = checked_names(
        context.get("review_terms_exempt_in_organization"), "candidate_rules.review_terms_exempt_in_organization"
    )
    if set(exempt_terms) - set(context["review_terms"]):
        raise ValueError("review_terms_exempt_in_organization phải thuộc review_terms")
    territory_rules = context.get("territory_rules")
    if not isinstance(territory_rules, list) or any(
        not isinstance(item, dict)
        or any(item.get(key) not in names for key in ("main", "other"))
        for item in territory_rules
    ):
        raise ValueError("candidate_rules.territory_rules phải là danh sách {main, other} với tên có trong từ điển")
    for key in ("max_manufacturer_prefix_words", "max_manufacturer_prefix_characters"):
        if type(context.get(key)) is not int or context[key] <= 0:
            raise ValueError(f"candidate_rules.{key} phải là số nguyên dương")

    decision_ids = config.get("decision_rule_ids")
    if not isinstance(decision_ids, dict) or any(
        not isinstance(decision_ids.get(key), str) or not decision_ids[key].strip()
        for key in ("extracted_single", "multiple_candidates", "scoped_origin", "needs_review", "unmapped",
                    "country_first", "manufacturer_country_suffix", "organization_country_tail",
                    "origin_labeled", "origin_territory_paren")
    ):
        raise ValueError("Thiếu decision_rule_ids cho các trạng thái nhận diện")

    # Lookahead thu các tên chồng lấn, sau đó chọn cụm dài nhất.
    alternatives = "|".join(re.escape(name) for name in sorted(names, key=lambda x: (-len(x), x)))
    candidate_pattern = re.compile(rf"(?<!\w)(?=(?P<country>{alternatives})(?!\w))")
    separator_pattern = re.compile(context["segment_separator_pattern"])
    clear_separator_pattern = re.compile(context["clear_separator_pattern"])
    if separator_pattern.search("") is not None or clear_separator_pattern.search("") is not None:
        raise ValueError("segment_separator_pattern không được khớp chuỗi rỗng")
    label = _phrase_pattern(context["origin_labels"])
    scope = _phrase_pattern(context["scope_terms"])
    prefix = _phrase_pattern(context["context_prefixes"])
    label_pattern = rf"(?:{label}(?:\s+{scope})?|{scope})\s*:\s*"

    ORIGIN_RULES = {
        "accepted": accepted, "aliases": aliases, "rule_id": rule_id,
        "typo": typo,
        "typo_names": tuple(
            (name, standard) for name, standard in sorted(names.items())
            if sum(char.isalpha() for char in name) >= typo["min_characters"]
            and len(name.split()) <= typo["max_words"]
        ),
        "typo_text_pattern": re.compile(r"[^\W\d_]+(?:[ -][^\W\d_]+)*"),
        "names": names, "review_values": review_values,
        "config_snapshot": config,
        "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
        "context": context, "decision_ids": decision_ids,
        "candidate_pattern": candidate_pattern,
        "separator_pattern": separator_pattern,
        "clear_separator_pattern": clear_separator_pattern,
        "organization_pattern": re.compile(_phrase_pattern(context["organization_markers"])),
        "code_attachment_pattern": re.compile(
            rf"\w[-_.](?:{'|'.join(re.escape(n) for n in context['short_code_names'])})(?!\w)"
            rf"|(?<!\w)(?:{'|'.join(re.escape(n) for n in context['short_code_names'])})[-_.]\w"
        ),
        "connector_pattern": re.compile(_phrase_pattern(context["list_connectors"])),
        "label_pattern": re.compile(label_pattern),
        "context_lead_pattern": re.compile(rf"(?:{label_pattern}|(?:{label_pattern})?{prefix}\s*:?\s*)"),
        "scope_pattern": re.compile(scope),
        "label_start_pattern": re.compile(
            "(?:" + "|".join(re.escape(x) for x in sorted(context["origin_labels"], key=lambda x: (-len(x), x))) + r")(?!\w)"
        ),
        "context_prefix_pattern": re.compile(prefix),
        "territory_rules": tuple((item["main"], item["other"]) for item in territory_rules),
        "review_pattern": re.compile(_phrase_pattern(context["review_terms"])),
        "conditional_pattern": re.compile(_phrase_pattern(context["conditional_terms"])),
        "prefix_reject_pattern": re.compile(context["manufacturer_prefix_reject_pattern"]),
        "manufacturer_model_pattern": re.compile(context["manufacturer_model_pattern"]),
        "review_value_pattern": re.compile(_phrase_pattern(review_values)) if review_values else None,
    }
    auto_correct_origin.cache_clear()
    logger.info(
        "Đã nạp config xuất xứ: %s | %s tên chuẩn | %s alias | Typo threshold=%s",
        RULES_PATH, len(accepted), len(aliases), typo["threshold"],
    )


@lru_cache(maxsize=50_000)
def auto_correct_origin(text):
    """SequenceMatcher; chỉ sửa khi vượt ngưỡng và cách biệt nước đứng thứ hai."""
    if ORIGIN_RULES is None:
        raise RuntimeError("Cần gọi origins.load_rules() trước")
    typo = ORIGIN_RULES["typo"]
    if (text in ORIGIN_RULES["names"]
            or sum(char.isalpha() for char in text) < typo["min_characters"]
            or len(text.split()) > typo["max_words"]
            or ORIGIN_RULES["typo_text_pattern"].fullmatch(text) is None):
        return None
    pending = ORIGIN_RULES["review_value_pattern"]
    if pending and pending.search(text):
        return None

    # Các alias cùng nước là một ứng viên, không cạnh tranh với nhau.
    by_country = {}
    cutoff = typo["threshold"] - typo["min_margin"]
    for name, standard in ORIGIN_RULES["typo_names"]:
        # Cận trên theo độ dài và quick_ratio chỉ dùng để bỏ phép so không thể đạt.
        if 2 * min(len(text), len(name)) / (len(text) + len(name)) < cutoff:
            continue
        matcher = SequenceMatcher(None, text, name, autojunk=False)
        if matcher.quick_ratio() < cutoff:
            continue
        score = matcher.ratio()
        if score > by_country.get(standard, (0, ""))[0]:
            by_country[standard] = (score, name)
    ranked = sorted(by_country.items(), key=lambda item: (-item[1][0], item[0]))
    if not ranked:
        return None
    standard, (score, name) = ranked[0]
    runner_up = ranked[1][1][0] if len(ranked) > 1 else 0
    if (score <= typo["threshold"] or score == runner_up
            or score - runner_up < typo["min_margin"] - 1e-12):
        return None
    return {"origin_standard": standard, "matched_to": name, "similarity": score}


def _normalized_with_offsets(original):
    """NFC/lower/gộp whitespace; mỗi ký tự tìm kiếm có khoảng tương ứng ở raw.

    start/end là chỉ số ký tự Python, end không bao gồm ký tự cuối. Một cụm
    ký tự gốc có dấu tổ hợp có thể tạo ra một ký tự NFC duy nhất.
    """
    nfc_chars, nfc_offsets = [], []
    start = 0
    while start < len(original):
        end = start + 1
        while end < len(original):
            char = original[end]
            if unicodedata.combining(char):
                end += 1
            elif "\u1100" <= char <= "\u11ff" and (
                unicodedata.normalize("NFC", original[start:end + 1])
                != unicodedata.normalize("NFC", original[start:end]) + char
            ):
                end += 1  # NFC cũng ghép được Hangul Jamo.
            else:
                break
        cluster = unicodedata.normalize("NFC", original[start:end])
        nfc_chars.extend(cluster)
        nfc_offsets.extend([(start, end)] * len(cluster))
        start = end

    lower_text = "".join(nfc_chars).lower()
    lower_offsets = [span for char, span in zip(nfc_chars, nfc_offsets) for _ in char.lower()]
    chars, offsets = [], []
    for char, span in zip(lower_text, lower_offsets):
        if char.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                offsets.append(span)
            elif chars:
                offsets[-1] = (offsets[-1][0], span[1])
        else:
            chars.append(char)
            offsets.append(span)
    if chars and chars[-1] == " ":
        chars.pop()
        offsets.pop()
    return "".join(chars), offsets


def _separators(text, matches, include_connectors=False, line_separators=()):
    """Chỉ xét dấu phân cách sau khi biết span tên nước; không chẻ ai-len."""
    patterns = [ORIGIN_RULES["separator_pattern"]]
    if include_connectors:
        patterns.append(ORIGIN_RULES["connector_pattern"])
    spans = []
    for pattern in patterns:
        for separator in pattern.finditer(text):
            start, end = separator.span()
            if not any(start < match["end"] and end > match["start"] for match in matches):
                spans.append((start, end))
    spans.extend(
        (start, end) for start, end in line_separators
        if not any(start < match["end"] and end > match["start"] for match in matches)
    )
    return sorted(set(spans))


def _line_separators(original, text, offsets):
    return [
        (index, index + 1) for index, (char, (start, end)) in enumerate(zip(text, offsets))
        if char == " " and any(c in original[start:end] for c in "\r\n")
    ]


def _typo_hits(original, text, offsets, exact_hits):
    """Thử cả trường và từng đoạn độc lập; không fuzzy từng từ trong mô tả."""
    separators = _separators(
        text, exact_hits, include_connectors=True,
        line_separators=_line_separators(original, text, offsets),
    )
    spans = {(0, len(text))}
    left = 0
    for start, end in separators:
        spans.add((left, start))
        left = end
    spans.add((left, len(text)))
    hits = []
    seen = set()
    trim = ORIGIN_RULES["context"]["segment_trim_characters"]
    for start, end in sorted(spans):
        while start < end and text[start] in trim:
            start += 1
        while end > start and text[end - 1] in trim:
            end -= 1
        lead = ORIGIN_RULES["context_lead_pattern"].match(text[start:end])
        if lead:
            start += lead.end()
        if (start >= end or (start, end) in seen
                or any(start < hit["end"] and end > hit["start"] for hit in exact_hits)):
            continue
        seen.add((start, end))
        corrected = auto_correct_origin(text[start:end])
        if corrected:
            hits.append({
                "name": text[start:end], "start": start, "end": end,
                **corrected, "kind": "auto_corrected",
            })
    # Một đoạn dài và đoạn con có thể cùng được sửa; chỉ giữ bằng chứng dài hơn.
    selected = []
    for hit in sorted(hits, key=lambda h: (-(h["end"] - h["start"]), h["start"])):
        if not any(hit["start"] < other["end"] and hit["end"] > other["start"] for other in selected):
            selected.append(hit)
    return selected


def _detect_prepared(original, text, offsets):
    hits = [
        {"name": match.group("country"), "start": match.start("country"), "end": match.end("country")}
        for match in ORIGIN_RULES["candidate_pattern"].finditer(text)
    ]
    selected = []
    for hit in sorted(hits, key=lambda h: (-(h["end"] - h["start"]), h["start"])):
        if not any(hit["start"] < other["end"] and hit["end"] > other["start"] for other in selected):
            selected.append(hit)
    selected.sort(key=lambda h: h["start"])
    separators = _separators(
        text, selected, include_connectors=True,
        line_separators=_line_separators(original, text, offsets),
    )
    context = ORIGIN_RULES["context"]
    valid_hits = []
    attached_codes = [m.span() for m in ORIGIN_RULES["code_attachment_pattern"].finditer(text)]
    for hit in selected:
        start, end = hit["start"], hit["end"]
        if hit["name"] in context["short_code_names"] and any(
            start < stop and end > begin for begin, stop in attached_codes
        ):
            continue
        if hit["name"] in context["restricted_names"]:
            left = max((stop for _, stop in separators if stop <= start), default=0)
            right = min((begin for begin, _ in separators if begin >= end), default=len(text))
            before, after = text[left:start], text[end:right]
            isolated = not before.strip(context["segment_trim_characters"])
            labelled = ORIGIN_RULES["context_lead_pattern"].fullmatch(before.lstrip()) is not None
            organization_tail = _organization_country_tail(text, start, end)
            if not organization_tail and (
                after.strip(context["segment_trim_characters"]) or not (isolated or labelled)
            ):
                continue
        valid_hits.append({
            **hit, "origin_standard": ORIGIN_RULES["names"][hit["name"]],
            "matched_to": hit["name"], "similarity": None,
            "kind": "accepted" if hit["name"] in ORIGIN_RULES["accepted"] else "alias",
        })
    corrected_hits = _typo_hits(original, text, offsets, valid_hits)
    matches, candidates = [], []
    for hit in sorted([*valid_hits, *corrected_hits], key=lambda h: h["start"]):
        start, end = hit["start"], hit["end"]
        standard = hit["origin_standard"]
        raw_start, raw_end = offsets[start][0], offsets[end - 1][1]
        matches.append({
            "matched_name": hit["name"], "matched_text": original[raw_start:raw_end],
            "origin_standard": standard, "start": raw_start, "end": raw_end,
            "normalized_start": start, "normalized_end": end,
            "match_kind": hit["kind"], "matched_to": hit["matched_to"],
            "similarity": hit["similarity"],
        })
        if standard not in candidates:
            candidates.append(standard)
    return {"origin_candidates": candidates, "origin_matches": matches}


def detect_origin_candidates(text):
    """Chỉ trả ứng viên/bằng chứng; không quyết định origin_standard hay trạng thái."""
    if ORIGIN_RULES is None:
        raise RuntimeError("Cần gọi origins.load_rules() trước")
    if not isinstance(text, str):
        raise TypeError("detect_origin_candidates cần chuỗi")
    normalized, offsets = _normalized_with_offsets(text)
    return _detect_prepared(text, normalized, offsets)


def _only_names_and_separators(text, start, matches):
    remainder = list(text[start:])
    for match in matches:
        begin, end = match["normalized_start"], match["normalized_end"]
        if begin >= start:
            remainder[begin - start:end - start] = " " * (end - begin)
    remainder = ORIGIN_RULES["separator_pattern"].sub(" ", "".join(remainder))
    return not remainder.strip(ORIGIN_RULES["context"]["segment_trim_characters"])


def _manufacturer_like(text, require_organization=False, new_structure=False):
    """Bộ lọc dùng chung cho phần tên hãng, không chuẩn hóa hay suy luận hãng."""
    context = ORIGIN_RULES["context"]
    if (not text or not any(char.isalpha() for char in text)
            or len(text.split()) > context["max_manufacturer_prefix_words"]
            or len(text) > context["max_manufacturer_prefix_characters"]
            or ORIGIN_RULES["prefix_reject_pattern"].search(text)):
        return False
    if new_structure and ORIGIN_RULES["manufacturer_model_pattern"].search(text):
        return False
    if require_organization:
        # Không lấy nước trong ngoặc làm hậu tố; ngoặc trong tên tổ chức phải cân bằng.
        depth = 0
        for char in text:
            depth += (char == "(") - (char == ")")
            if depth < 0:
                return False
        if depth or not ORIGIN_RULES["organization_pattern"].search(text):
            return False
    return True


def _organization_country_tail(text, start, end):
    """Ngoại lệ có điều kiện cho tên ngắn; cũng dùng tại bước quyết định."""
    if text[end:].strip(ORIGIN_RULES["context"]["country_tail_trim_characters"]):
        return False
    prefix = text[:start].rstrip()
    if not prefix or ORIGIN_RULES["clear_separator_pattern"].search(prefix[-1]):
        return False
    return _manufacturer_like(prefix, require_organization=True, new_structure=True)


def _simple_structure(text, matches, line_separators):
    # Hàm trả cả khóa rule lẫn lý do để báo cáo phân biệt từng giả định cấu trúc.
    if _only_names_and_separators(text, 0, matches):
        return "extracted_single", "Chỉ có tên/alias cùng một nước và dấu phân cách"
    label = ORIGIN_RULES["label_pattern"].match(text)
    if label and _only_names_and_separators(text, label.end(), matches):
        return "extracted_single", "Nhãn xuất xứ rõ ràng và một nước"
    spans = [{"start": m["normalized_start"], "end": m["normalized_end"]} for m in matches]
    separators = _separators(text, spans, line_separators=line_separators)
    for match in matches:
        if _organization_country_tail(text, match["normalized_start"], match["normalized_end"]):
            return "organization_country_tail", (
                "Tên tổ chức + nước cuối không có dấu phân cách; suy luận từ cấu trúc trường xuatXu, "
                "chưa xác minh xuất xứ từ hồ sơ"
            )
    # Nước đứng đầu: chỉ dùng dấu phân cách rõ ràng, không dùng dấu chấm trong tên hãng.
    first = matches[0]
    if first["normalized_start"] == 0:
        end = first["normalized_end"]
        tail = text[end:]
        stripped = tail.lstrip()
        separator = ORIGIN_RULES["clear_separator_pattern"].match(stripped)
        if separator:
            manufacturer = stripped[separator.end():].strip()
            if _manufacturer_like(manufacturer, new_structure=True):
                return "country_first", "Nước đứng đầu + dấu phân cách rõ ràng + tên hãng ngắn"
    for match in matches:
        start = match["normalized_start"]
        if not _only_names_and_separators(text, start, matches):
            continue
        for sep_start, sep_end in reversed(separators):
            if sep_end > start or text[sep_end:start].strip():
                continue
            prefix = text[:sep_start].strip()
            repeated_country = any(m["normalized_start"] < sep_start for m in matches)
            if _manufacturer_like(prefix, new_structure=repeated_country):
                return "manufacturer_country_suffix", (
                    "Tiền tố hãng ngắn + dấu phân cách + hậu tố chỉ chứa một nước; "
                    "các lần khớp cùng quốc gia được giữ làm bằng chứng"
                )
    return None


def _segment_spans(origin, text, offsets, matches):
    """Đoạn của chuỗi theo đúng cơ chế _separators (không tách bên trong tên nước)."""
    spans = [{"start": m["normalized_start"], "end": m["normalized_end"]} for m in matches]
    segments, position = [], 0
    for start, end in _separators(text, spans, line_separators=_line_separators(origin, text, offsets)):
        segments.append((position, start))
        position = end
    segments.append((position, len(text)))
    return [(begin, stop) for begin, stop in segments if stop > begin]


def _review_term_hits(origin, text, offsets, matches):
    """review_terms gây review; một số từ chung không tính khi nằm trong đoạn là tên tổ chức (O2)."""
    context = ORIGIN_RULES["context"]
    hits = list(ORIGIN_RULES["review_pattern"].finditer(text))
    exempt = set(context["review_terms_exempt_in_organization"])
    if not any(hit.group() in exempt for hit in hits):
        return [hit.group() for hit in hits]
    segments = _segment_spans(origin, text, offsets, matches)
    kept = []
    for hit in hits:
        if hit.group() in exempt:
            begin, stop = next(((b, s) for b, s in segments if b <= hit.start() < s), (0, len(text)))
            if ORIGIN_RULES["organization_pattern"].search(text[begin:stop]):
                continue
        kept.append(hit.group())
    return kept


def _labeled_origin(origin, text, offsets, matches):
    """O1/O1b: đoạn bắt đầu bằng nhãn xuất xứ và phần sau nhãn có đúng một nước -> nước đó.

    Bỏ qua các đoạn khác (kể cả khi chứa review_terms). Phần sau nhãn chứa
    conditional_terms/context_prefixes thì đoạn đó không dùng. Hai đoạn nhãn
    cho hai nước khác nhau -> không gán. Nhãn "chủ sở hữu" không phải origin_labels.
    """
    found = set()
    segments = _segment_spans(origin, text, offsets, matches)
    for index, (begin, stop) in enumerate(segments):
        lead = begin
        while lead < stop and not text[lead].isalnum():
            lead += 1
        label = ORIGIN_RULES["label_start_pattern"].match(text, lead, stop)
        if not label:
            continue
        after = label.end()
        while after < stop and text[after] in " :":
            after += 1
        tail = text[after:stop]
        if (ORIGIN_RULES["conditional_pattern"].search(tail)
                or ORIGIN_RULES["context_prefix_pattern"].search(tail)):
            continue
        countries = {
            m["origin_standard"] for m in matches
            if m["normalized_start"] >= after and m["normalized_end"] <= stop
        }
        if len(countries) == 1:
            if index + 1 < len(segments) and _slash_other_country(text, matches, countries, stop, segments[index + 1]):
                continue    # "Xuất xứ: Vương quốc Anh/Mỹ": nhiều nước, không gán theo nhãn
            found.add(next(iter(countries)))
    return next(iter(found)) if len(found) == 1 else None


def _slash_other_country(text, matches, countries, stop, next_segment):
    """Đoạn kế tiếp, ngăn bởi "/", chỉ gồm tên nước KHÁC nước đã tìm thấy ở đoạn nhãn."""
    begin, end = next_segment
    if "/" not in text[stop:begin]:
        return False
    inside = [m for m in matches if m["normalized_start"] >= begin and m["normalized_end"] <= end]
    if not inside or {m["origin_standard"] for m in inside} <= countries:
        return False
    rest = "".join(
        char for position, char in enumerate(text[begin:end], begin)
        if not any(m["normalized_start"] <= position < m["normalized_end"] for m in inside)
    )
    return not any(char.isalnum() for char in rest)


def _territory_origin(text, matches, candidates):
    """O3: {đài loan, trung quốc} với "trung quốc" trong ngoặc/sau dấu phân cách ngay sau đài loan -> đài loan."""
    for main, other in ORIGIN_RULES["territory_rules"]:
        if set(candidates) != {main, other}:
            continue
        mains = [m for m in matches if m["origin_standard"] == main]
        others = [m for m in matches if m["origin_standard"] == other]
        ok = bool(mains) and bool(others)
        for hit in others:
            before = [m for m in mains if m["normalized_end"] <= hit["normalized_start"]]
            if not before:
                ok = False
                break
            gap = text[max(m["normalized_end"] for m in before):hit["normalized_start"]]
            if not (gap.strip() and not gap.strip(" ,;/|-–—(")):
                ok = False
                break
        if ok:
            return main
    return None


def normalize_origin(origin):
    """Ưu tiên exact; chỉ gán chuẩn cho exact hoặc cấu trúc trích xuất rõ ràng."""
    if ORIGIN_RULES is None:
        raise RuntimeError("Cần gọi origins.load_rules() trước")
    result = {
        "origin_standard": None, "origin_status": "missing", "origin_rule": None,
        "origin_candidates": [], "origin_matches": [], "origin_reason": "Thiếu xuất xứ",
    }
    if origin is None:
        return result
    if not isinstance(origin, str):
        result.update(origin_status="invalid_type", origin_reason="Xuất xứ không phải chuỗi")
        return result
    text, offsets = _normalized_with_offsets(origin)
    if not text:
        return result
    result.update(_detect_prepared(origin, text, offsets))
    if text in ORIGIN_RULES["names"]:
        result.update(
            origin_standard=ORIGIN_RULES["names"][text],
            origin_status="accepted" if text in ORIGIN_RULES["accepted"] else "mapped",
            origin_rule=ORIGIN_RULES["rule_id"],
            origin_reason="Khớp chính xác toàn trường sau NFC/chữ thường/gộp khoảng trắng",
        )
        return result

    structure_rule = None
    pending_pattern = ORIGIN_RULES["review_value_pattern"]
    pending = [
        hit.group() for hit in pending_pattern.finditer(text)
        if not any(
            match["normalized_start"] <= hit.start() and hit.end() <= match["normalized_end"]
            for match in result["origin_matches"]
        )
    ] if pending_pattern else []
    if pending:
        status = "needs_review"
        reason = "; ".join(dict.fromkeys(ORIGIN_RULES["review_values"][name] for name in pending))
    elif not result["origin_candidates"]:
        status, reason = "unmapped", "Không có tên nước thỏa điều kiện nhận diện"
    else:
        conditional = [m.group() for m in ORIGIN_RULES["conditional_pattern"].finditer(text)]
        review = _review_term_hits(origin, text, offsets, result["origin_matches"])
        scope = [m.group() for m in ORIGIN_RULES["scope_pattern"].finditer(text)]
        if conditional:
            status, reason = "needs_review", "Điều kiện/phủ định/lựa chọn: " + ", ".join(dict.fromkeys(conditional))
        elif scope:
            status, reason = "scoped_origin", "Xuất xứ chỉ rõ phạm vi: " + ", ".join(dict.fromkeys(scope))
        elif len(result["origin_candidates"]) > 1 and (
            labeled := _labeled_origin(origin, text, offsets, result["origin_matches"])
        ):
            status, structure_rule = "extracted_single", "origin_labeled"
            reason = "Đoạn nhãn xuất xứ có đúng một nước; bỏ qua các đoạn khác (O1b)"
            result["origin_standard"] = labeled
        elif len(result["origin_candidates"]) > 1 and (
            territory := _territory_origin(text, result["origin_matches"], result["origin_candidates"])
        ):
            status, structure_rule = "extracted_single", "origin_territory_paren"
            reason = "Lãnh thổ + (Trung Quốc) trong ngoặc/sau dấu phân cách: chọn lãnh thổ"
            result["origin_standard"] = territory
        elif len(result["origin_candidates"]) > 1:
            status, reason = "multiple_candidates", "Có nhiều nước khác nhau; không tự chọn một nước"
        elif review and (
            labeled := _labeled_origin(origin, text, offsets, result["origin_matches"])
        ):
            status, structure_rule = "extracted_single", "origin_labeled"
            reason = "Đoạn nhãn xuất xứ có đúng một nước; bỏ qua review_terms ở đoạn khác (O1)"
            result["origin_standard"] = labeled
        elif review:
            status, reason = "needs_review", "Ngữ cảnh/mô tả cần kiểm tra: " + ", ".join(dict.fromkeys(review))
        else:
            simple = _simple_structure(
                text, result["origin_matches"], _line_separators(origin, text, offsets),
            )
            if simple:
                structure_rule, simple_reason = simple
                matches = result["origin_matches"]
                whole_typo = (
                    len(matches) == 1 and matches[0]["match_kind"] == "auto_corrected"
                    and matches[0]["normalized_start"] == 0
                    and matches[0]["normalized_end"] == len(text)
                )
                status = "auto_corrected" if whole_typo else "extracted_single"
                reason = (
                    f"SequenceMatcher: {text} → {matches[0]['matched_to']}; "
                    f"score={matches[0]['similarity']:.4f} > {ORIGIN_RULES['typo']['threshold']}"
                    if whole_typo else simple_reason
                )
                result["origin_standard"] = result["origin_candidates"][0]
            elif labeled := _labeled_origin(origin, text, offsets, result["origin_matches"]):
                status, structure_rule = "extracted_single", "origin_labeled"
                reason = "Đoạn nhãn xuất xứ có đúng một nước; cấu trúc còn lại không đơn giản (O1)"
                result["origin_standard"] = labeled
            else:
                status, reason = "needs_review", "Có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán"
    rule = ORIGIN_RULES["typo"]["rule_id"] if status == "auto_corrected" else ORIGIN_RULES["decision_ids"][status]
    if status == "extracted_single":
        rule = ORIGIN_RULES["decision_ids"][structure_rule]
    result.update(origin_status=status, origin_rule=rule, origin_reason=reason)
    return result
