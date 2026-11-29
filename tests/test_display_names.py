"""Kiểm tra src/display_names.py: tên hiển thị sản phẩm (làm sạch, đếm không phân biệt hoa thường) và tên hiển thị hãng.
Chạy: PYTHONPATH=src python -m unittest tests.test_display_names -v"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from display_names import (SPEC_LABEL, clean_manufacturer_raw, clean_product_name, common_tokens, identifying_tokens, load_manufacturer_overrides, main_words,  # noqa: E402
                           manufacturer_display_name, pick_display_name, product_display_names, share_main_word, shorten_manufacturer_name)


class ProductNameTests(unittest.TestCase):
    def test_joins_short_wrapped_title_but_not_lists(self):
        self.assertEqual(clean_product_name("Hóa chất xét nghiệm\r\nđịnh lượng Glucose"), "Hóa chất xét nghiệm định lượng Glucose")
        long = "1. CytoPath Vial fixative GYN 1X25 pcs (Mã: CP103)\r\n2. CytoPath Filters Gyn 100 pcs (Mã: CP102)"
        self.assertEqual(clean_product_name(long), "CytoPath Vial fixative GYN 1X25 pcs (Mã: CP103)")    # danh sách đánh số: chỉ dòng đầu

    def test_strips_bullets_numbering_and_invisible_chars(self):
        self.assertEqual(clean_product_name("- Bơm tiêm 5ml"), "Bơm tiêm 5ml")
        self.assertEqual(clean_product_name("\ufeff'Bơm tiêm   5ml "), "Bơm tiêm 5ml")
        self.assertEqual(clean_product_name("(12) Kim luồn 24G"), "Kim luồn 24G")
        self.assertEqual(clean_product_name("3. Kim luồn 24G"), "Kim luồn 24G")

    def test_keeps_chemical_names_starting_with_digits(self):
        self.assertEqual(clean_product_name("1-butanol 99%"), "1-butanol 99%")
        self.assertEqual(clean_product_name("2-Aminoethyldiphenyl borate"), "2-Aminoethyldiphenyl borate")
        self.assertEqual(clean_product_name("0,45% Natri clorid"), "0,45% Natri clorid")
        self.assertEqual(clean_product_name("1,10-phenanthroline"), "1,10-phenanthroline")

    def test_drops_leading_catalogue_code_equal_to_model(self):
        self.assertEqual(clean_product_name("B57801 Ống PCR 0.1ml", "B57801"), "Ống PCR 0.1ml")
        self.assertEqual(clean_product_name("B57801 Ống PCR 0.1ml", "XYZ"), "B57801 Ống PCR 0.1ml")        # không trùng model: giữ
        self.assertEqual(clean_product_name("Borate buffer", "borate"), "Borate buffer")                  # từ thường, không phải mã

    def test_empty_input(self):
        self.assertEqual(clean_product_name(None), "")
        self.assertEqual(clean_product_name("  \r\n "), "")

    def test_pick_is_case_insensitive_then_most_common_variant_then_alphabetical(self):
        counts = {"Nước cất": 3, "NƯỚC CẤT": 2, "nước cất": 1, "Cồn 70": 4}
        self.assertEqual(pick_display_name(counts), "Nước cất")      # 6 dòng không phân biệt hoa thường > 4; biến thể gốc phổ biến nhất
        self.assertEqual(pick_display_name({"b": 1, "a": 1}), "a")    # hòa: thứ tự chữ
        self.assertEqual(pick_display_name({"Nước cất": 2, "NƯỚC CẤT": 2}), "NƯỚC CẤT")   # hòa cả nhóm lẫn biến thể: thứ tự chữ (chữ hoa trước)
        self.assertIsNone(pick_display_name({}))
        self.assertIsNone(pick_display_name({"": 3}))

    def test_product_display_names_stream(self):
        rows = [("k1", "Bơm tiêm 5ml", None, 3), ("k1", "BƠM TIÊM 5ML", None, 2), ("k1", "Bơm tiêm 10ml", None, 4),
                ("k2", "- Kim luồn 24G", "m", 1)]
        got = {k: (n, old) for k, n, old in product_display_names(rows)}
        self.assertEqual(got["k1"], ("Bơm tiêm 5ml", "Bơm tiêm 10ml"))     # hiển thị: gộp hoa/thường (5 dòng > 4); tên cũ (ten_thiet_bi): chuỗi gốc nhiều nhất (4)
        self.assertEqual(got["k2"], ("Kim luồn 24G", "- Kim luồn 24G"))

    def test_main_words_comparison_flags_meaning_change(self):
        self.assertTrue(share_main_word("Chất hiệu chuẩn HDL", "Chất hiệu chuẩn HDL/LDL"))
        self.assertFalse(share_main_word("Chất hiệu chuẩn HDL/LDL cholesterol", "Apolipoprotein"))
        self.assertIn("cholesterol", main_words("Hóa chất Cholesterol"))
        self.assertNotIn("hoa", main_words("Hóa chất Cholesterol"))


class ManufacturerNameTests(unittest.TestCase):
    def test_clean_raw_cuts_country_suffix_and_legal_form(self):
        self.assertEqual(clean_manufacturer_raw("Roche Diagnostics GmbH / Đức"), "Roche Diagnostics")
        self.assertIsNone(clean_manufacturer_raw("Hãng: Abbott"))                      # nhãn, không phải tên
        self.assertIsNone(clean_manufacturer_raw("1. Abbott 2. Roche"))               # danh sách

    def test_shorten(self):
        self.assertEqual(shorten_manufacturer_name("Beckman Coulter, Inc., Mỹ"), "Beckman Coulter")
        self.assertEqual(shorten_manufacturer_name("Công ty cổ phần Nhựa y tế Việt Nam"), "Nhựa y tế Việt Nam")

    def test_override_wins_then_auto_then_raw(self):
        counts = {"Roche Diagnostics GmbH / Đức": 5, "Roche": 1}
        self.assertEqual(manufacturer_display_name(counts, "roche diagnostic", {"roche diagnostic": "Roche (tay)"}), "Roche (tay)")
        self.assertEqual(manufacturer_display_name(counts, "roche diagnostic", {}), "Roche Diagnostics")
        self.assertEqual(manufacturer_display_name({"Hãng: X": 2}, "x", {}), "Hãng: X")        # không làm sạch được: cách ghi gốc
        self.assertEqual(manufacturer_display_name({}, "khoa", {}), "khoa")

    def test_bare_place_names_are_skipped(self):
        counts = {"Hà Nội": 10, "Công ty Vinmed": 3}
        self.assertEqual(manufacturer_display_name(counts, "vinmed", {}, is_bare=lambda t: t == "Hà Nội"), "Vinmed")

    def test_overrides_file_loads_and_covers_known_cases(self):
        ov = load_manufacturer_overrides(ROOT / "config" / "manufacturer_display_overrides.csv")
        self.assertGreaterEqual(len(ov), 150)
        self.assertEqual(ov["roche diagnostic"], "Roche Diagnostics")
        self.assertEqual(ov["3m"], "3M")



class DisplayNameV3Tests(unittest.TestCase):
    def test_spec_sentence_is_not_preferred_when_another_candidate_exists(self):
        self.assertTrue(SPEC_LABEL.match("Chất liệu: Cao su phủ silicon, tiệt trùng"))
        self.assertTrue(SPEC_LABEL.match("Thành phần chính: Natri clorid"))
        self.assertFalse(SPEC_LABEL.match("Hóa chất xét nghiệm Glucose"))
        self.assertFalse(SPEC_LABEL.match("Dung dịch sát khuẩn tay (thành phần: cồn 70%)"))   # nhãn nằm sau 30 ký tự đầu
        counts = {"Chất liệu: Cao su phủ silicon. Các số 12 đến 22": 5, "Sonde Foley": 3}
        self.assertEqual(pick_display_name(counts), "Sonde Foley")
        self.assertEqual(pick_display_name({"Chất liệu: Cao su": 5}), "Chất liệu: Cao su")      # chỉ còn một ứng viên: giữ

    def test_generic_label_loses_to_an_informative_candidate(self):
        names = ["Máy chính"] * 400 + ["Máy %d" % i for i in range(300)] + ["Máy Laser phẫu thuật %d" % i for i in range(300)] + ["Thiết bị chính %d" % i for i in range(300)]
        common = common_tokens(names)
        self.assertIn("máy", common[0])
        self.assertIn("chính", common[0])
        self.assertEqual(pick_display_name({"Máy chính": 5, "Máy Laser phẫu thuật": 3}, common), "Máy Laser phẫu thuật")
        self.assertEqual(pick_display_name({"Máy chính": 5}, common), "Máy chính")               # không có ứng viên khác
        self.assertEqual(pick_display_name({"Máy chính": 5, "Máy Laser phẫu thuật": 3}), "Máy chính")   # không có tập từ chung: hành vi v2

    def test_identifying_tokens_and_old_name_preference(self):
        self.assertEqual(identifying_tokens("Hóa chất định lượng HbA1c trên máy sinh hóa G6PD NaOH 10ml 20x25cm CRP"), {"hba1c", "g6pd", "naoh", "crp"})
        counts = {"Hóa chất xét nghiệm chẩn đoán bệnh lý đái tháo đường": 6, "Hóa chất định lượng HbA1c trên máy sinh hóa": 4}
        self.assertEqual(pick_display_name(counts), "Hóa chất xét nghiệm chẩn đoán bệnh lý đái tháo đường")
        self.assertEqual(pick_display_name(counts, None, "Hóa chất định lượng HbA1c trên máy sinh hóa"), "Hóa chất định lượng HbA1c trên máy sinh hóa")
        self.assertEqual(pick_display_name(counts, None, "Hóa chất xét nghiệm"), "Hóa chất xét nghiệm chẩn đoán bệnh lý đái tháo đường")   # tên cũ không có token định danh

    def test_product_display_names_uses_corpus_wide_common_tokens(self):
        rows = [("k1", "Máy chính", None, 5), ("k1", "Máy Laser phẫu thuật", None, 3)]
        rows += [(f"x{i}", f"Máy chính {i}" if i % 2 else f"Máy bơm {i}", None, 1) for i in range(1200)]
        got = {k: n for k, n, _ in product_display_names(sorted(rows))}
        self.assertEqual(got["k1"], "Máy Laser phẫu thuật")


if __name__ == "__main__":
    unittest.main()
