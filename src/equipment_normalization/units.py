import json
import logging
import re

from difflib import SequenceMatcher
from pathlib import Path


logger = logging.getLogger(__name__)
PACKAGE_PARSED_STATUS = "package_parsed"
RULES_PATH = (
    Path(__file__).resolve().parents[2]
    / "config"
    / "units_rules.json"
)


def load_rules():
    """Load validated unit and packaging rules from the project config."""
    global PROFILE_RULES, UNIT_ALIASES, REVIEW_UNITS, INVALID_UNITS
    global ACCEPTED_UNITS, UNIT_RULE_IDS, PACKAGING_PATTERN, PACKAGING_CONTENT_UNIT_MAP

    with RULES_PATH.open("r", encoding="utf-8-sig") as file:
        rules = json.load(file)
    if not isinstance(rules, dict):
        raise ValueError("Config phải là JSON object")

    aliases = rules.get("unit_aliases")
    if not isinstance(aliases, dict) or any(
        not isinstance(key, str)
        or not key.strip()
        or not isinstance(value, str)
        or not value.strip()
        for key, value in aliases.items()
    ):
        raise ValueError("unit_aliases phải là object ánh xạ chuỗi không rỗng")

    groups = {}
    for key in ("review_units", "invalid_units", "accepted_units"):
        values = rules.get(key)
        if not isinstance(values, list) or any(
            not isinstance(value, str) or not value.strip()
            for value in values
        ):
            raise ValueError(f"{key} phải là JSON array các chuỗi không rỗng")
        groups[key] = set(values)

    ids = rules.get("unit_rule_ids")
    if not isinstance(ids, dict) or any(
        not isinstance(ids.get(key), str) or not ids[key].strip()
        for key in ("invalid", "review", "alias", "accepted")
    ):
        raise ValueError("unit_rule_ids cần invalid, review, alias, accepted")

    pattern_text = rules.get("packaging_pattern")
    if not isinstance(pattern_text, str) or not pattern_text:
        raise ValueError("Thiếu packaging_pattern dạng chuỗi")
    pattern = re.compile(pattern_text)
    if not {"package", "amount", "content_unit"} <= set(pattern.groupindex):
        raise ValueError("Regex cần nhóm tên package, amount, content_unit")
    if (
        not isinstance(rules.get("packaging_rule_id"), str)
        or not rules["packaging_rule_id"].strip()
    ):
        raise ValueError("Thiếu packaging_rule_id")

    content_map = rules.get("packaging_content_unit_map")
    if not isinstance(content_map, dict) or any(
        not isinstance(key, str) or not key.strip()
        or not isinstance(value, str) or not value.strip()
        for key, value in content_map.items()
    ):
        raise ValueError("packaging_content_unit_map phải là object ánh xạ chuỗi không rỗng")

    # Reject overlapping categories so rule order cannot hide config conflicts.
    named_sets = {"unit_aliases": set(aliases), **groups}
    names = list(named_sets)
    for index, left in enumerate(names):
        for right in names[index + 1 :]:
            overlap = named_sets[left] & named_sets[right]
            if overlap:
                raise ValueError(
                    f"Rule trùng giữa {left} và {right}: {sorted(overlap)}"
                )

    threshold = rules.get("unit_typo_threshold")
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not 0 <= threshold <= 1
    ):
        raise ValueError("unit_typo_threshold phải là số từ 0 đến 1")

    PROFILE_RULES = rules
    UNIT_ALIASES = aliases
    REVIEW_UNITS = groups["review_units"]
    INVALID_UNITS = groups["invalid_units"]
    ACCEPTED_UNITS = groups["accepted_units"]
    UNIT_RULE_IDS = ids
    PACKAGING_PATTERN = pattern
    PACKAGING_CONTENT_UNIT_MAP = content_map
    logger.info("Đã nạp config: %s | %s ánh xạ", RULES_PATH, len(aliases))


def auto_correct_unit(unit):
    # Do not fuzzy-match values containing digits, separators, or spaces.
    if not unit.isalpha():
        return None

    candidates = []
    for candidate in sorted(ACCEPTED_UNITS):
        if not candidate.isalpha():
            continue

        score = SequenceMatcher(
            None,
            unit,
            candidate,
            autojunk=False,
        ).ratio()
        candidates.append((candidate, score))

    candidates.sort(key=lambda item: (-item[1], item[0]))
    if not candidates:
        return None

    best_unit, best_score = candidates[0]
    threshold = PROFILE_RULES["unit_typo_threshold"]
    if best_score <= threshold:
        return None

    # Avoid choosing automatically when the best score is tied.
    if len(candidates) > 1 and candidates[1][1] == best_score:
        return None

    return {
        "unit_standard": best_unit,
        "unit_status": "auto_corrected",
        "unit_rule": "unit_typo_v1",
        "unit_similarity": best_score,
    }


