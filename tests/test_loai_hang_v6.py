"""Test cơ chế loại hàng v6 (29/11): danh sách nhiều chất theo cấu trúc, tách 'Cal' dính CamelCase, danh từ đầu bị chặn theo họ, loại trừ 'khí máu' của bơm tiêm, bỏ 'catheter' trực tiếp của KIM-LUON.
Dùng cấu hình thật của config/ (đọc). Tên là các mẫu của reports/loai_hang_v1/sample_to_review_v5_claude.csv và ca đối chứng.
Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_loai_hang_v6 -v"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import loai_hang as L  # noqa: E402


class V6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = L.default_catalog(ROOT)

    def code(self, name):
        return self.cat.classify(name).ma_loai_hang

    # ---- 1. danh sách nhiều chất theo cấu trúc
    def test_list_without_colon_with_unknown_substances_is_multi(self):
        self.assertTrue(self.code("Hóa chất kiểm chuẩn Iron, Calcium và Cholinesterase mức bình thường").startswith("SH-DTS.KIEM_CHUAN"))     # mẫu 2: Iron, Cholinesterase ngoài từ điển

    def test_list_after_colon_with_dotted_item_is_multi(self):
        self.assertTrue(self.code("Chất hiệu chuẩn xét nghiệm sinh hóa đặc biệt: Amylase, Lac, P.Amy").startswith("SH-DTS.HIEU_CHUAN"))        # mẫu 6: 'P.Amy' không phải mã ngắn

    def test_slash_separator(self):
        self.assertTrue(self.code("Chất kiểm chuẩn ASO/CRP/RF mức cao").startswith("SH-DTS.KIEM_CHUAN"))

    def test_single_substance_not_multi(self):
        self.assertEqual(self.code("Chất hiệu chuẩn xét nghiệm Glucose"), "SH.GLU.HIEU_CHUAN")
        self.assertEqual(self.code("Chất hiệu chuẩn xét nghiệm Cholesterol toàn phần"), "SH.CHOL.HIEU_CHUAN")

    def test_non_substance_items_are_not_counted(self):
        for name in ("Chất kiểm chuẩn Glucose, hộp 4 lọ", "Chất hiệu chuẩn xét nghiệm Glucose trong huyết thanh và huyết tương", "Chất kiểm chuẩn Glucose mức 1, mức 2"):
            self.assertFalse((self.code(name) or "").startswith("SH-DTS"), name)          # mức, hộp, loại mẫu không phải chất

    def test_same_substance_synonyms_count_once(self):
        self.assertFalse((self.code("Chất hiệu chuẩn CRP/CRP-hs") or "").startswith("SH-DTS"))                                             # cùng một chất

    def test_reagent_with_list_is_not_forced_to_multi_parameter(self):
        self.assertFalse((self.code("Thuốc thử xét nghiệm Glucose, Cholesterol") or "").startswith("SH-DTS"))                             # chỉ vai trò hiệu chuẩn/kiểm chuẩn chuyển họ

    def test_feature_switch_restores_v5(self):
        L.FEATURES["nhieu_chat_cau_truc"] = False
        try:
            self.assertFalse((self.code("Hóa chất kiểm chuẩn Iron, Calcium và Cholinesterase mức bình thường") or "").startswith("SH-DTS"))
        finally:
            L.FEATURES["nhieu_chat_cau_truc"] = True

    # ---- 2. 'Cal' dính CamelCase
    def test_trucal_is_calibrator(self):
        self.assertEqual(self.code("TruCal Albumin U/CSF"), "SH.ALB.HIEU_CHUAN.DNT")                                                        # mẫu 17

    def test_split_camel_only_touches_camel_case(self):
        self.assertEqual(self.cat.split_camel("TruCal Albumin"), "Tru Cal Albumin")
        self.assertEqual(self.cat.split_camel("CalSet IgE"), "Cal Set IgE")
        for name in ("Hóa chất xét nghiệm Calcium", "Medical gloves", "Giấy decal", "Calci clorid", "Clinical chemistry", "MEDICAL", "Local anesthetic", "AUTOCAL H"):
            self.assertEqual(self.cat.split_camel(name), name, name)

    def test_calcium_reagent_unchanged(self):
        self.assertEqual(self.code("Hóa chất xét nghiệm Calcium"), "SH.CA.THUOC_THU")

    # ---- 3. danh từ đầu bị chặn
    def test_tube_is_not_reagent(self):
        self.assertFalse((self.code("Ống nghiệm đựng mẫu nước tiểu cho máy Alt") or "").startswith("SH"))                                  # mẫu 30
        self.assertFalse((self.code("Ống nghiệm Glucose") or "").startswith("SH"))

    def test_reagent_for_machine_still_assigned(self):
        self.assertEqual(self.code("Thuốc thử xét nghiệm Glucose"), "SH.GLU.THUOC_THU")
        self.assertEqual(self.code("Thuốc thử xét nghiệm định lượng ALT"), "SH.ALT.THUOC_THU")

    def test_head_block_scoped_to_listed_family(self):
        self.assertTrue(self.cat.head_blocked("SH", "ong nghiem glucose"))
        self.assertFalse(self.cat.head_blocked("SH", "thuoc thu glucose"))
        self.assertFalse(self.cat.head_blocked("ONG-NGHIEM", "ong nghiem glucose"))

    # ---- 4. bơm tiêm khí máu; 5. catheter
    def test_blood_gas_syringe_excluded_from_bt(self):
        self.assertIsNone(self.code("Bơm tiêm 3ml chuyên dùng lấy khí máu"))                                                               # mẫu 5
        self.assertEqual(self.code("Bơm tiêm 3ml"), "BT.3")

    def test_catheter_head_not_declared_for_kim_luon(self):
        heads = {" ".join(h) for h in self.cat.heads.get("KIM-LUON", ())}
        self.assertNotIn("catheter", heads)
        self.assertIsNone(self.code("Bộ catheter tĩnh mạch trung tâm"))

    def test_thanh_still_in_quick_test_group(self):
        self.assertIn(("thanh",), self.cat.head_groups["test_nhanh"])

    # ---- cấu hình
    def test_new_config_files_load(self):
        self.assertIn("muc", self.cat.not_substance)
        self.assertEqual(self.cat.camel_cues, ["cal"])
        self.assertIn("SH", self.cat.blocked_heads)

    def test_old_calls_without_new_paths_still_work(self):
        cfg = ROOT / "config"
        cat = L.load_catalog(cfg / "loai_hang_rules.csv", cfg / "loai_hang_truc.csv", cfg / "loai_hang_phu_kien.csv")
        self.assertEqual(cat.not_substance, frozenset())
        self.assertEqual(cat.split_camel("TruCal"), "TruCal")


if __name__ == "__main__":
    unittest.main()
