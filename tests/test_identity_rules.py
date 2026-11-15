"""Kiểm tra bước 1 định danh: manufacturer_key và model_status.

Ví dụ đánh dấu "dữ liệu thật" lấy từ bối cảnh đo trên Silver/Bronze hiện có;
ví dụ đánh dấu "tự tạo" chỉ dùng để minh họa cấu trúc xử lý.
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from equipment_normalization import identity


class IdentityRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        identity.load_rules()
        identity.manufacturer_key.cache_clear()
        identity.model_status.cache_clear()

    def test_manufacturer_real_bio_rad_strips_english_suffix(self):
        # Dữ liệu thật (Bronze): hangSanXuat "Bio-Rad Laboratories Inc."
        result = identity.manufacturer_key("Bio-Rad Laboratories Inc.")
        self.assertEqual(result["manufacturer_key"], "bio rad laboratories")
        self.assertEqual(result["manufacturer_status"], "accepted")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_key_v1")

    def test_manufacturer_synthetic_vietnamese_prefix_tokens(self):
        # Tự tạo: tiền tố pháp nhân kiểu Việt Nam bị cắt ở đầu, giữ dấu tiếng Việt.
        result = identity.manufacturer_key("Công ty TNHH Y tế Minh Phát")
        self.assertEqual(result["manufacturer_key"], "y tế minh phát")
        self.assertEqual(result["manufacturer_status"], "accepted")

    def test_manufacturer_real_vietnamese_abbreviation_tokens(self):
        # Dữ liệu thật (bối cảnh người dùng): "công ty cp nhựa y tế việt nam".
        # Token viết tắt 'cty', 'cp' được cắt ở đầu; "việt nam" nằm TRONG tên
        # công ty, trước nó không có dấu phân cách nên KHÔNG bị cắt (phương án B).
        result = identity.manufacturer_key("công ty cp nhựa y tế việt nam")
        self.assertEqual(result["manufacturer_key"], "nhựa y tế việt nam")
        self.assertIsNone(result["manufacturer_country_cut"])
        self.assertEqual(result["manufacturer_rule"], "manufacturer_key_v1")

    def test_manufacturer_synthetic_phrase_with_punctuation(self):
        # Tự tạo (tên thật làm nền): cụm 'S.A.' có dấu câu bị bỏ như một cụm.
        result = identity.manufacturer_key("Roche Diagnostics S.A.")
        self.assertEqual(result["manufacturer_key"], "roche diagnostic")
        self.assertEqual(result["manufacturer_status"], "accepted")

    def test_manufacturer_real_english_country_suffix_cut(self):
        # Dữ liệu thật: "roche diagnostics gmbh, germany" — từ điển origins đã có 'germany'.
        result = identity.manufacturer_key("Roche Diagnostics GmbH, Germany")
        self.assertEqual(result["manufacturer_key"], "roche diagnostic")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_country_strip_v1")
        self.assertEqual(result["manufacturer_country_cut"], "germany")

    def test_manufacturer_synthetic_co_diagnostics_keeps_co(self):
        # Tự tạo: 'co' chỉ được cắt ở CUỐI; trong tên hợp nhất phải giữ nguyên.
        result = identity.manufacturer_key("Co-Diagnostics")
        self.assertEqual(result["manufacturer_key"], "co diagnostic")
        result2 = identity.manufacturer_key("Co-Diagnostics Inc.")
        self.assertEqual(result2["manufacturer_key"], "co diagnostic")

    def test_manufacturer_v15_separated_latin_forms_joined_and_cut(self):
        # v1.5 quy tắc 1a: pháp nhân Latin viết rời -> dạng liền, chỉ các mục đã biết.
        cases = [
            ("biolabo s a s", "biolabo"),
            ("biolabo sas", "biolabo"),
            ("erba lachema s r o", "erba lachema"),
            ("erba lachema sro", "erba lachema"),
            ("sentinel ch s p a", "sentinel ch"),
            ("sentinel ch spa", "sentinel ch"),
            ("abc medical s a u", "abc medical"),
            ("abc medics spzoo", "abc medics"),
            ("medics sp z o o", "medics"),
            ("medics sp zo o", "medics"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = identity.manufacturer_key(value)
                self.assertEqual(result["manufacturer_key"], expected, msg=value)
                self.assertEqual(result["manufacturer_status"], "accepted", msg=value)

    def test_manufacturer_v15_real_separated_form_exposed_after_country_cut(self):
        # Dữ liệu thật (Silver): pháp nhân Latin viết rời đứng TRƯỚC tên nước. Sau
        # khi cắt nước mới lộ dạng rời -> ghép -> phải cắt tiếp (lỗi cũ: còn 'sro').
        cases = [
            ("erba lachema s.r.o - ch séc", "erba lachema"),
            ("erba lachema s.r.o / ch séc", "erba lachema"),
            ("immunotech s.a.s, pháp", "immunotech"),
            ("diasorin italia s.p.a., ý", "diasorin italia"),
            ("medicon hellas s.a/ hy lạp", "medicon hellas"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = identity.manufacturer_key(value)
                self.assertEqual(result["manufacturer_key"], expected, msg=value)
                self.assertEqual(result["manufacturer_status"], "accepted", msg=value)
                self.assertIsNotNone(result["manufacturer_country_cut"], msg=value)

    def test_manufacturer_v15_separated_form_between_words_not_joined(self):
        # Ví dụ thật cần giữ: "s a" nằm giữa tên riêng không ghép thành "sa".
        result = identity.manufacturer_key(
            "egyptian company for biotechnology s a e spectrum diagnostics"
        )
        self.assertEqual(
            result["manufacturer_key"],
            "egyptian company for biotechnology s a e spectrum diagnostic",
        )

    def test_manufacturer_v15_vietnamese_new_phrases_both_ends(self):
        # v1.5 quy tắc 1b: cụm pháp nhân tiếng Việt mới, cắt ở đầu hoặc cuối.
        cases = [
            # Chọn giá trị KHÔNG nằm trong cụm alias để test quy tắc cắt, không test alias.
            ("mtv dược phẩm opc bình dương", "dược phẩm opc bình dương"),
            ("dược phẩm dhg mtv", "dược phẩm dhg"),
            ("một thành viên an phúc gia lai", "an phúc gia lai"),
            # "y tế danameco" -> "danameco" là alias duyệt 12/11 (cùng công ty, bỏ cụm ngành); phần cắt pháp nhân vẫn đúng.
            ("tổng công ty cổ phần y tế danameco", "danameco"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = identity.manufacturer_key(value)
                self.assertEqual(result["manufacturer_key"], expected, msg=value)

    def test_manufacturer_v15_cluster_alias_applied_after_strip(self):
        # Alias Union-Find (config thật): sau khi cắt mtv, 'gia hưng vina' -> đích cụm.
        result = identity.manufacturer_key("mtv gia hưng vina")
        self.assertEqual(result["manufacturer_key"], "gia hưng vi na")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_alias_v1")

    def test_manufacturer_v15_singular_common_words(self):
        # v1.5 quy tắc 1c: số ít chỉ cho danh sách từ chung trong identity_rules.json.
        cases = [
            ("ningbo greetmed medical instruments", "ningbo greetmed medical instrument"),
            ("fortress diagnostics", "fortress diagnostic"),
            ("r d systems", "r d system"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = identity.manufacturer_key(value)
                self.assertEqual(result["manufacturer_key"], expected, msg=value)

    def test_manufacturer_v15_sdn_bhd_multiword_latin_token(self):
        # Token Latin nhiều từ "sdn bhd" được cắt ở cuối (lặp được).
        result = identity.manufacturer_key("vital healthcare sdn bhd")
        self.assertEqual(result["manufacturer_key"], "vital healthcare")
        result2 = identity.manufacturer_key("vital healthcare sdn bhd sdn bhd")
        self.assertEqual(result2["manufacturer_key"], "vital healthcare")

    def test_manufacturer_synthetic_repeated_latin_suffix(self):
        # Tự tạo: hậu tố Latin có thể lặp ('co ltd') ở cuối.
        result = identity.manufacturer_key("Alpha Co Ltd")
        self.assertEqual(result["manufacturer_key"], "alpha")

    def test_manufacturer_real_country_only_values(self):
        # Dữ liệu thật: giá trị hãng chỉ là tên một quốc gia.
        for value in ("việt nam", "Việt Nam", "trung quốc", "Đức"):
            result = identity.manufacturer_key(value)
            self.assertEqual(result["manufacturer_status"], "country_only", msg=value)
            self.assertIsNone(result["manufacturer_key"], msg=value)
            self.assertEqual(result["manufacturer_rule"], "manufacturer_country_only_v1")

    def test_manufacturer_real_oem_relationship_flagged(self):
        # Dữ liệu thật (bối cảnh người dùng): "bio-rad, pháp sản xuất cho beckman coulter, inc., mỹ".
        result = identity.manufacturer_key(
            "bio-rad, pháp sản xuất cho beckman coulter, inc., mỹ"
        )
        self.assertEqual(result["manufacturer_status"], "needs_review")
        self.assertEqual(result["manufacturer_rule"], "oem_relationship_v1")
        # Key vẫn được tính để thống kê, nhưng status needs_review.
        self.assertEqual(result["manufacturer_key"], "bio rad pháp beckman coulter")

    def test_manufacturer_real_parentheses_content_not_removed(self):
        # Mẫu thật "roche diagnostics (suzhou) ltd" (tự tạo theo pattern thật):
        # nội dung trong ngoặc phải giữ lại để phân biệt nhà máy/xuất xứ.
        result = identity.manufacturer_key("Roche Diagnostics (Suzhou) Ltd")
        # Từ 12/11 (thay quy tắc 25/10 "không gộp nhà máy ở nước khác" cho mục đích so giá): nhà máy cùng chủ sở hữu thì gộp,
        # alias duyệt "roche diagnostic suzhou" -> "roche diagnostic" (config/manufacturer_aliases.json).
        self.assertEqual(result["manufacturer_key"], "roche diagnostic")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_alias_v1")

    def test_manufacturer_real_approved_alias_applied_last(self):
        # Alias duyệt áp CUỐI CÙNG; đích alias không bị cắt quốc gia tiếp.
        # Dữ liệu thật làm nền: alias "nhựa y tế việt nam mpv" -> "nhựa y tế việt nam".
        result = identity.manufacturer_key("Nhựa Y Tế Việt Nam MPV")
        self.assertEqual(result["manufacturer_key"], "nhựa y tế việt nam")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_alias_v1")
        # "Nhựa Y Tế Việt Nam" không có dấu phân cách trước "việt nam" -> giữ nguyên.
        pre = identity.manufacturer_key("Nhựa Y Tế Việt Nam")
        self.assertEqual(pre["manufacturer_key"], "nhựa y tế việt nam")
        self.assertEqual(pre["manufacturer_rule"], "manufacturer_key_v1")

    def test_manufacturer_real_hyphenated_country_cut_with_separator(self):
        # Dữ liệu thật: "beckman coulter ireland inc., ai-len" — lỗi dấu gạch
        # của v1.3 đã sửa: tên nước "ai-len" (gạch nối) phải được cắt vì có
        # dấu phẩy ngay trước trong chuỗi gốc; dấu gạch nằm TRONG tên nước
        # không phải dấu phân cách.
        result = identity.manufacturer_key("beckman coulter ireland inc., ai-len")
        # Cắt tên nước vẫn đúng (manufacturer_country_cut); sau đó alias duyệt 12/11 gộp công ty con về "beckman coulter"
        # (cùng chủ sở hữu thương hiệu), nên rule cuối cùng là alias.
        self.assertEqual(result["manufacturer_country_cut"], "ai len")
        self.assertEqual(result["manufacturer_key"], "beckman coulter")
        self.assertEqual(result["manufacturer_rule"], "manufacturer_alias_v1")

    def test_manufacturer_real_hyphen_inside_country_not_separator_alone(self):
        # Tự tạo (tên thật làm nền): "ai-len" đứng cuối KHÔNG có dấu phân cách
        # phía trước thì không cắt — gạch trong tên nước không phải dấu phân cách.
        result = identity.manufacturer_key("công ty dược phẩm ai-len")
        # Key không giữ dấu gạch (đã thay bằng khoảng trắng khi chuẩn hóa);
        # điều quan trọng là "ai len" không bị cắt khi không có dấu phân cách.
        self.assertEqual(result["manufacturer_key"], "dược phẩm ai len")
        self.assertIsNone(result["manufacturer_country_cut"])

    def test_manufacturer_real_six_samples_meet_expected_key(self):
        # Dữ liệu thật (bối cảnh người dùng, sample_kr_tnt_66300.csv): 6 giá trị
        # phải cùng về key "nhựa y tế việt nam" — hành vi duy nhất (phương án B).
        samples = [
            "công ty cổ phần nhựa y tế việt nam",
            "công ty cp nhựa y tế việt nam",
            "ctcp nhựa y tế việt nam",
            "công ty cổ phần nhựa y tế việt nam (mpv)",
            "công ty cổ phần nhựa y tế việt nam / việt nam",
            "mpv",
        ]
        for value in samples:
            result = identity.manufacturer_key(value)
            self.assertEqual(
                result["manufacturer_key"], "nhựa y tế việt nam", msg=value
            )

    def test_manufacturer_mode_parameter_removed(self):
        # KISS từ v1.4: tham số mode đã bỏ; gọi kiểu cũ phải lỗi TypeError.
        with self.assertRaises(TypeError):
            identity.manufacturer_key("beckman coulter", mode="A")

    def test_manufacturer_synthetic_suffix_only_needs_review(self):
        result = identity.manufacturer_key("Cổ phần")
        self.assertIsNone(result["manufacturer_key"])
        self.assertEqual(result["manufacturer_status"], "needs_review")
        self.assertIn("hậu tố", result["manufacturer_reason"])

    def test_manufacturer_synthetic_too_short_needs_review(self):
        result = identity.manufacturer_key("X")
        self.assertEqual(result["manufacturer_key"], "x")
        self.assertEqual(result["manufacturer_status"], "needs_review")
        self.assertIn("quá ngắn", result["manufacturer_reason"])

    def test_manufacturer_none_and_blank_are_empty(self):
        for value in (None, "   "):
            result = identity.manufacturer_key(value)
            self.assertEqual(result["manufacturer_status"], "empty")
            self.assertIsNone(result["manufacturer_key"])

    def test_manufacturer_non_string_raises_type_error(self):
        with self.assertRaises(TypeError):
            identity.manufacturer_key(123)

    def test_manufacturer_keeps_vietnamese_diacritics_and_digits(self):
        # Tự tạo: không bỏ dấu; token viết tắt 'cty', 'cp' bị cắt ở đầu.
        result = identity.manufacturer_key("Cty CP Điện Y Hòa Bình")
        self.assertEqual(result["manufacturer_key"], "điện y hòa bình")

    def test_model_real_values_are_preserved_and_classified(self):
        # Dữ liệu thật: các giá trị kyMaHieu gặp trong Silver.
        cases = {
            "C-310-5": "present",      # dòng Bio-Rad thật
            "GPT": "present",          # nghi không phải model, vẫn present ở bước này
            "ECO": "present",
            "BCA": "present",
            "Urgosyval": "present",
            "ODD: MPV": "present",     # dạng tiền tố, không được cắt
            "BTK5: ECO": "present",
            "-": "placeholder",
            ".": "placeholder",
            "0": "placeholder",
            "Không có": "placeholder",
            "Không áp dụng": "placeholder",
        }
        for value, expected in cases.items():
            result = identity.model_status(value)
            self.assertEqual(result["model_status"], expected, msg=value)
            self.assertEqual(result["model_rule"], f"model_{expected}_v1", msg=value)

    def test_model_match_key_casefolds_and_squeezes_keeps_punctuation(self):
        # Dữ liệu thật: 'ODD: MPV', 'BTK5: ECO' — giữ dấu câu, casefold, gộp khoảng trắng.
        self.assertEqual(
            identity.model_status("ODD: MPV")["model_match_key"], "odd: mpv"
        )
        self.assertEqual(
            identity.model_status("  BTK5:   ECO ")["model_match_key"], "btk5: eco"
        )
        # Hoa/thường và khoảng trắng khác nhau -> cùng match key.
        self.assertEqual(
            identity.model_status("Banapha")["model_match_key"],
            identity.model_status("BANAPHA")["model_match_key"],
        )

    def test_model_never_returns_modified_value(self):
        # Quy tắc data_rules.md: giữ nguyên giá trị gốc, không cắt tiền tố/đổi hoa thường.
        result = identity.model_status("BTK5: ECO")
        self.assertNotIn("model", result)
        self.assertNotIn("model_key", result)
        self.assertNotIn("model_standard", result)

    def test_model_none_and_blank_are_empty(self):
        self.assertEqual(identity.model_status(None)["model_status"], "empty")
        self.assertEqual(identity.model_status("   ")["model_status"], "empty")
        self.assertIsNone(identity.model_status(None)["model_match_key"])

    def test_model_non_string_raises_type_error(self):
        with self.assertRaises(TypeError):
            identity.model_status(0)

    def test_combined_fields(self):
        # Dữ liệu thật: dòng Bio-Rad (hangSanXuat, kyMaHieu).
        result = identity.normalize_identity_fields("Bio-Rad Laboratories Inc.", "C-310-5")
        self.assertEqual(result["manufacturer_key"], "bio rad laboratories")
        self.assertEqual(result["manufacturer_status"], "accepted")
        self.assertEqual(result["model_status"], "present")
        self.assertEqual(result["model_match_key"], "c-310-5")


class IdentityConfigValidationTests(unittest.TestCase):
    def setUp(self):
        self.original_path = identity.RULES_PATH

    def tearDown(self):
        identity.RULES_PATH = self.original_path
        identity.load_rules()
        identity.manufacturer_key.cache_clear()
        identity.model_status.cache_clear()

    def _write_config(self, config):
        import tempfile
        path = Path(tempfile.mkdtemp()) / "identity_rules.json"
        path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        identity.RULES_PATH = path

    def _base_config(self):
        return {
            "legal_entity_phrases": ["s.a."],
            "reference_phrases": ["tham chiếu", "theo e hsdt"],
            "singular_common_words": ["products"],
            "legal_entity_tokens_latin_suffix": ["inc", "ltd"],
            "legal_entity_tokens_vn_both_ends": ["tnhh", "công ty"],
            "oem_markers": ["sản xuất cho"],
            "min_manufacturer_characters": 2,
            "model_placeholders": ["-", "0"],
            "manufacturer_rule_ids": {
                "accepted": "manufacturer_key_v1",
                "empty": "manufacturer_empty_v1",
                "needs_review": "manufacturer_needs_review_v1",
                "country_only": "manufacturer_country_only_v1",
                "country_strip": "manufacturer_country_strip_v1",
                "oem_relationship": "oem_relationship_v1",
                "alias": "manufacturer_alias_v1",
                "reference": "manufacturer_reference_v1",
            },
            "model_rule_ids": {
                "placeholder": "model_placeholder_v1",
                "empty": "model_empty_v1",
                "present": "model_present_v1",
                "reference": "model_reference_v1",
            },
        }

    def test_base_config_is_valid(self):
        self._write_config(self._base_config())
        identity.load_rules()

    def test_reference_phrases_must_be_alnum_normalized(self):
        config = self._base_config()
        config["reference_phrases"] = ["theo e-hsdt"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_missing_reference_rule_id_rejected(self):
        config = self._base_config()
        del config["model_rule_ids"]["reference"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_duplicate_tokens_rejected(self):
        config = self._base_config()
        config["legal_entity_tokens_latin_suffix"] = ["inc", "inc"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_token_overlap_between_groups_rejected(self):
        config = self._base_config()
        config["legal_entity_tokens_vn_both_ends"] = ["tnhh", "ltd"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_placeholder_overlapping_tokens_rejected(self):
        config = self._base_config()
        config["model_placeholders"] = ["-", "0", "ltd"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_bad_min_characters_rejected(self):
        config = self._base_config()
        config["min_manufacturer_characters"] = 0
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_missing_rule_ids_rejected(self):
        config = self._base_config()
        del config["model_rule_ids"]["present"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()

    def test_bad_oem_markers_rejected(self):
        config = self._base_config()
        config["oem_markers"] = ["Sản Xuất Cho"]
        self._write_config(config)
        with self.assertRaises(ValueError):
            identity.load_rules()


if __name__ == "__main__":
    unittest.main()
