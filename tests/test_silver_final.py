"""Kiểm tra đợt áp cuối Silver (31/10): sửa lỗi từ soát tay (1a-1e), model_loose, giá quy đổi đơn vị gốc, nhóm hàng 2 cấp.

Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_silver_final -v
Giá trị lấy từ Silver thật (reports/accuracy_sample_v1, reports/key_strictness, reports/silver_final); dòng Bronze bao quanh
là dữ liệu TỰ TẠO (cấu trúc Bronze) trừ khi ghi chú khác.
"""

import csv
import sys
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import equipments_silver as silver
from equipment_normalization import identity, origins, product_groups, units
from test_silver_identity import bronze_row

MFR = "Bio-Rad Laboratories Inc."


def reload_all():
    units.load_rules()
    origins.load_rules()
    identity.load_rules()
    product_groups.load_rules()
    silver.cached_unit_fields.cache_clear()
    silver.cached_origin_fields.cache_clear()
    silver.cached_identity_fields.cache_clear()
    identity.manufacturer_key.cache_clear()
    identity.model_status.cache_clear()


def transform(manufacturer=MFR, model="ABC-123", unit="hộp", **overrides):
    row = bronze_row(manufacturer, model, unit)
    row.update(overrides)
    record, _ = silver.transform_equipment(row, "bronze.jsonl", 1)
    return record


class FinalBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reload_all()


class CleanTextTests(FinalBase):
    def test_1a_bom_and_zero_width_removed(self):
        # Thật: model "gptgloves" của hãng công nghệ y tế i med có BOM đầu chuỗi (reports/key_strictness, mục 3).
        self.assertEqual(silver.clean_text_preserve("\ufeffgptgloves"), "gptgloves")
        self.assertEqual(silver.clean_text("\ufeffGPT\u200bGloves\u200c\u200d"), "gptgloves")
        record = transform(model="\ufeffgptgloves")
        self.assertEqual(record["model"], "gptgloves")
        self.assertEqual(record["model_raw"], "\ufeffgptgloves")  # giá trị gốc giữ nguyên
        self.assertEqual(record["comparison_key"], transform(model="gptgloves")["comparison_key"])