def standardize_unit(unit):
    if unit is None or unit.strip() == "":
        return {
            "unit_standard": None,
            "unit_status": "missing",
            "unit_rule": None,
        }

    if unit in INVALID_UNITS:
        return {
            "unit_standard": None,
            "unit_status": "invalid",
            "unit_rule": UNIT_RULE_IDS["invalid"],
        }

    if unit in REVIEW_UNITS:
        return {
            "unit_standard": None,
            "unit_status": "needs_review",
            "unit_rule": UNIT_RULE_IDS["review"],
        }

    if unit in UNIT_ALIASES:
        return {
            "unit_standard": UNIT_ALIASES[unit],
            "unit_status": "mapped",
            "unit_rule": UNIT_RULE_IDS["alias"],
        }

    if unit in ACCEPTED_UNITS:
        return {
            "unit_standard": unit,
            "unit_status": "accepted",
            "unit_rule": UNIT_RULE_IDS["accepted"],
        }

    corrected = auto_correct_unit(unit)
    if corrected is not None:
        return corrected

    return {
        "unit_standard": None,
        "unit_status": "unmapped",
        "unit_rule": None,
    }


def parse_packaging(unit_text):
    result = {
        "package_unit": None,
        "package_content_amount": None,
        "package_content_unit": None,
        "packaging_status": "missing",
        "packaging_rule": None,
    }

    if unit_text is None or unit_text.strip() == "":
        return result

    match = PACKAGING_PATTERN.fullmatch(unit_text)
    if match is None:
        result["packaging_status"] = "not_parsed"
        return result

    amount_text = match.group("amount")
    if amount_text is None or re.fullmatch(r"[1-9][0-9]*", amount_text) is None:
        result["packaging_status"] = "needs_review"
        return result

    result.update(
        {
            "package_unit": match.group("package"),
            "package_content_amount": int(amount_text),
            "package_content_unit": PACKAGING_CONTENT_UNIT_MAP.get(
                match.group("content_unit"), match.group("content_unit")
            ),
            "packaging_status": "parsed",
            "packaging_rule": PROFILE_RULES["packaging_rule_id"],
        }
    )
    return result


def normalize_unit_fields(unit):
    """Chuẩn hóa đơn vị + quy cách; thêm unit_compare (đơn vị dùng để so sánh).

    Khi quy cách được parse (packaging_status = parsed): unit_standard = package
    (vd "hộp"), unit_status = "package_parsed" (coi là đã chuẩn hóa), unit_compare =
    "<package> <amount> <content_unit chuẩn>" (vd "hộp 100 test"). Không có quy cách:
    unit_compare = unit_standard. Giá trị gốc (unit_raw) không đổi.
    """
    unit_result = standardize_unit(unit)
    packaging_input = (
        unit_result["unit_standard"]
        if unit_result["unit_standard"] is not None
        else unit
    )

    if unit_result["unit_status"] in {"invalid", "needs_review"}:
        packaging_result = parse_packaging(None)
        packaging_result["packaging_status"] = "skipped_unit_status"
    else:
        packaging_result = parse_packaging(packaging_input)

    unit_compare = unit_result["unit_standard"]
    if packaging_result["packaging_status"] == "parsed":
        unit_compare = (
            f"{packaging_result['package_unit']} "
            f"{packaging_result['package_content_amount']} "
            f"{packaging_result['package_content_unit']}"
        )
        unit_result = {
            **unit_result,
            "unit_standard": packaging_result["package_unit"],
            "unit_status": PACKAGE_PARSED_STATUS,
            "unit_rule": packaging_result["packaging_rule"],
        }

    return {
        **unit_result,
        "unit_similarity": unit_result.get("unit_similarity"),
        "unit_compare": unit_compare,
        **packaging_result,
    }


# Giá quy đổi về đơn vị gốc (đo ở reports/package_base_check: donGia của dòng quy cách là giá CẢ BAO).
# lít/kg quy về ml/g bằng hệ số 1000 (reports/rules_tuning_v1/sim, mục U7: tỷ lệ giá ≈ 0,001).
BASE_UNIT_CONVERSION = {"lít": ("ml", 1000), "kg": ("g", 1000)}
BASE_UNIT_STATUSES = frozenset({"accepted", "mapped", PACKAGE_PARSED_STATUS})


def base_unit_fields(unit_standard, unit_status, package_content_amount, package_content_unit):
    """Đơn vị gốc và hệ số quy đổi: base_unit, base_factor (None nếu đơn vị chưa chuẩn hóa).

    package_parsed: base_unit = content_unit (test, ml, g, viên...), base_factor = số lượng nội dung
    ("Hộp/96 test" -> test, 96). Đơn vị đơn: base_unit = unit_standard, base_factor = 1.
    lít -> ml và kg -> g nhân thêm 1000. Không đổi unit_standard, unit_compare.
    """
    if unit_status == PACKAGE_PARSED_STATUS:
        unit, factor = package_content_unit, package_content_amount
        if not unit or type(factor) is not int or factor <= 0:
            return {"base_unit": None, "base_factor": None}
    elif unit_status in BASE_UNIT_STATUSES and unit_standard:
        unit, factor = unit_standard, 1
    else:
        return {"base_unit": None, "base_factor": None}
    if unit in BASE_UNIT_CONVERSION:
        unit, multiplier = BASE_UNIT_CONVERSION[unit]
        factor *= multiplier
    return {"base_unit": unit, "base_factor": factor}
