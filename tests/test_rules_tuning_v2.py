"""Kiểm tra đợt áp quy tắc 31/10 (đơn vị U1–U6, xuất xứ O1–O4, cụm tham chiếu hãng/model).

Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_rules_tuning_v2 -v
Giá trị lấy từ báo cáo mô phỏng (reports/rules_tuning_v1/sim/REPORT_AB.md) và Silver thật; dòng Bronze
bao quanh là dữ liệu TỰ TẠO (cấu trúc Bronze) trừ khi ghi chú khác.
"""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import equipments_silver as silver
from equipment_normalization import identity, origins, units
from test_silver_identity import bronze_row

MFR = "Bio-Rad Laboratories Inc."  # hãng accepted -> key "bio rad laboratories"


def reload_all():
    units.load_rules()
    origins.load_rules()
    identity.load_rules()
    silver.cached_unit_fields.cache_clear()
    silver.cached_origin_fields.cache_clear()
    silver.cached_identity_fields.cache_clear()
    identity.manufacturer_key.cache_clear()
    identity.model_status.cache_clear()


class SilverCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reload_all()

    def row(self, manufacturer=MFR, model="ABC-123", unit="hộp", origin="Đức"):
        data = bronze_row(manufacturer, model, unit)
        data["xuatXu"] = origin
        record, _ = silver.transform_equipment(data, "bronze.jsonl", 1)
        return record