class ManufacturerFixTests(FinalBase):
    def key(self, value):
        return identity.manufacturer_key(silver.clean_text(value))["manufacturer_key"]

    def test_1b_turkish_dotted_capital_i(self):
        full = "IVF PRIME SAĞLIK ÜRÜNLERİ SANAYİ VE TİCARET ANONİM ŞİRKETİ"  # mẫu #130
        key = self.key(full)
        self.assertNotIn("\u0307", key)
        self.assertEqual(key, self.key(full.replace("İ", "I")))
        # Báo cáo: KHÔNG trùng với "IVF Prime Sağlık Ürünleri San ve Tic AŞ" (viết tắt san/tic/aş, ı khác i).
        self.assertNotEqual(key, self.key("IVF Prime Sağlık Ürünleri San ve Tic AŞ"))

    def test_1c_leading_labels_removed(self):
        for raw, expected in (
            ("Hãng sản xuất: Roche Diagnostics GmbH, Germany Chủ sở hữu: Roche Diagnostics GmbH, Germany", "roche diagnostic"),
            ("Cơ sở- Hãng sản xuất: Ventana Medical Systems, Inc., USA Chủ sở hữu: Ventana Medical Systems, Inc., USA", "ventana medical system"),
            ("Hãng sản xuất (máy chính): BTL Industries JSC", "btl industries"),
            ("Hãng sản xuất máy chính: Karl Storz Imaging Inc.", "karl storz imaging"),
            ("Hãng sản xuất/ Cơ sở sản xuất: Amnotec International Medical GmbH", "amnotec international medical"),
            ("Hãng sản xuất: Công ty TNHH Vietnew99", "vietnew99"),
            ("Roche Diagnostics GmbH, Germany (Chủ sở hữu: Roche Diagnostics GmbH, Germany)", "roche diagnostic"),
            ("Hãng sx: Rayco(Xiamen)", self.key("Rayco(Xiamen)")),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(self.key(raw), expected)

    def test_1c_label_without_separator_or_owner_first_is_kept(self):
        # Không có ":" hoặc "/" sau nhãn -> có thể là tên công ty, giữ nguyên (không bắt nhầm).
        self.assertTrue(self.key("Hãng sản xuất thiết bị y tế ABC").startswith("hãng sản xuất"))
        # Bắt đầu bằng "chủ sở hữu" -> không có phần trước để lấy, giữ nguyên.
        self.assertIn("chủ sở hữu", self.key("Chủ sở hữu: Carestream Health / Mỹ"))

    def test_1d_poly_medicure_alias(self):
        self.assertEqual(self.key("Poly Medicure Limidted"), "poly medicure")
        self.assertEqual(self.key("Poly Medicure Limited"), "poly medicure")


class OriginSlashTests(FinalBase):
    def test_1e_label_followed_by_slash_other_country_is_multiple(self):
        for raw in ("Xuất xứ: Vương quốc Anh/Mỹ", "Mã hàng: S410RL-HO\nHãng sx: Viqua – Canada\nXuất xứ: Canada/Mỹ",
                    "Xuất xứ: Đức / Ba Lan / Malaysia / Trung Quốc"):
            with self.subTest(raw=raw):
                result = origins.normalize_origin(raw)
                self.assertEqual(result["origin_status"], "multiple_candidates")
                self.assertIsNone(result["origin_standard"])

    def test_1e_single_country_label_still_assigned(self):
        self.assertEqual(origins.normalize_origin("Xuất xứ: Vương quốc Anh")["origin_standard"], "vương quốc anh")
        for raw, country in (("- Hãng sản xuất: SpinReact S.A.U\n- Nước sản xuất: Tây Ban Nha", "tây ban nha"),
                             ("Hãng sản xuất: DynaFlex\nNước sản xuất: USA", "mỹ")):
            result = origins.normalize_origin(raw)
            self.assertEqual((result["origin_status"], result["origin_standard"]), ("extracted_single", country))
        self.assertEqual(origins.normalize_origin("Xuất xứ: Mỹ/Mỹ")["origin_standard"], "mỹ")


class ModelLooseTests(FinalBase):
    def test_model_loose_merges_punctuation_variants(self):
        # Thật (reports/key_strictness 3b): cf579595 / cf-579-595 (Sysmex), 284001 / 284 001.
        self.assertEqual(identity.model_status("CF-579-595")["model_loose"], "cf579595")
        self.assertEqual(identity.model_status("284 001")["model_loose"], "284001")
        a = transform(model="CF579595")
        b = transform(model="cf-579-595")
        self.assertEqual(a["comparison_key"], b["comparison_key"])
        self.assertEqual(a["comparison_key"], "bio rad laboratories|cf579595|hộp")
        # model gốc và model_match_key giữ nguyên dấu câu
        self.assertEqual(b["model"], "cf-579-595")
        self.assertEqual(b["model_match_key"], "cf-579-595")
        self.assertNotEqual(a["model_match_key"], b["model_match_key"])

    def test_model_loose_keeps_vietnamese_letters_and_empty_is_not_identified(self):
        self.assertEqual(identity.model_status("Ký hiệu-Ơ/1")["model_loose"], "kýhiệuơ1")
        record = transform(model="///")
        self.assertIsNone(record["model_loose"])
        self.assertEqual(record["identity_tier"], "unidentified")
        self.assertIsNone(record["comparison_key"])


class BaseUnitTests(FinalBase):
    def test_package_parsed_uses_content_unit_and_amount(self):
        record = transform(unit="Hộp/96 test", donGia="68250")
        self.assertEqual((record["unit_status"], record["base_unit"], record["base_factor"]), ("package_parsed", "test", 96))
        self.assertEqual(record["price_per_base_unit"], Decimal("710.9375"))
        self.assertFalse(record["price_per_base_unit_rounded"])
        self.assertEqual(record["unit_price"], Decimal("68250"))              # donGia không đổi
        self.assertEqual(record["unit_compare"], "hộp 96 test")             # unit_compare không đổi
        self.assertEqual(record["comparison_key"], "bio rad laboratories|abc123|hộp 96 test")

    def test_liter_and_kg_convert_to_ml_and_g(self):
        record = transform(unit="Lít", donGia="2000")
        self.assertEqual((record["base_unit"], record["base_factor"], record["price_per_base_unit"]), ("ml", 1000, Decimal("2")))
        record = transform(unit="Kg", donGia="5000")
        self.assertEqual((record["base_unit"], record["base_factor"], record["price_per_base_unit"]), ("g", 1000, Decimal("5")))
        record = transform(unit="chai/4L", donGia="400000")       # đơn vị thật: chai 4 lít
        self.assertEqual((record["package_content_unit"], record["base_unit"], record["base_factor"]), ("lít", "ml", 4000))
        self.assertEqual(record["price_per_base_unit"], Decimal("100"))

    def test_single_unit_factor_one(self):
        record = transform(unit="Cái", donGia="12345")
        self.assertEqual((record["base_unit"], record["base_factor"], record["price_per_base_unit"]), ("cái", 1, Decimal("12345")))

    def test_null_when_missing_price_or_unit_not_standardized(self):
        record = transform(unit="Hộp/96 test", donGia=None)
        self.assertEqual(record["base_unit"], "test")
        self.assertIsNone(record["price_per_base_unit"])
        record = transform(unit="xyzabc-không-có", donGia="100")
        self.assertIsNone(record["base_unit"])
        self.assertIsNone(record["base_factor"])
        self.assertIsNone(record["price_per_base_unit"])
        record = transform(unit="Cái", donGia="0")
        self.assertIsNone(record["price_per_base_unit"])

    def test_rounding_is_explicit_and_flagged(self):
        price, rounded = silver.compute_price_per_base_unit(Decimal("100"), 3)
        self.assertEqual(price, Decimal("33.333333333333333"))
        self.assertTrue(rounded)
        price, rounded = silver.compute_price_per_base_unit(Decimal("10"), 96)
        self.assertEqual(price, Decimal("0.104166666666667"))
        self.assertTrue(rounded)

    def test_base_unit_function_direct(self):
        self.assertEqual(units.base_unit_fields("hộp", "package_parsed", 96, "test"), {"base_unit": "test", "base_factor": 96})
        self.assertEqual(units.base_unit_fields("lít", "accepted", None, None), {"base_unit": "ml", "base_factor": 1000})
        self.assertEqual(units.base_unit_fields("chai", "package_parsed", 2, "lít"), {"base_unit": "ml", "base_factor": 2000})
        self.assertEqual(units.base_unit_fields("cái", "auto_corrected", None, None), {"base_unit": None, "base_factor": None})


class ProductGroupTests(FinalBase):
    def group(self, name, hs=None):
        record = transform(tenThietBi=name, maHs=hs)
        return record["product_group_l1"], record["product_group_l2"], record["product_group_source"]

    def test_reference_and_config(self):
        path = ROOT / "config" / "reference" / "bhyt_phu_luc_01.csv"
        with path.open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 351)
        self.assertEqual(len([r for r in rows if r["stt"]]), 337)
        self.assertEqual(Counter(r["nhom"] for r in rows)["N07"], 121)
        rules = product_groups.PRODUCT_GROUP_RULES
        self.assertEqual({g["l2"] for g in rules["groups"].values() if g["l1"] == "Vật tư y tế"}, {f"N0{i}" for i in range(1, 10)})
        self.assertNotIn(("dung", "dịch", "tẩy", "rửa", "dụng", "cụ"), rules["phrases"])

    def test_4_surgical_thread_n05_by_keyword(self):
        self.assertEqual(self.group("Chỉ phẫu thuật không tiêu tổng hợp đơn sợi nylon 3/0"), ("Vật tư y tế", "N05", "keyword"))

    def test_4_locking_plate_hs9021_is_n07_not_n06(self):
        self.assertEqual(self.group("Nẹp khóa đầu dưới xương quay", "9021.10.00"), ("Vật tư y tế", "N07", "hs"))
        self.assertEqual(self.group("Vít xương cứng 3.5mm", "9021"), ("Vật tư y tế", "N07", "hs"))
        self.assertEqual(self.group("Khớp háng toàn phần không xi măng", "90213100"), ("Vật tư y tế", "N06", "hs"))
        self.assertEqual(self.group("Thủy tinh thể nhân tạo đơn tiêu", "9021"), ("Vật tư y tế", "N06", "hs"))

    def test_4_cotton_hs3005_is_n01(self):
        self.assertEqual(self.group("Bông y tế thấm nước", "3005"), ("Vật tư y tế", "N01", "hs"))
        self.assertEqual(self.group("Gạc phẫu thuật 10cm x 10cm", "3005"), ("Vật tư y tế", "N02", "hs"))

    def test_4_hand_sanitizer_hs3808_is_n01_other_3808_is_cleaning(self):
        self.assertEqual(self.group("Dung dịch sát khuẩn tay nhanh", "3808"), ("Vật tư y tế", "N01", "hs"))
        self.assertEqual(self.group("Dung dịch rửa vết thương", "3808.94.90"), ("Vật tư y tế", "N01", "hs"))
        self.assertEqual(self.group("Dung dịch sát khuẩn bề mặt", "3808"),
                         ("Vật tư, vật phẩm khác", "Dung dịch rửa máy, khử khuẩn dụng cụ", "hs"))

    def test_4_thermometer_is_device_by_start_keyword(self):
        self.assertEqual(self.group("Nhiệt kế thủy ngân"), ("Máy, thiết bị y tế", "Máy, thiết bị y tế", "keyword"))
        self.assertEqual(self.group("Máy xét nghiệm sinh hóa tự động"), ("Máy, thiết bị y tế", "Máy, thiết bị y tế", "keyword"))

    def test_4_other_decisions(self):
        self.assertEqual(self.group("Hóa chất xét nghiệm glucose", "3822"), ("Hóa chất, sinh phẩm xét nghiệm",) * 2 + ("hs",))
        self.assertEqual(self.group("Kim luồn tĩnh mạch ngoại vi"), ("Vật tư y tế", "N03", "keyword"))
        self.assertEqual(self.group("Gel siêu âm"), ("Vật tư, vật phẩm khác", "Khác", "keyword"))
        self.assertEqual(self.group("Bộ dụng cụ phẫu thuật"), ("Vật tư, vật phẩm khác", "Dụng cụ phẫu thuật, thủ thuật", "keyword"))
        self.assertEqual(self.group("Khí oxy y tế"), ("Vật tư, vật phẩm khác", "Khí y tế", "keyword"))
        self.assertEqual(self.group("Cồn 70 độ"), ("Vật tư y tế", "N01", "keyword"))
        self.assertEqual(self.group("Bóng đèn hồng ngoại", "8539"), ("Vật tư y tế", "N09", "hs"))
        self.assertEqual(self.group("Điện cực ECG", "8545"), ("Vật tư, vật phẩm khác", "Linh kiện, phụ kiện máy", "hs"))

    def test_dung_dich_pha_loang_needs_laboratory_context(self):
        self.assertEqual(self.group("Dung dịch pha loãng dùng cho máy xét nghiệm huyết học")[1], "Hóa chất, sinh phẩm xét nghiệm")
        self.assertEqual(self.group("Dung dịch pha loãng")[1], "Chưa phân loại")

    def test_3926_only_when_name_matches_laboratory_keyword(self):
        self.assertEqual(self.group("Ống nghiệm nhựa 5ml", "3926"), ("Vật tư, vật phẩm khác", "Vật tư phòng xét nghiệm", "hs"))
        l1, l2, source = self.group("Túi đựng nước tiểu", "3926")
        self.assertEqual((l2, source), ("N03", "keyword"))

    def test_ambiguous_or_garbage_hs_falls_back_to_keyword_then_unclassified(self):
        self.assertEqual(self.group("Chỉ khâu tan", "9018"), ("Vật tư y tế", "N05", "keyword"))
        self.assertEqual(self.group("Chỉ khâu tan", "Vật tư y tế"), ("Vật tư y tế", "N05", "keyword"))
        self.assertEqual(self.group("Mặt hàng lạ không có từ khóa", "xyz"), ("Vật tư, vật phẩm khác", "Chưa phân loại", "unclassified"))

    def test_tone_mark_position_is_unified(self):
        self.assertEqual(self.group("Hoá chất định lượng")[:2], ("Hóa chất, sinh phẩm xét nghiệm",) * 2)

    def test_key_majority_threshold_and_min_rows(self):
        a, b = "Vật tư y tế / N05", "Vật tư y tế / N03"
        result = product_groups.key_majority({"k1": Counter({a: 3, b: 2}), "k2": Counter({a: 1}), "k3": Counter({a: 2, b: 2}),
                                              "k4": Counter({a: 1, b: 1}), "k5": Counter({a: 5, b: 1})})
        self.assertEqual(result, {"k1": a, "k5": a})                # 3/5 = 60% đạt; k2 chỉ 1 dòng; k3/k4 hòa
        self.assertEqual(product_groups.key_majority({"k": Counter({a: 2, b: 1})}), {"k": a})   # 66% >= 60%, 3 dòng >= 2

    def test_schema_has_new_columns(self):
        for name in ("model_loose", "base_unit", "base_factor", "price_per_base_unit", "product_group_l1", "product_group_l2", "product_group_source"):
            self.assertIn(name, silver.SCHEMA.names)


if __name__ == "__main__":
    unittest.main()
