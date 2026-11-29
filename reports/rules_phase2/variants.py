"""Biến thể cấu hình định danh để quy khác biệt về từng mục của pha 2 (2: lỗi gõ token pháp nhân; 3: alias viết tắt M5 + token SE/SAE; 4: cụm 'mua tại';
6: cụm 'chi tiết theo'/'theo biểu' + alias erba lachemma). Bật/tắt từng mục TRÊN bộ luật đã nạp (identity.IDENTITY_RULES), không sửa file config.

dùng: with variant(off={"item2", "item3"}): ...   # bộ luật = đầy đủ trừ các mục trong off
"""
import contextlib
import copy
import csv
from pathlib import Path

from equipment_normalization import identity
from equipment_normalization import review_decisions as rd

ITEMS = ("item2_typo_phap_nhan", "item3a_alias_viet_tat", "item3b_token_se_sae", "item4_mua_tai", "item6a_cum_tham_chieu", "item6b_alias_erba")
NEW_REF = {"item4_mua_tai": {"mua tại"}, "item6a_cum_tham_chieu": {"chi tiết theo", "theo biểu"}}
# alias mới của pha 2 (nhận diện qua cột ly_do của bảng quyết định): bắt đầu bằng 'pha2:'
ALIAS_TAG = {"item3a_alias_viet_tat": "pha2-M5:", "item6b_alias_erba": "pha2-erba:"}


def _pristine():
    identity.load_rules()
    return copy.deepcopy(identity.IDENTITY_RULES)


@contextlib.contextmanager
def variant(off=()):
    """Bộ luật đầy đủ (config hiện tại) trừ các mục trong `off`."""
    off = set(off)
    full = _pristine()
    rules = identity.IDENTITY_RULES
    if "item2_typo_phap_nhan" in off:
        rules["legal_typo"] = None
    if "item3b_token_se_sae" in off:
        rules["latin_tokens"] = set(rules["latin_tokens"]) - {"se", "sae"}
    gone = set().union(*(NEW_REF[i] for i in off if i in NEW_REF)) if off & set(NEW_REF) else set()
    if gone:
        rules["reference_patterns"] = [(p, rx) for p, rx in rules["reference_patterns"] if p not in gone]
    decisions = rd.load_decisions(identity.DECISIONS_PATH)
    drop = {r["gia_tri_a"] for r in rd.alias_rows(decisions) for item, tag in ALIAS_TAG.items() if item in off and r["ly_do"].startswith(tag)}
    if drop:
        rules["aliases"] = {k: v for k, v in rules["aliases"].items() if k not in drop}
    if "item3a_alias_viet_tat" in off:
        # alias cũ bị đổi đích vì alias M5 mới (alias_redirects.csv) trở về đích cũ khi tắt mục 3a
        path = Path(__file__).with_name("alias_redirects.csv")
        if path.exists():
            for row in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
                if row["alias_nguon"] in rules["aliases"]:
                    rules["aliases"][row["alias_nguon"]] = row["dich_cu"]
    identity.manufacturer_key.cache_clear()
    identity.model_status.cache_clear()
    try:
        yield rules
    finally:
        identity.IDENTITY_RULES = full
        identity.manufacturer_key.cache_clear()
        identity.model_status.cache_clear()
