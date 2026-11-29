"""Kiểm tra các sửa áp vào Silver ở phiên chạy lại 23/11/2026 (chủ dự án duyệt):
  1. hãng An Phú: gộp hai tên dược phẩm về `cpdp và tbyt an phú`, tách khỏi `đầu tư y tế an phú`, `an phú` trần đứng riêng;
  2. cờ `manufacturer_nhieu_hang` (ô hãng dạng danh sách đánh số): chỉ cờ, key không đổi;
  3. cờ `model_nhieu_ma` (đếm chính xác; "9003/003" là MỘT mã): chỉ cờ, comparison_key và giá không đổi;
  4. từ khóa dự phòng của nhóm hàng (keywords_fallback): không đổi nhóm của dòng đã có nhóm.
Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_silver_rerun_2311 -v
Chuỗi hãng/model/tên lấy từ dữ liệu thật của Silver (reports/silver_rerun_prep/); dòng Bronze bao quanh là TỰ TẠO.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import equipments_silver as silver  # noqa: E402
from equipment_normalization import identity, origins, product_groups  # noqa: E402
from equipment_normalization import identity_fixes as fx  # noqa: E402
from test_silver_identity import bronze_row  # noqa: E402


def load_all_rules():
    silver.unit_normalization.load_rules()
    origins.load_rules()
    identity.load_rules()
    product_groups.load_rules()
    silver.cached_unit_fields.cache_clear()
    silver.cached_origin_fields.cache_clear()
    silver.cached_identity_fields.cache_clear()
    identity.manufacturer_key.cache_clear()


class AnPhuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_all_rules()

    def key(self, raw):
        return identity.manufacturer_key(raw)

    def test_pharma_names_merge_into_cpdp_entity(self):
        for raw in ("Công ty CP Dược phẩm và Thiết bị Y tế An Phú", "Công ty CP Dược Phẩm và TBYT An Phú",
                    "CÔNG TY CỔ PHẦN DƯỢC PHẨM VÀ THIẾT BỊ Y TẾ AN PHÚ", "Cty CP Dược phẩm và TBYT An Phú"):
            with self.subTest(raw=raw):
                result = self.key(raw)
                self.assertEqual(result["manufacturer_key"], "cpdp và tbyt an phú")
                self.assertEqual(result["manufacturer_status"], "accepted")

    def test_separate_from_dau_tu_y_te_an_phu(self):
        pharma = self.key("Công ty CP Dược phẩm và TBYT An Phú")["manufacturer_key"]
        invest = self.key("Công ty TNHH Đầu tư Y tế An Phú")["manufacturer_key"]
        self.assertEqual(invest, "đầu tư y tế an phú")
        self.assertNotEqual(pharma, invest)

    def test_bare_an_phu_stands_alone_and_is_not_an_alias(self):
        result = self.key("An Phú")
        self.assertEqual(result["manufacturer_key"], "an phú")
        self.assertNotEqual(result["manufacturer_rule"], identity.IDENTITY_RULES["manufacturer_rule_ids"]["alias"])
        aliases = identity.IDENTITY_RULES["aliases"]
        self.assertNotIn("an phú", aliases)                        # không là nguồn bí danh
        self.assertNotIn("an phú", set(aliases.values()))          # không là đích bí danh

    def test_alias_targets_are_not_aliased_again(self):
        aliases = identity.IDENTITY_RULES["aliases"]
        for target in set(aliases.values()):
            if target in aliases:
                self.assertEqual(aliases[target], target, f"đích alias bị alias tiếp: {target}")

    def test_config_values(self):
        data = json.loads((ROOT / "config" / "manufacturer_aliases.json").read_bytes().decode("utf-8-sig"))
        self.assertEqual(data["dược phẩm và thiết bị y tế an phú"], "cpdp và tbyt an phú")
        self.assertEqual(data["dược phẩm và tbyt an phú"], "cpdp và tbyt an phú")
        self.assertEqual(data["đầu tư an phú"], "đầu tư y tế an phú")      # không thuộc yêu cầu sửa, giữ nguyên


class NumberedManufacturerFlagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_all_rules()

    def test_numbered_lists_are_flagged(self):
        for raw in ("1. Medtronic Sofamor Danek Manufacturing \r 2. Medtronic Medical Costa Rica S.R.L",
                    "1. Becton Dickinson Caribe, Ltd.; \r 2. Becton, Dickinson and Company (BD) Integr",
                    "1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ",
                    "1. 3M Unitek OrthodonticProducts \r\n2. 3M POLAND"):
            with self.subTest(raw=raw):
                self.assertTrue(fx.is_manufacturer_numbered_list(raw))

    def test_normal_names_are_not_flagged(self):
        for raw in ("Công ty CP Nhựa y tế Việt Nam", "Roche Diagnostics GmbH/ Đức", "3M Company", "Abbott 1", None, "", 12):
            with self.subTest(raw=raw):
                self.assertFalse(fx.is_manufacturer_numbered_list(raw))

    def test_flag_only_key_and_tier_unchanged(self):
        raw = "1. Becton Dickinson Caribe, Ltd.; \r 2. Becton, Dickinson and Company (BD) Integr"
        record, _ = silver.transform_equipment(bronze_row(raw, "BT-01"), Path("x.json"), 1)
        self.assertTrue(record["manufacturer_nhieu_hang"])
        self.assertEqual(record["manufacturer_key"], identity.manufacturer_key(raw)["manufacturer_key"])   # key do luật cũ cho, không đổi
        plain, _ = silver.transform_equipment(bronze_row("Becton Dickinson", "BT-01"), Path("x.json"), 1)
        self.assertFalse(plain["manufacturer_nhieu_hang"])

    def test_schema_column(self):
        self.assertIn("manufacturer_nhieu_hang", silver.SCHEMA.names)
        self.assertEqual(str(silver.SCHEMA.field("manufacturer_nhieu_hang").type), "bool")


class ModelNhieuMaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_all_rules()

    def test_slash_inside_one_code_is_not_multi(self):
        for model in ("9003/003", "5/0", "HIV 1/2", "SL.144.L/R.03", "AB 210/18", "R2/0501", "9019/1", "MSI-40-092-40"):
            with self.subTest(model=model):
                self.assertFalse(fx.is_model_nhieu_ma(model))
                self.assertLessEqual(len(fx.split_model_codes(model)), 1)

    def test_lists_are_multi(self):
        cases = {
            "ST002:MPV; ST008:MPV; ST014:MPV": 3,
            "RQ9140A, RQ9140B, RQ9140C, RQ9140D": 4,
            "RQ9140A,\r\nRQ9140B,\r\nRQ9140C,\r\nRQ9140D": 4,
            "610132; 610133": 2,
            "PNM5001;\r\nPNM5002;\r\nPNM5007": 3,
            "136-2-4, 136-2-5, 136-2-6": 3,
            "ws-529-018;ws-529-014": 2,
        }
        for model, expected in cases.items():
            with self.subTest(model=model):
                self.assertTrue(fx.is_model_nhieu_ma(model))
                self.assertEqual(len(fx.split_model_codes(model)), expected)

    def test_not_multi_cases_from_real_data(self):
        for model in ("ITP01102\r\n-DS50",                      # một mã bị ngắt dòng
                      "Electrode, Reference",                    # mô tả, không có chữ số
                      "20ml/cc, kim các cỡ",                     # chỉ một đoạn là mã
                      "1,5",                                     # dấu phẩy thập phân
                      "AT3103\n", " THEG00AM\n", None, "", "   ", 771200):
            with self.subTest(model=model):
                self.assertFalse(fx.is_model_nhieu_ma(model))

    def test_labelled_description_counts_only_code_fields(self):
        text = "- Tên trên vỏ hộp: Elecsys FT4 IV\r\n- Mã hàng: 09043276190\r\n- Qui cách: 200 Test"
        self.assertFalse(fx.is_model_nhieu_ma(text))

    def test_duplicates_count_once(self):
        self.assertEqual(len(fx.split_model_codes("ST1620, ST0820, ST1620")), 2)

    def test_flag_only_key_and_price_unchanged(self):
        multi, _ = silver.transform_equipment(bronze_row("Bio-Rad Laboratories Inc.", "RQ9140A, RQ9140B"), Path("x.json"), 1)
        single, _ = silver.transform_equipment(bronze_row("Bio-Rad Laboratories Inc.", "9003/003"), Path("x.json"), 1)
        self.assertTrue(multi["model_nhieu_ma"])
        self.assertFalse(single["model_nhieu_ma"])
        self.assertEqual(multi["identity_tier"], "identified")                          # không bị loại khỏi identified
        self.assertEqual(multi["comparison_key"], "bio rad laboratories|rq9140arq9140b|hộp")   # không tách mã, model_loose giữ nguyên
        self.assertEqual(str(multi["unit_price"]), str(single["unit_price"]))
        self.assertIn("model_nhieu_ma", silver.SCHEMA.names)
        self.assertEqual(str(silver.SCHEMA.field("model_nhieu_ma").type), "bool")


class KeywordFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_all_rules()

    def classify(self, name, hs=None):
        return product_groups.classify_row(name, hs)

    def test_config_has_fallback(self):
        data = json.loads((ROOT / "config" / "product_group_rules.json").read_bytes().decode("utf-8-sig"))
        self.assertEqual(sum(len(v) for v in data["keywords_fallback"].values()), 186)
        self.assertEqual(sum(len(v) for v in data["keyword_start_only_fallback"].values()), 12)
        for phrases in data["keywords_fallback"].values():
            for phrase in phrases:
                self.assertNotIn("pha loãng", phrase)           # cụm pha loãng để Chưa phân loại (quyết định 23/11)

    def test_unmatched_names_get_fallback_group(self):
        cases = {"dầu parafin": ("Vật tư phòng xét nghiệm", "keyword_fallback"),
                 "kẹp rốn": ("Dụng cụ phẫu thuật, thủ thuật", "keyword_fallback"),
                 "creatinine": ("Hóa chất, sinh phẩm xét nghiệm", "keyword_fallback"),
                 "khí co2": ("Khí y tế", "keyword_fallback"),
                 "đèn mổ di động": ("Máy, thiết bị y tế", "keyword_fallback")}
        for name, (l2, source) in cases.items():
            with self.subTest(name=name):
                result = self.classify(name)
                self.assertEqual((result["product_group_l2"], result["product_group_source"]), (l2, source))

    def test_pha_loang_without_xet_nghiem_stays_unclassified(self):
        result = self.classify("dung dịch pha loãng")
        self.assertEqual(result["product_group_source"], "unclassified")
        self.assertEqual(result["product_group_l2"], "Chưa phân loại")
        self.assertEqual(self.classify("dung dịch pha loãng dùng cho xét nghiệm")["product_group_source"], "keyword")

    def test_fallback_never_changes_rows_that_already_have_a_group(self):
        """Tắt dự phòng rồi so: dòng đã có nhóm (hs/keyword) phải giữ NGUYÊN; chỉ dòng unclassified được đổi."""
        names = ["bơm tiêm 10ml", "điện cực xét nghiệm định lượng na+", "khóa 3 chạc có dây nối", "vít ổ cối",
                 "dung dịch khử khuẩn mức độ cao dụng cụ y tế", "bộ dụng cụ đặt vòng tránh thai", "băng gạc cầm máu",
                 "máy xét nghiệm sinh hóa", "định lượng glucose bằng test nhanh", "kim luồn tĩnh mạch", "nẹp khóa xương đùi",
                 "dầu parafin", "kẹp rốn", "creatinine", "khay quả đậu", "đèn clar", "ống nghiệm heparin", "thuốc thử xét nghiệm định lượng urea"]
        rules = product_groups.PRODUCT_GROUP_RULES
        with_fallback = {n: self.classify(n) for n in names}
        saved = (rules["fallback_phrases"], rules["fallback_max_tokens"], rules["fallback_starts"])
        try:
            rules["fallback_phrases"], rules["fallback_max_tokens"], rules["fallback_starts"] = {}, 0, {}
            product_groups.classify_name.cache_clear()
            without = {n: self.classify(n) for n in names}
        finally:
            rules["fallback_phrases"], rules["fallback_max_tokens"], rules["fallback_starts"] = saved
            product_groups.classify_name.cache_clear()
        changed_from_grouped = [n for n in names if without[n]["product_group_source"] != "unclassified" and with_fallback[n] != without[n]]
        self.assertEqual(changed_from_grouped, [])
        gained = [n for n in names if without[n]["product_group_source"] == "unclassified" and with_fallback[n]["product_group_source"] == "keyword_fallback"]
        self.assertTrue({"dầu parafin", "kẹp rốn", "creatinine"} <= set(gained))

    def test_electrode_stays_in_linh_kien_not_hoa_chat(self):
        """Ca lỗi của mô phỏng khi trộn vào `keywords` chính: 'định lượng' kéo điện cực sang hóa chất."""
        result = self.classify("điện cực xét nghiệm định lượng na+")
        self.assertEqual(result["product_group_l2"], "Linh kiện, phụ kiện máy")
        self.assertEqual(result["product_group_source"], "keyword")


if __name__ == "__main__":
    unittest.main()
