"""Test tên hiển thị v2 (task 06/12): mỗi luật có ví dụ thật từ bước 0 (reports/display_names_v2/do_truoc.md).
Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_display_clean"""
import csv
import tempfile
import unicodedata
import unittest
from pathlib import Path

import duckdb

import display_clean as D
import display_names as DN
import gold_load as g
from equipment_normalization import identity as ID, identity_fixes as fx

ID.load_rules()
LABELS = D.LabelSet.load()
RULES = D.load_rules()


def table(raw_counts, key="khoa", flag_rows=0, overrides=None, is_bare=None):
    return D.manufacturer_display_v2(raw_counts, key, overrides or {}, LABELS, RULES, is_bare, flag_rows)


class ConfigTests(unittest.TestCase):
    def write(self, tmp, rows, name="x.csv", header="truong,nhan,vai_tro,ghi_chu"):
        path = Path(tmp) / name
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            f.write(header + "\r\n")
            for r in rows:
                f.write(",".join(r) + "\r\n")
        return path

    def test_real_config_loads(self):
        self.assertEqual(RULES["gioi_han_hang"], 60)
        self.assertEqual(RULES["gioi_han_model"], 40)
        self.assertEqual(RULES["gioi_han_ten"], 100)
        self.assertTrue(LABELS.by_field["hang"] and LABELS.by_field["model"] and LABELS.by_field["ten"])

    def test_bad_role_and_field_and_duplicates_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rows in ([("hang", "Model", "nhan", "")], [("model", "Model", "lay", "")], [("sp", "Model", "nhan", "")], [("model", "Model", "nhan", ""), ("model", "MODEL", "nhan", "")]):
                path = self.write(tmp, rows)
                with self.assertRaises(ValueError, msg=str(rows)):
                    D.LabelSet.load(path)

    def test_missing_or_bad_rule_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, [("gioi_han_hang", "60", "")], "r.csv", "khoa,gia_tri,ghi_chu")
            with self.assertRaises(ValueError):
                D.load_rules(path)
            with open(D.RULES_CSV, encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            for r in rows:
                if r["khoa"] == "gioi_han_ten":
                    r["gia_tri"] = "dài"
            path = self.write(tmp, [(r["khoa"], r["gia_tri"], r["ghi_chu"]) for r in rows], "r2.csv", "khoa,gia_tri,ghi_chu")
            with self.assertRaises(ValueError):
                D.load_rules(path)

    def test_label_match_ignores_case_accents_and_separators(self):
        for text in ("HÃNG SẢN XUẤT: X", "hang san xuat : X", "Hãng sản xuất máy chính: X", "Hãng sản xuất (máy chính): X", "Hãng sản xuất(máy chính):X"):
            lead, segs = LABELS.segments(text, "hang")
            self.assertEqual([r for r, _ in segs], ["lay"], text)
        self.assertEqual(LABELS.segments("Hãng/ nước sản xuất: A", "hang")[1][0][0], "lay")
        self.assertEqual(LABELS.segments("Hãng/nước chủ sở hữu: A", "hang")[1][0][0], "chu_so_huu")
        self.assertEqual(LABELS.segments("Số ĐKLH/ số GPNK: 5", "hang")[1][0][0], "bo")


class ManufacturerTests(unittest.TestCase):
    def test_label_and_trailing_fields_are_dropped(self):
        raw = "- Hãng sản xuất: Hitec Medical - Nước sản xuất:Trung Quốc - Hãng chủ sở hữu: Hitec Medical - Nước chủ sở hữu: Trung Quốc"
        self.assertEqual(table({raw: 9})[0], "Hitec Medical")

    def test_manufacturer_beats_owner_when_both_present(self):
        self.assertEqual(table({"Cơ sở sản xuất: ArthroCare Corporation; Hãng sở hữu (Legal Manufacturer): Smith & Nephew, Inc. Endoscopy": 67})[0], "ArthroCare")
        self.assertEqual(table({"Nhà máy sản xuất theo hợp đồng: Fisher Diagnostics Hãng chủ sở hữu: Siemens": 58})[0], "Fisher Diagnostics")
        self.assertEqual(table({"Hsx: Baxter Healthcare S.A Csh: Baxter Healthcare SA/ Thụy Sỹ": 26})[0], "Baxter Healthcare")

    def test_owner_used_when_no_manufacturer_label(self):
        self.assertEqual(table({"Chủ sở hữu: Siemens Healthineers AG": 5})[0], "Siemens Healthineers")

    def test_country_only_value_is_not_a_manufacturer(self):
        self.assertEqual(D.parse_manufacturer("Xuất xứ: Việt Nam", LABELS), ("none", None))
        ten, la = table({"Xuất xứ: Việt Nam": 100}, key="xuat xu viet nam")
        self.assertEqual(ten, RULES["ten_hang_khong_ro"])           # chỉ còn tên nước: giá trị giữ chỗ (task 07/12 sửa sau chấm)
        self.assertFalse(la)

    def test_label_with_slash_and_country_suffix(self):
        raw = "+ Hãng/Nước sản xuất: Fujifilm Material Manufacturing Co., LTD./ Nhật Bản. + Hãng/Nước chủ sở hữu: Fujifilm Corporation/ Nhật Bản."
        self.assertEqual(table({raw: 29})[0], "Fujifilm Material Manufacturing")

    def test_component_label_takes_first_value(self):
        raw = "- Máy chính: St. Jude Medical Cardiac Rhythm Management Division/ Abbott Medical - Dây điện cực: Abbott Medical - Dụng cụ mở đường (kim chọc): Abbott Medical"
        self.assertEqual(table({raw: 10})[0], "St. Jude Medical Cardiac Rhythm Management Division")

    def test_quotes_and_bullets_stripped(self):
        self.assertEqual(table({'"August Reuchlen GmbH"': 9})[0], "August Reuchlen")

    def test_numbered_list_is_multi_manufacturer(self):
        raw = "1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L."
        kind, names = D.parse_manufacturer(raw, LABELS)
        self.assertEqual(kind, "multi")
        self.assertEqual(len(names), 2)
        ten, la = table({raw: 42})
        self.assertTrue(la)
        self.assertTrue(ten.startswith("Nhiều hãng: "))
        self.assertLessEqual(len(ten), RULES["gioi_han_hang"])
        self.assertNotRegex(ten, r"\b1\.\s")

    def test_multi_flag_share_decides_la_nhieu_hang(self):
        """Key có 926 dòng thật là Medtronic, 80 dòng có cờ: không phải ô nhiều hãng. Key gần như toàn dòng có cờ thì là."""
        single = {"Medtronic Sofamor Danek Deggendorf": 846, "1. Medtronic A 2. Medtronic B": 80}
        ten, la = table(single, flag_rows=80)
        self.assertFalse(la)
        self.assertFalse(ten.startswith("Nhiều hãng"))
        ten, la = table({"1. Warsaw Orthopedic, Inc. 2. Medtronic Puerto Rico": 70, "Warsaw Orthopedic": 5}, flag_rows=70)
        self.assertTrue(la)

    def test_flag_without_parsable_list_still_marks_la_nhieu_hang(self):
        ten, la = table({"Arrow International CR, a.s": 30}, flag_rows=30)
        self.assertTrue(la)
        self.assertTrue(ten.startswith("Nhiều hãng: "))

    def test_override_wins_over_rule_and_keeps_flag(self):
        ten, la = table({"Hãng sản xuất: X Corp": 5}, key="k", overrides={"k": "Tên ghi đè"})
        self.assertEqual(ten, "Tên ghi đè")

    def test_name_comes_from_raw_variants_not_from_truncated_key(self):
        key = "human gesellschaft für biochemica und di"          # key bị cắt ở 40 ký tự
        self.assertEqual(len(key), 40)
        ten, _ = table({"Human Gesellschaft für Biochemica und Diagnostica mbH": 30, "HUMAN GmbH": 3}, key=key)
        self.assertIn("Diagnostica", ten)
        self.assertNotEqual(D.fold(ten), key)

    def test_long_names_cut_at_word_boundary_with_ellipsis(self):
        ten, _ = table({"Dialab Produktion und Vertrieb von chemisch-technischen Produkten und Laborinstrumenten Gesellschaft m.b.H. (tên viết tắt DIALAB hoặc DIALAB GmbH), Áo": 549})
        self.assertLessEqual(len(ten), RULES["gioi_han_hang"])
        self.assertTrue(ten.endswith("…"))
        self.assertIn(ten[:-1], "Dialab Produktion und Vertrieb von chemisch-technischen Produkten und")      # là tiền tố của tên gốc, không cắt giữa chữ
        self.assertNotIn(" …", ten)

    def test_search_column_has_display_old_variants_and_plain_text(self):
        raw = {"Hãng sản xuất: Roche Diagnostics GmbH": 10, "ROCHE": 3}
        tab = D.manufacturer_table({"roche diagnostics": raw}, {}, {}, LABELS, RULES)["roche diagnostics"]
        self.assertTrue(tab["hang_tim_kiem"].startswith(tab["ten_hien_thi"].lower()))
        self.assertIn("roche", tab["hang_tim_kiem"])
        self.assertIn(tab["ten_cu"].lower(), tab["hang_tim_kiem"])
        tab2 = D.manufacturer_table({"k": {"Công ty TNHH Thiết bị Y tế Đại Việt": 4}}, {}, {}, LABELS, RULES)["k"]
        self.assertIn("dai viet", tab2["hang_tim_kiem"])


class ModelTests(unittest.TestCase):
    def show(self, raw, share=0.0):
        return D.model_fields(raw, share, LABELS, RULES, fx.split_model_codes)

    def test_label_removed(self):
        self.assertEqual(self.show("Mã hàng: 05694302001")[0], "05694302001")
        self.assertEqual(self.show("Model: ABC-123")[0], "ABC-123")

    def test_multi_code_cell_shows_first_code_and_count_using_the_flag_function(self):
        raw = "RQ9140A,\r\nRQ9140B,\r\nRQ9140C,\r\nRQ9140D"
        codes = fx.split_model_codes(raw)
        self.assertEqual(len(codes), 4)
        shown, search = self.show(raw)
        self.assertEqual(shown, "RQ9140A (+3 mã)")
        for c in codes:
            self.assertIn(c.lower(), search)
        shown, _ = self.show("DC2V001\r\nDC2V103\r\nDC2V305")
        self.assertEqual(shown, "DC2V001 (+2 mã)")

    def test_trailing_newline_is_removed(self):
        self.assertEqual(self.show("BNBT.1.26.12\r\n")[0], "BNBT.1.26.12")

    def test_long_code_list_without_flag_is_cut_at_word_boundary(self):
        raw = "17812/ 17814/ 17816/ 17818/ 17820/ 17822/ 17824/ 17826/ 17828/ 17830/ 17832"
        shown, search = self.show(raw)
        self.assertLessEqual(len(shown), RULES["gioi_han_model"])
        self.assertTrue(shown.endswith("…"))
        self.assertIn(raw.lower(), search)                                    # chuỗi gốc vẫn tìm được
        self.assertTrue(raw.startswith(shown[:-1]))

    def test_multi_code_suffix_fits_the_limit_even_for_long_first_code(self):
        raw = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABC1; ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABC2"
        self.assertEqual(len(fx.split_model_codes(raw)), 2)
        shown, _ = self.show(raw)
        self.assertLessEqual(len(shown), RULES["gioi_han_model"])
        self.assertTrue(shown.endswith("(+1 mã)"))

    def test_raw_model_is_not_modified_and_search_contains_it(self):
        raw = "Model: ABC-123\r\nChủng loại: XYZ"
        shown, search = self.show(raw)
        self.assertIn("abc-123", search)
        self.assertIn("model: abc-123", search)
        self.assertEqual(raw, "Model: ABC-123\r\nChủng loại: XYZ")

    def test_empty_model_gives_none(self):
        self.assertEqual(self.show(None), (None, None))
        self.assertEqual(self.show("  "), (None, None))


class ProductNameTests(unittest.TestCase):
    def test_leading_label_removed_only_at_start(self):
        self.assertEqual(D.clean_product_name_v2("Tên hàng hóa: Găng tay y tế", None, LABELS), "Găng tay y tế")
        self.assertEqual(D.clean_product_name_v2("Tên thương mại: Tên hàng: Bơm tiêm 10ml", None, LABELS), "Bơm tiêm 10ml")
        mid = "Vít vỏ 4.0. Chất liệu: titanium alloy. Đường kính 4.0mm"
        self.assertEqual(D.clean_product_name_v2(mid, None, LABELS), mid)             # nhãn giữa tên là thông số, giữ

    def test_old_rules_still_applied(self):
        self.assertEqual(D.clean_product_name_v2(" '- (3) Gel siêu âm'", None, LABELS), DN.clean_product_name(" '- (3) Gel siêu âm'", None).rstrip("'"))
        self.assertEqual(D.clean_product_name_v2("1-butanol 99%", None, LABELS), "1-butanol 99%")

    def test_dangling_closing_quote_removed(self):
        self.assertEqual(D.clean_product_name_v2('"August Reuchlen', None, LABELS), "August Reuchlen")
        self.assertEqual(D.clean_product_name_v2('Ống 5" dài', None, LABELS), 'Ống 5" dài')    # nháy giữa tên giữ

    def test_long_name_cut_with_word_boundary(self):
        name = "Vật liệu kiểm soát các xét nghiệm định lượng AFP, CA 125, CA 15-3, CA 19-9, CA 72-4, CEA, CYFRA 21-1, Ferritin, PSA, HCG, NSE"
        out = D.finish_product_name(name, RULES)
        self.assertLessEqual(len(out), 100)
        self.assertTrue(out.endswith("…"))
        self.assertTrue(name.startswith(out[:-1]))
        self.assertEqual(D.finish_product_name("Găng tay", RULES), "Găng tay")

    def test_all_caps_preview_keeps_short_tokens_and_tokens_with_digits(self):
        self.assertEqual(D.sentence_case_preview("DIRECT HDL CHOLESTEROL", RULES), "Direct HDL cholesterol")
        self.assertEqual(D.sentence_case_preview("CLINICAL CHEMISTRY CALIBRATION SERUM LEVEL 3", RULES).split()[:3], ["Clinical", "chemistry", "calibration"])
        self.assertIn("HbA1c", D.sentence_case_preview("KIT HbA1c ANALYZER", RULES))


class ErrorKindTests(unittest.TestCase):
    def kinds(self, field, v, codes=None):
        return D.error_kinds(field, v, LABELS, RULES, codes)

    def test_each_kind(self):
        self.assertIn("dau_dong", self.kinds("hang", '"August Reuchlen GmbH"'))
        self.assertIn("dau_dong", self.kinds("hang", "- Máy chính: X"))
        self.assertIn("nhan", self.kinds("hang", "Xuất xứ: Việt Nam"))
        self.assertNotIn("nhan", self.kinds("ten", "Vít vỏ 4.0. Chất liệu: titanium"))
        self.assertIn("nhan", self.kinds("ten", "Tên hàng hóa: Găng"))
        self.assertIn("danh_sach", self.kinds("hang", "1. A 2. B"))
        self.assertIn("danh_sach", self.kinds("model", "A\nB"))
        self.assertIn("danh_sach", self.kinds("model", "A, B", codes=["A", "B"]))
        self.assertNotIn("danh_sach", self.kinds("model", "A (+1 mã)", codes=["A", "B"]))
        self.assertIn("qua_dai", self.kinds("hang", "x" * 61))
        self.assertNotIn("qua_dai", self.kinds("hang", "x" * 60))
        self.assertIn("qua_dai", self.kinds("model", "x" * 41))
        self.assertIn("qua_dai", self.kinds("ten", "x" * 101))
        self.assertIn("viet_hoa", self.kinds("ten", "CLINICAL CHEMISTRY CALIBRATION SERUM LEVEL 3"))
        self.assertNotIn("viet_hoa", self.kinds("ten", "DIRECT HDL"))                  # ngắn (<= 20 ký tự)
        self.assertIn("giu_cho", self.kinds("model", "Theo E-HSDT"))
        self.assertIn("giu_cho", self.kinds("hang", "2024"))
        self.assertIn("giu_cho", self.kinds("hang", "-"))
        self.assertEqual(self.kinds("hang", "Roche Diagnostics"), set())


class GoldLoadWiringTests(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect()
        self.con.execute("""create table silver(comparison_key varchar, equipment_name_raw varchar, model_raw varchar, identity_tier varchar, manufacturer_key varchar,
                            manufacturer_status varchar, manufacturer_raw varchar, manufacturer_nhieu_hang boolean)""")
        rows = [("k1", "- Găng tay y tế", "GT-01", "identified", "roche", "accepted", "Hãng sản xuất: Roche Diagnostics GmbH", False),
                ("k1", "Găng tay y tế", "GT-01", "identified", "roche", "accepted", "Hãng sản xuất: Roche Diagnostics GmbH", False),
                ("k1", "Găng tay y tế", "GT-01", "identified", "roche", "accepted", "ROCHE", False),
                ("k2", "TÊN HÀNG HÓA: Máy đo huyết áp", "M1\nM2", "identified", "multi", "accepted", "1. Alpha Medical 2. Beta Medical", True),
                ("k3", "Kim luồn 22G", None, "identified", "khac", "accepted", "Khác Co", False),
                ("k4", "Bơm tiêm", None, "unidentified", None, "rejected", None, False)]
        self.con.executemany("insert into silver values (?, ?, ?, ?, ?, ?, ?, ?)", rows)

    def test_manufacturer_table_flags_and_search(self):
        tab = g.manufacturer_display_table(self.con, {})
        self.assertEqual(set(tab), {"roche", "multi", "khac"})
        self.assertEqual(tab["roche"]["ten_hien_thi"], "Roche Diagnostics")
        self.assertFalse(tab["roche"]["la_nhieu_hang"])
        self.assertTrue(tab["multi"]["la_nhieu_hang"])
        self.assertTrue(tab["multi"]["ten_hien_thi"].startswith("Nhiều hãng: "))

    def test_product_maps_old_name_is_exactly_the_old_rule_and_new_name_is_cleaner(self):
        old, new, mismatch = g.product_display_maps(self.con)
        self.assertEqual(mismatch, 0)
        self.assertEqual(old, g.product_display_name_map(self.con))         # tên phân loại đúng đầu ra luật cũ
        self.assertEqual(set(old), {"k1", "k2", "k3"})
        self.assertEqual(new["k1"][0], "Găng tay y tế")
        self.assertIn("găng tay y tế", new["k1"][1])
        self.assertEqual(new["k2"][0], "Máy đo huyết áp")                     # nhãn đầu tên bị bỏ ở tên hiển thị mới
        self.assertTrue(old["k2"].casefold().startswith("tên hàng hóa:"))      # nhưng tên dùng để phân loại giữ nguyên đầu ra luật cũ


class RegressionFromMeasurementTests(unittest.TestCase):
    """Lỗi do chính bước đo 06/12 phát hiện ở bản luật đầu tiên (đã sửa): mỗi ca là giá trị thật."""

    def test_manufacturer_names_with_dash_are_not_cut(self):
        for name in ("Sản xuất Dược - Mỹ phẩm Gamma", "Richard - Allan Scientific", "Thương mại – Dịch vụ - Xuất nhập khẩu Viên Phát", "Giải pháp Y sinh ABT - Chi nhánh Long Hậu"):
            self.assertEqual(table({name: 5})[0], DN.shorten_manufacturer_name(DN.clean_manufacturer_raw(name)), name)

    def test_unlabelled_manufacturer_keeps_the_old_choice(self):
        """Không có nhãn, không phải danh sách: cùng cách chọn của luật cũ (chuỗi làm sạch phổ biến nhất, hòa thì ngắn hơn)."""
        counts = {"Minh Hưng": 10, "Công ty TNHH Dược phẩm Minh Hưng": 4, "MINH HƯNG": 3}
        self.assertEqual(table(counts)[0], DN.manufacturer_display_name(counts, "k", {}))

    def test_inch_mark_after_a_number_is_kept(self):
        self.assertEqual(D.clean_product_name_v2('Dây dẫn can thiệp mạch máu ngoại biên đường kính 0.018"', None, LABELS), 'Dây dẫn can thiệp mạch máu ngoại biên đường kính 0.018"')
        self.assertEqual(D.clean_product_name_v2('Kim 18G x 1 1/2"', None, LABELS), 'Kim 18G x 1 1/2"')

    def test_enclosing_quotes_removed_from_both_ends(self):
        self.assertEqual(D.clean_product_name_v2('"Bơm tiêm 10ml"', None, LABELS), "Bơm tiêm 10ml")

    def test_model_codes_ending_with_plus_or_dot_are_kept(self):
        for raw in ("DRYVIEW DVB+", "Polypure 18 S+", "Dialog+", "SEG 150+"):
            self.assertEqual(D.model_fields(raw, 0, LABELS, RULES, fx.split_model_codes)[0], raw)

    def test_model_whitespace_is_collapsed(self):
        self.assertEqual(D.model_fields("259xx +  203xx +  269xx", 0, LABELS, RULES, fx.split_model_codes)[0], "259xx + 203xx + 269xx")
        self.assertEqual(D.model_fields("SGVT ", 0, LABELS, RULES, fx.split_model_codes)[0], "SGVT")

    def test_label_only_model_has_no_display_value(self):
        self.assertEqual(D.model_fields("Model:", 0, LABELS, RULES, fx.split_model_codes)[0], None)
        self.assertTrue(D.is_label_only("Model:", LABELS, "model"))
        self.assertFalse(D.is_label_only("Model: A1", LABELS, "model"))

    def test_multi_prefix_is_not_a_label_and_duplicates_collapse(self):
        ten, la = table({"1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics": 30}, flag_rows=30)
        self.assertTrue(la)
        self.assertEqual(ten.count("Microgenics"), 1)
        self.assertNotIn("nhan", D.error_kinds("hang", ten, LABELS, RULES))

    def test_whitespace_kind(self):
        self.assertIn("khoang_trang", D.error_kinds("model", "SGVT ", LABELS, RULES))
        self.assertIn("khoang_trang", D.error_kinds("model", "A  B", LABELS, RULES))
        self.assertNotIn("khoang_trang", D.error_kinds("model", "A B", LABELS, RULES))


class LeadingMarkTests(unittest.TestCase):
    """Ký tự đầu dòng và nháy còn sót ở model sau bản luật thứ hai (đo 06/12): giá trị thật."""

    def show(self, raw):
        return D.model_fields(raw, 0, LABELS, RULES, fx.split_model_codes)[0]

    def test_quoted_multiline_cell(self):
        self.assertEqual(self.show('"OH4\nOH5\nOH6"\n'), "OH4 (+2 mã)")
        self.assertEqual(self.show('"P1004001\nDisposable Hypodermic Needle"'), "P1004001, Disposable Hypodermic Needle")

    def test_excel_text_apostrophe(self):
        self.assertEqual(self.show("'04030271"), "04030271")

    def test_bullets_without_space_before_a_letter_or_star(self):
        self.assertTrue(self.show("+Lồi cầu: KE1001-xx \r\n+Mâm chày: KE2000-xx").startswith("Lồi cầu"))
        self.assertEqual(self.show("*G133-111\r\n*G124-10A"), "G133-111 (+1 mã)")
        self.assertEqual(self.show("*FR"), "FR")

    def test_sign_before_a_digit_is_not_a_bullet(self):
        self.assertEqual(self.show("-5mm"), "-5mm")
        self.assertEqual(self.show("+12"), "+12")
        self.assertNotIn("dau_dong", D.error_kinds("model", "-5mm", LABELS, RULES))
        self.assertIn("dau_dong", D.error_kinds("model", "+Lồi cầu", LABELS, RULES))
        self.assertIn("dau_dong", D.error_kinds("model", "*FR", LABELS, RULES))

    def test_manufacturer_with_only_a_label_gets_the_unknown_name(self):
        self.assertEqual(table({"Hãng sản xuất:": 1}, key="hang san xuat")[0], RULES["ten_hang_khong_ro"])

    def test_trailing_period_of_manufacturer_is_kept(self):
        self.assertEqual(table({"Ev3, Inc./ Medtronic, Inc.": 22})[0], DN.manufacturer_display_name({"Ev3, Inc./ Medtronic, Inc.": 22}, "k", {}))

    def test_quote_around_the_first_word_is_text_but_quote_around_the_value_is_an_error(self):
        self.assertNotIn("dau_dong", D.error_kinds("model", '"Omnisteril" General purpose disinfectant', LABELS, RULES))
        self.assertNotIn("dau_dong", D.error_kinds("model", "“Avantron” (RWave)", LABELS, RULES))
        self.assertIn("dau_dong", D.error_kinds("hang", '"August Reuchlen GmbH"', LABELS, RULES))
        self.assertIn("dau_dong", D.error_kinds("model", "'04030271", LABELS, RULES))
        self.assertNotIn("dau_dong", D.error_kinds("hang", "FARMACEUTICI PROCEMSA S.P.A.SOCIETA'", LABELS, RULES))
        self.assertEqual(self.show('"""NPVC-01/RTMA\nNPVC-02/RTMA\nNPVC-03/RTMA1"""'), "NPVC-01/RTMA (+2 mã)")
        self.assertNotIn("dau_dong", D.error_kinds("ten", 'Kim 18G x 1 1/2"', LABELS, RULES))
        self.assertEqual(D.clean_product_name_v2('"Giấy thấm máu gót chân"', None, LABELS), "Giấy thấm máu gót chân")
        self.assertEqual(D.clean_product_name_v2("'Giấy thấm máu gót chân\"", None, LABELS), "Giấy thấm máu gót chân")


class UnicodeTests(unittest.TestCase):
    def test_product_name_is_nfc_and_search_column_contains_it(self):
        import unicodedata
        nfd = unicodedata.normalize("NFD", "Bình ô xy 10L+ Bộ làm ẩm")
        self.assertNotEqual(nfd, unicodedata.normalize("NFC", nfd))
        name = D.finish_product_name(D.clean_product_name_v2(nfd, None, LABELS), RULES)
        self.assertEqual(name, unicodedata.normalize("NFC", nfd))
        self.assertIn(name.lower(), D.search_text([name, nfd], RULES))
        self.assertIn("unicode_nfd", D.error_kinds("ten", nfd, LABELS, RULES))
        self.assertNotIn("unicode_nfd", D.error_kinds("ten", name, LABELS, RULES))


class AfterReviewFixesTests(unittest.TestCase):
    """Bốn lỗi do chủ dự án chấm mẫu 07/12 (reports/display_names_v2/mau_soat_da_doi_cham.csv): ví dụ thật."""

    def model(self, raw):
        return D.model_fields(raw, 0, LABELS, RULES, fx.split_model_codes)[0]

    # 1. chỉ còn tên nước sau khi bỏ nhãn
    def test_origin_only_values_become_the_unknown_manufacturer(self):
        for raw in ("Xuất xứ: Việt Nam", "Xuất xứ: Pakistan\r\nMua tại Việt Nam", "Xuất xứ: Pakistan \r\nMua tại Việt Nam", "Xuất xứ: Pakistan"):
            ten, la = table({raw: 5}, key="k")
            self.assertEqual(ten, RULES["ten_hang_khong_ro"], raw)
            self.assertFalse(la)

    def test_origin_words_helper(self):
        self.assertTrue(D.is_origin_only("Việt Nam", RULES))
        self.assertTrue(D.is_origin_only("Pakistan Mua tại Việt Nam", RULES))
        self.assertTrue(D.is_origin_only("Made in China", RULES))
        self.assertFalse(D.is_origin_only("Roche Diagnostics", RULES))
        self.assertTrue(D.is_origin_only("Mỹ/ Anh/ Trung Quốc", RULES))
        self.assertTrue(D.is_origin_only("Tay Ban Nha", RULES))
        self.assertFalse(D.is_origin_only("Nhật Anh", RULES))                       # hai tên nước liền nhau không dấu phân cách: tên công ty
        self.assertFalse(D.is_origin_only("Đức Anh", RULES))
        self.assertFalse(D.is_origin_only("Tài", RULES))                             # 'tại' so khớp có dấu
        self.assertFalse(D.is_origin_only("Việt Nam Medical", RULES))              # còn chữ không phải nước
        self.assertFalse(D.is_origin_only("", RULES))

    def test_real_manufacturer_next_to_a_country_is_kept(self):
        self.assertEqual(table({"Xuất xứ: Pakistan\nHãng sản xuất: Toklais Pak Industries": 3})[0], "Toklais Pak Industries")

    # 2. mã model bị cắt giữa ngoặc
    def test_no_open_bracket_in_multi_code_model(self):
        onyx = "ONYXNG200xxX (xx: 08, 12, 15, 18, 22, 26, 30) ONYXNG225xxX (xx: 08, 12, 15, 18, 22, 26, 30, 34, 38) ONYXNG250xxX (xx: 08, 12, 15, 18, 22, 26, 30, 34, 38)"
        shown = self.model(onyx)
        self.assertNotIn("(xx", shown)
        self.assertEqual(shown.count("("), shown.count(")"))
        self.assertTrue(shown.startswith("ONYXNG200xxX"))
        self.assertTrue(shown.endswith("mã)"))
        raw = "50035xx (xx= 10; 12; 14; 16; 18; 20; 22; 24; 26; 28; 30; 32; 34; 36; 38; 40; 42; 44; 46; 48; 50; 55; 60; 65; 70; 75; 80; 85; 90)"
        shown = self.model(raw)
        self.assertTrue(shown.startswith("50035xx (+") and shown.endswith(" mã)"), shown)
        self.assertEqual(shown.count("("), shown.count(")"))

    def test_balanced_brackets_are_kept_and_cut_text_has_none_open(self):
        self.assertEqual(self.model("ABC (đặc biệt)"), "ABC (đặc biệt)")
        self.assertEqual(D._close_brackets("Mã (xx: 08…"), "Mã…")
        self.assertEqual(D._close_brackets("Mã [A (B)"), "Mã")
        long = "Bộ kit " + "dài " * 12 + "(ghi chú rất dài không đóng ngoặc ở đây"
        shown = self.model(long)
        self.assertEqual(shown.count("("), shown.count(")"))
        self.assertLessEqual(len(shown), RULES["gioi_han_model"])

    def test_open_bracket_at_start_never_empties_the_model(self):
        self.assertEqual(self.model("(máy chính): Avalon FM20"), "Avalon FM20")        # cắt trước ngoặc mở sẽ làm trống: chỉ bỏ ký tự ngoặc thừa
        self.assertEqual(self.model(" (REF): U03B01xxxx"), "U03B01xxxx")
        self.assertEqual(D._close_brackets("(abc"), "abc")

    def test_flag_function_is_untouched(self):
        raw = "ONYXNG200xxX (xx: 08, 12, 15, 18, 22, 26, 30) ONYXNG225xxX (xx: 08, 12, 15, 18, 22, 26, 30, 34, 38)"
        self.assertGreaterEqual(len(fx.split_model_codes(raw)), 2)              # đếm mã giữ nguyên hành vi cũ (cờ model_nhieu_ma)
        self.assertTrue(fx.is_model_nhieu_ma(raw))

    # 3. nhãn sót ở mục thứ hai
    def test_label_removed_from_every_item_of_a_multi_manufacturer_cell(self):
        for raw in ("- Hãng sản xuất bước 1: Plexus Manufacturing Sdn. Bhd. - Hãng sản xuất bước 2: Siemens Healthcare s.r.o.",
                    "Hãng sản xuất bước 1: Plexus Manufacturing Sdn. Bhd. Hãng sản xuất bước 2: Siemens Healthcare s.r.o.",
                    "Hãng sản xuất bước 1: \nPlexus Manufacturing Sdn. Bhd.\nHãng sản xuất bước 2:\nSiemens Healthcare s.r.o."):
            ten, la = table({raw: 3}, flag_rows=3)
            self.assertTrue(la)
            self.assertTrue(ten.startswith("Nhiều hãng: Plexus Manufacturing"), ten)
            self.assertIn("Siemens Healthcare", ten)
            self.assertNotIn("bước", ten.lower())
            self.assertNotIn("Hãng sản xuất", ten)

    def test_dangling_label_helper(self):
        self.assertEqual(LABELS.strip_trailing_label("Plexus Manufacturing Sdn. Bhd. - Hãng sản xuất bước", "hang"), "Plexus Manufacturing Sdn. Bhd.")
        self.assertEqual(LABELS.strip_trailing_label("Hãng sản xuất Việt Nam", "hang"), "Hãng sản xuất Việt Nam")      # không phải đuôi nhãn trống

    # 4. ký tự phân cách thừa ở cuối mã đầu
    def test_trailing_separator_of_first_code_removed(self):
        self.assertEqual(self.model("44401-BA03/\n44401-BA13"), "44401-BA03 (+1 mã)")
        self.assertEqual(self.model("AB-12;\nAB-13"), "AB-12 (+1 mã)")
        self.assertEqual(self.model("XYZ-"), "XYZ")
        self.assertEqual(self.model("DRYVIEW DVB+"), "DRYVIEW DVB+")            # '+' cuối là một phần của mã


if __name__ == "__main__":
    unittest.main()


class NfcTests(unittest.TestCase):
    """Task 08/12: mọi cột hiển thị và tìm kiếm ở dạng NFC; bản bỏ dấu sinh từ chuỗi NFC."""
    NFD = unicodedata.normalize("NFD", "Dung dịch rửa vết thương Hà Nội ệ")
    EXTRA = "Vi ố\u0301ng thông trợ giúp"                  # chữ ô + dấu sắc + dấu sắc thừa: dấu thứ hai không ghép được vào chữ nào

    def test_to_nfc(self):
        self.assertNotEqual(self.NFD, unicodedata.normalize("NFC", self.NFD))
        self.assertEqual(D.to_nfc(self.NFD), unicodedata.normalize("NFC", self.NFD))
        self.assertIsNone(D.to_nfc(None))
        self.assertEqual(D.to_nfc("abc"), "abc")

    def test_search_text_is_nfc_even_from_nfd_and_double_accent_input(self):
        for raw in (self.NFD, self.EXTRA, "HÀ NỘI ệ".encode().decode(), unicodedata.normalize("NFD", "ĐỒNG PHỤC Ấ")):
            tim = D.search_text([raw, raw.upper()], RULES)
            self.assertTrue(unicodedata.is_normalized("NFC", tim), raw)
            self.assertTrue(all(unicodedata.is_normalized("NFC", s) for s in tim.split(" | ")))

    def test_plain_version_has_no_stray_combining_mark(self):
        plain = D.fold_plain(self.EXTRA)
        self.assertEqual(plain, "vi ong thong tro giup")                                   # dấu thừa bỏ hẳn
        self.assertFalse(any(unicodedata.combining(c) for c in plain))
        self.assertIn("vi ong thong tro giup", D.search_text([self.EXTRA], RULES).split(" | "))

    def test_plain_version_is_built_from_the_nfc_string(self):
        self.assertEqual(D.search_text([unicodedata.normalize("NFD", "Dung dịch rửa")], RULES), D.search_text(["Dung dịch rửa"], RULES))

    def test_display_name_and_search_columns_for_nfd_input(self):
        ten = D.finish_product_name(unicodedata.normalize("NFD", "Dung dịch rửa vết thương"), RULES)
        self.assertEqual(ten, "Dung dịch rửa vết thương")
        self.assertTrue(unicodedata.is_normalized("NFC", ten))
        ten, la = table({unicodedata.normalize("NFD", "Công ty Đại Việt"): 5}, key="k")
        self.assertTrue(unicodedata.is_normalized("NFC", ten))

    def test_model_display_and_search_for_nfd_input(self):
        shown, tim = D.model_fields(unicodedata.normalize("NFD", "Mã Ệ-12"), 0, LABELS, RULES, fx.split_model_codes)
        self.assertTrue(unicodedata.is_normalized("NFC", shown or ""))
        self.assertTrue(unicodedata.is_normalized("NFC", tim or ""))

    def test_old_fold_left_the_stray_mark_regression(self):
        self.assertFalse(unicodedata.is_normalized("NFC", D.fold(self.EXTRA)))        # lỗi gốc: bản bỏ dấu cũ không còn NFC
        self.assertTrue(unicodedata.is_normalized("NFC", D.fold_plain(self.EXTRA)))

    def test_normalize_display_columns_fixes_only_listed_columns_and_counts(self):
        con = duckdb.connect()
        nfd = unicodedata.normalize("NFD", "Rửa ệ")
        con.execute("create table d_hang(ten_hien_thi varchar, hang_tim_kiem varchar, ten_goc_pho_bien varchar)")
        con.execute("create table d_loai_hang(ten_loai_hang varchar)")
        con.execute("create table d_buyer(ma_cdt varchar, ten_don_vi varchar)")
        con.execute("insert into d_buyer values ('B1', ?)", [nfd])
        con.execute("create table d_product(ten_hien_thi varchar, model_hien_thi varchar, model_tim_kiem varchar, ten_tim_kiem_gold varchar, ten_thiet_bi varchar, model_goc varchar)")
        con.execute("insert into d_hang values (?, ?, ?)", [nfd, nfd, nfd])
        con.execute("insert into d_loai_hang values (?)", [nfd])
        con.execute("insert into d_product values (?, ?, ?, ?, ?, ?)", [nfd, nfd, None, nfd, nfd, nfd])
        changed = g.normalize_display_columns(con)
        self.assertEqual(changed["d_hang.ten_hien_thi"], 1)
        self.assertEqual(changed["d_product.model_tim_kiem"], 0)
        nfc = unicodedata.normalize("NFC", nfd)
        self.assertEqual(con.execute("select ten_hien_thi, hang_tim_kiem, ten_goc_pho_bien from d_hang").fetchone(), (nfc, nfc, nfd))        # cột gốc giữ nguyên
        self.assertEqual(con.execute("select ten_hien_thi, model_hien_thi, ten_tim_kiem_gold, ten_thiet_bi, model_goc from d_product").fetchone(), (nfc, nfc, nfc, nfd, nfd))
        self.assertEqual(con.execute("select ten_loai_hang from d_loai_hang").fetchone()[0], nfc)
        self.assertEqual(con.execute("select ma_cdt, ten_don_vi from d_buyer").fetchone(), ("B1", nfc))                                  # khóa không đổi
        self.assertEqual(sum(n for (n,) in con.execute("select n from d_nfc_stats").fetchall()), 7)
        self.assertEqual(sum(g.normalize_display_columns(con).values()), 0)                                                               # chạy lại: không còn gì để đổi


class SearchBudgetTests(unittest.TestCase):
    """08/12: biến thể gốc dài quá ngưỡng ký tự được cắt ở ranh giới từ và giữ phần đầu, không bị bỏ cả."""
    R = dict(RULES, toi_da_ky_tu_tim_kiem=100)

    def test_long_variant_is_cut_to_the_remaining_budget_at_a_word_boundary(self):
        shown = "Mã ngắn"
        raw = " ".join(f"tu{i:03d}" for i in range(60))                    # 60 từ x 6 ký tự = 359 ký tự
        tim = D.search_text([shown, raw], self.R)
        parts = tim.split(" | ")
        self.assertEqual(parts[0], "mã ngắn")
        cut = parts[1]
        self.assertTrue(raw.startswith(cut))                                # giữ phần ĐẦU
        self.assertLessEqual(len("mã ngắn") + 3 + len(cut) + 3, 100)       # trong ngưỡng của phần chữ thường
        self.assertTrue(cut.split()[-1] in raw.split())                     # từ cuối còn nguyên (không cắt giữa chữ)
        self.assertIn("tu000", tim)
        self.assertNotIn("tu059", tim)

    def test_first_part_is_never_cut(self):
        long_shown = "a " * 80
        self.assertEqual(D.search_text([long_shown], self.R).split(" | ")[0], long_shown.strip())

    def test_too_little_room_drops_the_variant(self):
        shown = "x" * 85
        self.assertEqual(D.search_text([shown, "y" * 200], self.R), shown)            # còn 100 - 88 - 3 = 9 < 20 ký tự

    def test_short_variants_unchanged(self):
        self.assertEqual(D.search_text(["Máy đo", "May do 2"], self.R), "máy đo | may do 2 | may do")

    def test_cut_log_records_over_budget_variants(self):
        D.CUT_LOG = []
        try:
            D.search_text(["a", "b " * 100], self.R)
            self.assertEqual(D.CUT_LOG, [(len(("b " * 100).strip()), 100 - 1 - 3 - 3)])
        finally:
            D.CUT_LOG = None
