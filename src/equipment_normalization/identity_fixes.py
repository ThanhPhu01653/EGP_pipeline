"""Sửa định danh đã chốt 12/11 và 15/11/2026: luật chung gộp hãng (a, b, gia công), A (đơn vị đếm), C (cờ model_mo_ta).

Hàm thuần, không đọc dữ liệu; `equipments_silver.py` gọi (C theo dòng, A ở bước hậu xử lý toàn bộ chunk). Quyết định và lý do:
docs/project_context.md (bảng "Quyết định đã chốt", 12/11 và 15/11), mô phỏng: reports/identity_fix_sim/.

- Luật a: chỉ chặn TÊN TRẦN (key là đúng một địa danh, hoặc thuộc danh sách từ chung cố định). KHÔNG chặn "ngành + địa danh".
- Luật b: tên ghép gia công nhận biết bằng dấu hiệu (csh, nsx, hãng sản xuất, chủ sở hữu, oem, cho, hoặc).
- Luật gia công: công ty con cùng chủ sở hữu thì gộp; tên ghép "A sản xuất cho B" đứng riêng, không nối hai cụm.
  Verdict tay của chủ dự án (cụm đã soát) ưu tiên hơn luật a, b.
- Tên đại diện cụm: nhiều dòng nhất, bỏ qua tên chứa từ chỉ địa điểm sản xuất (config/alias_representative_rules.json).
- A: đơn vị đếm của cùng (hãng, model_loose) coi là một khi trung vị giá hai bên lệch trong khoảng đã duyệt.
- C: cờ `model_mo_ta`, KHÔNG loại dòng khỏi identified.
"""
import json
import re
import statistics
from collections import defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

UNIT_EQUIVALENCE_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "unit_equivalence_rules.json"
REPRESENTATIVE_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "alias_representative_rules.json"

# ----------------------------------------------------------------------------------------------------------------------
# Luật a: tên trần
# ----------------------------------------------------------------------------------------------------------------------
# Địa danh giữ nguyên cụm từ, không tách token đơn: "an phú", "bình an", "gia hưng" là tên công ty, không phải địa danh.
PLACE_NAMES = frozenset([
    "hangzhou", "shenzhen", "suzhou", "shanghai", "beijing", "guangzhou", "ningbo", "wuhan", "nanjing", "tianjin", "wenzhou", "huaian",
    "xiamen", "dongguan", "foshan", "hefei", "jinan", "qingdao", "dalian", "shenyang", "harbin", "chongqing", "chengdu", "changzhou",
    "wuxi", "nantong", "yangzhou", "zhuhai", "zhongshan", "taizhou", "jiaxing", "shaoxing", "jinhua", "huzhou", "yiwu", "yancheng",
    "xuzhou", "lianyungang", "changsha", "zhengzhou", "xian", "kunming", "fuzhou", "quanzhou", "shantou", "weihai", "yantai", "zibo",
    "weifang", "linyi", "tangshan", "shijiazhuang", "baoding", "langfang", "nanchang", "guiyang", "nanning", "taiyuan", "hohhot", "urumqi",
    "lanzhou", "xining", "yinchuan", "lhasa", "hainan", "haikou", "sanya", "jiangsu", "zhejiang", "guangdong", "shandong", "hebei", "henan",
    "hubei", "hunan", "fujian", "sichuan", "yunnan", "anhui", "jiangxi", "shanxi", "shaanxi", "liaoning", "jilin", "heilongjiang",
    "guangxi", "guizhou", "gansu", "qinghai", "ningxia", "xinjiang", "tibet", "mongolia", "taiwan", "taipei", "kaohsiung", "hongkong",
    "hong kong", "macau", "macao", "china", "prc", "pudong", "minhang", "songjiang", "jiading", "baoshan", "longgang", "nanshan", "futian",
    "luohu", "pingshan", "yuhang", "xiaoshan", "trung quốc", "thượng hải", "bắc kinh", "quảng châu", "thâm quyến", "hàng châu", "tô châu",
    "thiên tân", "vũ hán", "nam kinh", "hồng kông", "việt nam", "vietnam", "viet nam", "hà nội", "hanoi", "hồ chí minh", "ho chi minh",
    "sài gòn", "saigon", "hải phòng", "đà nẵng", "cần thơ", "huế", "bắc ninh", "bắc giang", "hải dương", "hưng yên", "nam định",
    "thái bình", "ninh bình", "hà nam", "vĩnh phúc", "phú thọ", "thái nguyên", "lạng sơn", "quảng ninh", "quảng nam", "quảng ngãi",
    "bình định", "phú yên", "khánh hòa", "nha trang", "đồng nai", "bình dương", "long an", "tiền giang", "bến tre", "vĩnh long",
    "đồng tháp", "an giang", "kiên giang", "cà mau", "bạc liêu", "sóc trăng", "trà vinh", "hậu giang", "tây ninh", "bình phước",
    "bà rịa vũng tàu", "vũng tàu", "lâm đồng", "đắk lắk", "đắc lắc", "gia lai", "kon tum", "nghệ an", "hà tĩnh", "thanh hóa", "quảng bình",
    "quảng trị", "thừa thiên huế", "lào cai", "yên bái", "tuyên quang", "hòa bình", "sơn la", "điện biên", "lai châu", "cao bằng",
    "bắc kạn", "hà giang",
])
FIXED_GENERIC_NAMES = frozenset({"prime", "biotech", "demo", "suture", "sản xuất thương mại"})