class UnitRuleTests(SilverCase):
    def assert_unit(self, raw, status, standard, compare):
        record = self.row(unit=raw)
        self.assertEqual(
            (record["unit_status"], record["unit_standard"], record["unit_compare"]),
            (status, standard, compare), raw,
        )
        return record

    def test_u1_u2_packaging_parsed_becomes_standardized_with_compare_unit(self):
        record = self.assert_unit("Hộp (24 test)", "package_parsed", "hộp", "hộp 24 test")
        self.assertEqual(record["packaging_status"], "parsed")
        self.assertEqual(record["package_content_amount"], 24)
        self.assertEqual(record["identity_tier"], "identified")
        self.assertEqual(record["comparison_key"], "bio rad laboratories|abc123|hộp 24 test")
        self.assertEqual(record["unit_raw"], "Hộp (24 test)")  # giá trị gốc giữ nguyên

    def test_u2_content_unit_normalized(self):
        self.assert_unit("chai/4L", "package_parsed", "chai", "chai 4 lít")
        self.assert_unit("Hộp/100 tests", "package_parsed", "hộp", "hộp 100 test")
        self.assert_unit("Lọ 250ml", "package_parsed", "lọ", "lọ 250 ml")
        self.assert_unit("Hộp 100 chiếc", "package_parsed", "hộp", "hộp 100 cái")
        self.assert_unit("Chai (750ml)", "package_parsed", "chai", "chai 750 ml")
        self.assert_unit("Bình 175 Lít", "package_parsed", "bình", "bình 175 lít")
        self.assert_unit("Túi/2 kg", "package_parsed", "túi", "túi 2 kg")
        self.assert_unit("Bộ/10 test", "package_parsed", "bộ", "bộ 10 test")

    def test_u1_aliases_removed_and_different_packagings_do_not_merge(self):
        self.assertNotIn("hộp/100 tests", units.UNIT_ALIASES)
        self.assertNotIn("hộp (100 test)", units.UNIT_ALIASES)
        keys = {self.row(unit=u)["comparison_key"] for u in ("Hộp/100 tests", "Hộp (100 test)")}
        self.assertEqual(keys, {"bio rad laboratories|abc123|hộp 100 test"})
        self.assertNotEqual(
            self.row(unit="Hộp/100 tests")["comparison_key"],
            self.row(unit="Hộp/300 tests")["comparison_key"],
        )
        self.assertNotEqual(
            self.row(unit="Hộp/100 tests")["comparison_key"], self.row(unit="hộp")["comparison_key"]
        )

    def test_no_packaging_compare_equals_standard(self):
        self.assert_unit("Hộp", "accepted", "hộp", "hộp")
        self.assert_unit("Cuộn", "accepted", "cuộn", "cuộn")
        record = self.row(unit="đơn vị lạ ???")
        self.assertIsNone(record["unit_compare"])
        self.assertEqual(record["identity_tier"], "unidentified")

    def test_u3_aliases(self):
        self.assert_unit("Vĩ", "mapped", "vỉ", "vỉ")
        self.assert_unit("Cai", "mapped", "cái", "cái")

    def test_u4_counting_units_accepted(self):
        for raw in ("Con", "Lá", "Hàm", "Răng"):
            self.assert_unit(raw, "accepted", raw.lower(), raw.lower())

    def test_u5_chiec_maps_to_cai_and_kr_merges(self):
        self.assert_unit("Chiếc", "mapped", "cái", "cái")
        self.assertNotIn("chiếc", units.ACCEPTED_UNITS)
        keys = {self.row(manufacturer="Công ty cổ phần nhựa y tế Việt Nam", model="KR", unit=u)["comparison_key"]
                for u in ("Cái", "Chiếc")}
        self.assertEqual(keys, {"nhựa y tế việt nam|kr|cái"})

    def test_u6_synonym_aliases(self):
        self.assert_unit("Xấp", "mapped", "tập", "tập")
        self.assert_unit("Tệp", "mapped", "tập", "tập")
        self.assert_unit("Tấm", "mapped", "tờ", "tờ")
        self.assert_unit("Cặp", "mapped", "đôi", "đôi")

    def test_u6_not_merged_units_stay_distinct(self):
        # cuộn/khoanh khác loại hàng; ml/lít, g/kg không quy đổi; liếp giữ nguyên.
        for raw in ("cuộn", "khoanh", "ml", "lít", "g", "kg", "liếp", "bộ", "cây", "miếng"):
            self.assert_unit(raw, "accepted", raw, raw)
        self.assertNotEqual(self.row(unit="ml")["comparison_key"], self.row(unit="lít")["comparison_key"])

    def test_review_units_kept(self):
        for raw in ("Chai/lọ", "Cái/bộ", "Hộp (bộ)"):
            record = self.row(unit=raw)
            self.assertEqual(record["unit_status"], "needs_review", raw)
            self.assertEqual(record["identity_tier"], "unidentified")
            self.assertIsNone(record["unit_compare"])
        for raw in ("con", "lá", "hàm", "răng", "cai", "vĩ"):
            self.assertNotIn(raw, units.REVIEW_UNITS)

    def test_auto_corrected_still_excluded_from_identified(self):
        fields = {"manufacturer_status": "accepted", "manufacturer_key": "abc",
                  "model_status": "present", "model_match_key": "m1", "model_loose": "m1"}
        self.assertEqual(silver.derive_identity_tier(fields, "auto_corrected", "hộp"), ("unidentified", None))
        self.assertEqual(silver.derive_identity_tier(fields, "package_parsed", "hộp 100 test"),
                         ("identified", "abc|m1|hộp 100 test"))

    def test_schema_has_unit_compare(self):
        self.assertIn("unit_compare", silver.SCHEMA.names)
        self.assertEqual(silver.SCHEMA.metadata[b"silver_stage"], b"unit_packaging_origin_identity_product_group_v3")

    def test_content_unit_map_is_required_config(self):
        config = json.loads(units.RULES_PATH.read_bytes().decode("utf-8-sig"))
        del config["packaging_content_unit_map"]
        original = units.RULES_PATH
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "units_rules.json"
            path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
            units.RULES_PATH = path
            try:
                with self.assertRaises(ValueError):
                    units.load_rules()
            finally:
                units.RULES_PATH = original
                reload_all()