def is_bare_name(key):
    """Luật a: key là TÊN TRẦN (đúng một địa danh hoặc một từ chung cố định) thì không được làm bí danh hay cầu nối.

    "dược vật tư y tế hải dương", "dược phẩm vĩnh phúc", "thiết bị y tế sài gòn" (ngành + địa danh) KHÔNG bị chặn:
    đó là tên công ty thật.
    """
    return key in PLACE_NAMES or key in FIXED_GENERIC_NAMES


# ----------------------------------------------------------------------------------------------------------------------
# Luật b: dấu hiệu tên ghép / gia công
# ----------------------------------------------------------------------------------------------------------------------
COMPOUND_TOKENS = frozenset({"csh", "nsx", "oem", "cho", "hoặc"})
COMPOUND_PHRASES = ("hãng sản xuất", "chủ sở hữu")


def is_compound_name(key):
    """Luật b: key có dấu hiệu ghép hai hãng (A sản xuất cho B). Chỉ dùng dấu hiệu, không dò 'chứa tên hai cụm'."""
    return any(token in COMPOUND_TOKENS for token in key.split()) or any(phrase in key for phrase in COMPOUND_PHRASES)


# ----------------------------------------------------------------------------------------------------------------------
# Luật gia công: dựng cụm bí danh từ các cạnh (hai key chứa nhau trực tiếp và có model chung trực tiếp)
# ----------------------------------------------------------------------------------------------------------------------
class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, item):
        self.parent.setdefault(item, item)
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def build_alias_clusters(edges, reviewed_keys=frozenset(), manually_excluded=frozenset()):
    """Gom cạnh (a, b) thành cụm bằng Union-Find; trả về danh sách frozenset (cụm >= 2 key).

    - Cạnh có đầu mút trong `manually_excluded` (verdict tay tach/loai_ten) bị bỏ: tên đó đứng riêng, không làm cầu nối.
    - Cạnh có một đầu mút thuộc cụm đã soát tay (`reviewed_keys`) được miễn luật a, b (verdict tay ưu tiên).
    - Cạnh còn lại bị bỏ nếu một đầu mút là tên trần (luật a) hoặc tên ghép gia công (luật b): tên ghép đứng riêng,
      không gộp vào A cũng không gộp vào B, không nối hai cụm; tên trần của mỗi hãng vẫn ở cụm của hãng đó.
    """
    uf = _UnionFind()
    for a, b in edges:
        if a in manually_excluded or b in manually_excluded:
            continue
        if a not in reviewed_keys and b not in reviewed_keys:
            if any(is_bare_name(k) or is_compound_name(k) for k in (a, b)):
                continue
        uf.union(a, b)
    members = defaultdict(set)
    for key in list(uf.parent):
        members[uf.find(key)].add(key)
    return [frozenset(m) for m in members.values() if len(m) > 1]


@lru_cache(maxsize=1)
def load_representative_rules(path=REPRESENTATIVE_RULES_PATH):
    """Đọc danh sách từ chỉ địa điểm sản xuất từ config (không viết cứng trong code). Trả về {"location_phrases": tuple các tuple token}."""
    data = json.loads(Path(path).read_bytes().decode("utf-8-sig"))
    words = data["location_words"]
    if not isinstance(words, list) or not words or any(not isinstance(w, str) or not w.strip() for w in words):
        raise ValueError("alias_representative_rules.json: location_words phải là danh sách chuỗi không rỗng")
    return {"location_phrases": tuple(tuple(w.split()) for w in words)}


def has_location_word(key, rules=None):
    """Key chứa (nguyên token) một từ/cụm chỉ địa điểm sản xuất (factory, plant, office, nhà máy, chi nhánh, ...)."""
    rules = rules or load_representative_rules()
    tokens = tuple(key.split())
    for phrase in rules["location_phrases"]:
        n = len(phrase)
        if any(tokens[i:i + n] == phrase for i in range(len(tokens) - n + 1)):
            return True
    return False


def choose_representative(cluster, row_counts, rules=None):
    """Tên đại diện của cụm (luật chốt 15/11): thành viên có nhiều dòng identified nhất, BỎ QUA tên chứa từ chỉ địa điểm sản xuất
    (danh sách ở config/alias_representative_rules.json). Nếu mọi tên đều chứa thì giữ luật cũ (nhiều dòng nhất). Hòa: theo thứ tự chữ.

    `rules={"location_phrases": ()}` tái hiện luật cũ (chỉ nhiều dòng nhất)."""
    rules = rules or load_representative_rules()
    eligible = [k for k in cluster if not has_location_word(k, rules)]
    pool = eligible or list(cluster)
    return sorted(pool, key=lambda k: (-row_counts.get(k, 0), k))[0]


# ----------------------------------------------------------------------------------------------------------------------
# A: đơn vị đếm tương đương theo bằng chứng giá
# ----------------------------------------------------------------------------------------------------------------------
def load_unit_equivalence_rules(path=UNIT_EQUIVALENCE_RULES_PATH):
    data = json.loads(Path(path).read_bytes().decode("utf-8-sig"))
    units = data["count_units"]
    if not isinstance(units, list) or not units or any(not isinstance(u, str) or not u for u in units):
        raise ValueError("unit_equivalence_rules.json: count_units phải là danh sách chuỗi không rỗng")
    rules = {
        "count_units": frozenset(units),
        "min_priced_rows": int(data["min_priced_rows_per_unit"]),
        "ratio_min": Decimal(str(data["median_ratio_min"])),
        "ratio_max": Decimal(str(data["median_ratio_max"])),
    }
    if rules["min_priced_rows"] < 1 or rules["ratio_min"] <= 0 or rules["ratio_min"] > rules["ratio_max"]:
        raise ValueError("unit_equivalence_rules.json: tham số không hợp lệ")
    return rules