class OriginRuleTests(SilverCase):
    def origin(self, raw):
        return origins.normalize_origin(raw)

    def test_o1_label_beats_review_terms_in_other_segments(self):
        # Mẫu O1 trong REPORT_AB.md
        result = self.origin(
            "Xuất xứ: Ấn Độ, Ký mã hiệu: SPL2347, Hãng sản xuất: Peters Surgical India"
        )
        self.assertEqual((result["origin_status"], result["origin_standard"], result["origin_rule"]),
                         ("extracted_single", "ấn độ", "origin_labeled_v1"))
        result = self.origin("Hãng sản xuất: NOPA\r\nXuất xứ: Đức")
        self.assertEqual((result["origin_status"], result["origin_standard"]), ("extracted_single", "đức"))

    def test_o1b_label_resolves_multiple_candidates_real_mti_case(self):
        # Silver thật: hãng ghi Đức, đoạn "Xuất xứ:" ghi Trung Quốc.
        raw = ("Model: Auto ISE500\r\nKý mã hiệu: MTIS500\r\n"
               "Hãng sản xuất: MTI Diagnostics GmbH/ Đức\r\nXuất xứ: Trung Quốc")
        result = self.origin(raw)
        self.assertEqual(result["origin_candidates"], ["đức", "trung quốc"])
        self.assertEqual((result["origin_status"], result["origin_standard"], result["origin_rule"]),
                         ("extracted_single", "trung quốc", "origin_labeled_v1"))

    def test_o1_does_not_apply_without_label_or_with_conflict_or_condition(self):
        for raw, status in (
            ("Randox/Anh, RQ9140", "needs_review"),               # không có nhãn
            ("Đức, G7", "needs_review"),
            ("Xuất xứ: Đức; Origin: Mỹ", "multiple_candidates"),   # hai nhãn hai nước
            ("Xuất xứ: Đức hoặc Mỹ", "needs_review"),             # conditional_terms
            ("Xuất xứ: không phải Trung Quốc", "needs_review"),    # context_prefixes/conditional
            ("Nước chủ sở hữu: Nhật Bản; Xuất xứ: Mỹ", "extracted_single"),  # nhãn chủ sở hữu bị bỏ qua, chỉ dùng đoạn xuất xứ
        ):
            with self.subTest(raw=raw):
                self.assertEqual(self.origin(raw)["origin_status"], status)

    def test_o1_keeps_existing_simple_rule_for_plain_label(self):
        result = self.origin("Xuất xứ: Việt Nam")
        self.assertEqual((result["origin_status"], result["origin_rule"]),
                         ("extracted_single", "origin_simple_structure_v1"))

    def test_o2_generic_review_term_inside_organization_name(self):
        result = self.origin("Công ty cổ phần công nghệ Lavitec/Việt Nam")  # Silver thật, 51 dòng
        self.assertEqual((result["origin_status"], result["origin_standard"]), ("extracted_single", "việt nam"))
        # từ chung ngoài tên tổ chức vẫn gây review
        self.assertEqual(self.origin("công nghệ germany")["origin_status"], "needs_review")
        self.assertEqual(self.origin("thiết bị y tế, germany")["origin_status"], "needs_review")

    def test_o3_territory_with_parenthesized_china(self):
        for raw, standard in (
            ("TaiDoc Technology Corporation;Đài Loan (Trung Quốc)", "đài loan"),  # Silver thật
            ("TaiDoc Technology Corporation / Đài Loan (Trung Quốc)", "đài loan"),
            ("Hồng Kông (Trung Quốc)", "hồng kông"),
        ):
            with self.subTest(raw=raw):
                result = self.origin(raw)
                self.assertEqual((result["origin_status"], result["origin_standard"], result["origin_rule"]),
                                 ("extracted_single", standard, "origin_territory_paren_v1"))

    def test_o3_does_not_apply_to_other_orders_or_extra_countries(self):
        for raw in ("Trung Quốc (Đài Loan)", "Đài Loan, Trung Quốc, Mỹ", "Đức (Trung Quốc)"):
            with self.subTest(raw=raw):
                self.assertEqual(self.origin(raw)["origin_status"], "multiple_candidates")

    def test_o4_aliases_and_monaco_not_added(self):
        for raw, standard in (("CH SEC", "séc"), ("Greece", "hy lạp"), ("GREECE", "hy lạp")):
            result = self.origin(raw)
            self.assertEqual((result["origin_status"], result["origin_standard"]), ("mapped", standard))
        self.assertEqual(self.origin("Monaco")["origin_status"], "unmapped")

    def test_origin_config_requires_new_keys(self):
        config = json.loads(origins.RULES_PATH.read_bytes().decode("utf-8-sig"))
        bad = copy.deepcopy(config)
        bad["candidate_rules"]["territory_rules"] = [{"main": "không có nước này", "other": "trung quốc"}]
        original = origins.RULES_PATH
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "origin_rules.json"
            path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            origins.RULES_PATH = path
            try:
                with self.assertRaises(ValueError):
                    origins.load_rules()
            finally:
                origins.RULES_PATH = original
                reload_all()