def unit_equivalence_map(units, rules):
    """units: {đơn_vị: (số_dòng, [giá > 0])} của MỘT (hãng, model_loose). Trả về {đơn_vị_bị_gộp: đơn_vị_đại_diện}.

    Hai đơn vị đếm được coi là một khi mỗi bên có >= min_priced_rows dòng giá > 0 và
    tỷ lệ = trung vị (đơn vị ít dòng) / trung vị (đơn vị nhiều dòng; hòa: theo thứ tự chữ) nằm trong [ratio_min, ratio_max].
    Gộp bắc cầu trong nhóm; đại diện = đơn vị nhiều dòng nhất của thành phần.
    """
    names = sorted((u for u in units if u in rules["count_units"]), key=lambda u: (-units[u][0], u))
    if len(names) < 2:
        return {}
    uf = _UnionFind()
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pa_, pb = units[a][1], units[b][1]
            if len(pa_) < rules["min_priced_rows"] or len(pb) < rules["min_priced_rows"]:
                continue
            ratio = Decimal(statistics.median(pb)) / Decimal(statistics.median(pa_))
            if rules["ratio_min"] <= ratio <= rules["ratio_max"]:
                uf.union(a, b)
    comps = defaultdict(list)
    for u in names:
        comps[uf.find(u)].append(u)
    result = {}
    for members in comps.values():
        for unit in members[1:]:
            result[unit] = members[0]
    return result


def rebase_unit_after_equivalence(base_unit, base_factor, old_unit, new_unit):
    """`base_unit` mới của một dòng bị bước A đổi `unit_compare` từ `old_unit` sang `new_unit` (chốt 15/11, phương án 1).

    Chỉ an toàn khi dòng là đơn vị đếm đơn (base_factor = 1, base_unit = unit_compare cũ): khi đó đổi nhãn đơn vị không đổi
    giá quy đổi (price_per_base_unit = unit_price / 1). Khác đi (hệ số khác 1, thiếu hệ số, base_unit không phải đơn vị cũ) thì
    DỪNG bằng ValueError thay vì đoán. Không đụng quy đổi D7 (lít -> ml, kg -> g nhân 1000; hộp -> đơn vị chứa).
    """
    if base_factor != 1:
        raise ValueError(f"Bước A đổi unit_compare {old_unit!r} -> {new_unit!r} cho dòng có base_factor = {base_factor!r} (phải = 1)")
    if base_unit != old_unit:
        raise ValueError(f"Bước A đổi unit_compare {old_unit!r} -> {new_unit!r} nhưng base_unit = {base_unit!r} (phải = đơn vị cũ)")
    return new_unit


# ----------------------------------------------------------------------------------------------------------------------
# C: cờ model dạng mô tả (không loại dòng khỏi identified)
# ----------------------------------------------------------------------------------------------------------------------
_VN_CHARS = frozenset("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
_RX_WORD = re.compile(r"[^\W\d_]+")
_RX_PHRASE = re.compile(r"không có|(?<![^\W_])theo(?![^\W_])|các cỡ")
_RX_SPLIT = re.compile(r"[^\w]+")


def _tokens(text):
    return [t for t in _RX_SPLIT.split(text.casefold()) if t]


def is_model_mo_ta(model_raw, equipment_name):
    """Cờ `model_mo_ta`: model_raw giống mô tả hơn là mã model. Đúng khi thỏa ít nhất một:
    (1) >= 3 từ tiếng Việt có dấu; (2) >= 2 token và >= 60% token trùng equipment_name; (3) chứa 'không có', từ 'theo', hoặc 'các cỡ'.
    Heuristic chưa soát tay; chỉ gắn cờ, không loại khỏi identified.
    """
    if not isinstance(model_raw, str) or not model_raw.strip():
        return False
    low = model_raw.casefold()
    if sum(1 for w in _RX_WORD.findall(low) if any(ch in _VN_CHARS for ch in w)) >= 3:
        return True
    tm = _tokens(model_raw)
    if len(tm) >= 2 and isinstance(equipment_name, str):
        te = set(_tokens(equipment_name))
        if sum(1 for t in tm if t in te) / len(tm) >= 0.6:
            return True
    return bool(_RX_PHRASE.search(low))