class ReferencePhraseTests(SilverCase):
    def test_manufacturer_reference_sentence_is_needs_review_without_key(self):
        for value in ("Tham chiếu bảng chào giá", "Chi tiết tại bảng phạm vi cung cấp",
                      "Đính kèm files theo HSDT", "Hàng thông dụng mua tại Việt Nam", "Theo E-HSDT"):
            with self.subTest(value=value):
                result = identity.normalize_identity_fields(value, "M1")
                self.assertEqual(result["manufacturer_status"], "needs_review")
                self.assertEqual(result["manufacturer_rule"], "manufacturer_reference_v1")
                self.assertIsNone(result["manufacturer_key"])

    def test_model_reference_sentence_is_placeholder(self):
        for value in ("Chi tiết tại bảng phạm vi cung cấp", "Tham chiếu bảng chào giá", "Chi tiết theo E-HSDT"):
            with self.subTest(value=value):
                result = identity.normalize_identity_fields(MFR, value)
                self.assertEqual(result["model_status"], "placeholder")
                self.assertEqual(result["model_rule"], "model_reference_v1")
        record = self.row(manufacturer="Tham chiếu bảng chào giá", model="Chi tiết tại bảng phạm vi cung cấp")
        self.assertEqual(record["identity_tier"], "unidentified")
        self.assertIsNone(record["comparison_key"])
        self.assertEqual(record["model"], "Chi tiết tại bảng phạm vi cung cấp")  # giá trị gốc giữ nguyên

    def test_reference_manufacturer_with_real_model_is_pending(self):
        record = self.row(manufacturer="Tham chiếu bảng chào giá", model="WL3 Cleaning Solution")  # Silver thật
        self.assertEqual(record["manufacturer_status"], "needs_review")
        self.assertEqual(record["identity_tier"], "pending")
        self.assertIsNone(record["comparison_key"])

    def test_phrase_mua_tai_only_counts_when_it_is_the_main_part(self):
        # Pha 2 (24/11): "mua tại" quay lại với cờ chi_khi_chiem_phan_chinh. Tên hãng thật kèm "Mua tại Việt Nam" (Silver thật) vẫn là tên hãng.
        for value in ("Hilbro-Pakistan / Mua tại Việt Nam", "Harris/ Mua tại Việt Nam", "Micare (Mua tại Việt Nam)",
                      "Hãng sản xuất: Omron Xuất xứ: Việt Nam Mua tại Việt Nam"):
            with self.subTest(value=value):
                result = identity.normalize_identity_fields(value, "M1")
                self.assertEqual(result["manufacturer_status"], "accepted")
        for value in ("Mua tại Việt Nam", "mua tại việt nam", "Hàng thông dụng mua tại Việt Nam"):
            with self.subTest(value=value):
                result = identity.normalize_identity_fields(value, "M1")
                self.assertEqual(result["manufacturer_status"], "needs_review")
                self.assertIsNone(result["manufacturer_key"])
        self.assertEqual(identity.normalize_identity_fields(MFR, "Mua tại Việt Nam")["model_status"], "placeholder")
        self.assertIn("mua tại", [p for p, _ in identity.IDENTITY_RULES["reference_patterns"]])
        self.assertEqual(identity.IDENTITY_RULES["reference_main_only"], {"mua tại"})              # 8 cụm cũ giữ hành vi cũ: có mặt là bắt

    def test_ordinary_values_unaffected(self):
        result = identity.normalize_identity_fields("Công ty cổ phần nhựa y tế Việt Nam", "KR")
        self.assertEqual((result["manufacturer_key"], result["manufacturer_status"], result["model_status"]),
                         ("nhựa y tế việt nam", "accepted", "present"))


if __name__ == "__main__":
    unittest.main()
