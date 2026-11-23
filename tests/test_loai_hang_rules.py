"""Kiểm tra bộ luật loại hàng dạng HỌ + TRỤC (config/loai_hang_*.csv) và bộ máy src/loai_hang.py.
Tên sản phẩm làm ví dụ lấy từ dữ liệu thật (Silver 23/11) hoặc từ mẫu soát v1; luật là bản chờ chủ dự án duyệt.
Chạy: PYTHONPATH=src python -m unittest tests.test_loai_hang_rules -v"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from loai_hang import default_catalog, item_regex, load_catalog, norm  # noqa: E402


def write(path, text):
    path.write_text(text, encoding="utf-8")


class NormTests(unittest.TestCase):
    def test_accents_and_units(self):
        self.assertEqual(norm("Đầu típ 10 µL có lọc"), "dau tip 10ul co loc")
        self.assertEqual(norm("Bơm tiêm 10 ml"), "bom tiem 10ml")
        self.assertEqual(norm(None), "")

    def test_item_boundaries(self):
        r = item_regex("5ml")
        self.assertTrue(r.search(norm("Bơm tiêm 5ml")))
        self.assertTrue(r.search(norm("Bơm tiêm 5 ml")))
        self.assertFalse(r.search(norm("Bơm tiêm 15ml")))
        self.assertFalse(r.search(norm("Ống 0.5ml")))
        self.assertFalse(item_regex("anti a").search("anti ab"))
        self.assertTrue(item_regex("anti a|anti-a").search("huyet thanh anti-a"))

    def test_raw_regex_item(self):
        r = item_regex("re:(?<!khong )tiet trung")
        self.assertTrue(r.search("gang phau thuat tiet trung"))
        self.assertFalse(r.search("gang tay khong tiet trung"))


class MechanismTests(unittest.TestCase):
    """Cơ chế chung trên bộ cấu hình NHỎ TỰ TẠO: không phụ thuộc luật thật."""

    def make(self, fam_rows, axis_rows, accessory=("nap", "gia dung")):
        d = Path(tempfile.mkdtemp())
        head = "ma_ho,ten_ho,tu_bat_buoc,tu_loai_tru,nhom_hang,uu_tien,cho_phep_tu_dau_ten,mau_ten,nguon,ghi_chu,duyet\n"
        write(d / "r.csv", head + "\n".join(fam_rows) + "\n")
        write(d / "a.csv", "ma_ho,ma_truc,ten_truc,ma_gia_tri,ten_gia_tri,mau_nhan_dien,mau_loai_tru,mac_dinh,ghi_chu\n" + "\n".join(axis_rows) + "\n")
        write(d / "p.csv", "tu_dau_ten,ghi_chu\n" + "\n".join(f"{w}," for w in accessory) + "\n")
        return load_catalog(d / "r.csv", d / "a.csv", d / "p.csv")

    def test_all_axes_must_be_recognised_exactly_once(self):
        cat = self.make(["NC,Nước cất,nuoc cat,,H,20,0,Nước cất {so_lan} lần,t,,"],
                        ["NC,so_lan,Số lần,1,1,1 lan,,0,", "NC,so_lan,Số lần,2,2,2 lan,,0,"])
        self.assertEqual(cat.classify("Nước cất 1 lần").ma_loai_hang, "NC.1")
        self.assertEqual(cat.classify("Nước cất 2 lần").ma_loai_hang, "NC.2")
        self.assertEqual(cat.classify("Nước cất 2 lần").ten_loai_hang, "Nước cất 2 lần")
        none = cat.classify("Nước cất")
        self.assertIsNone(none.ma_loai_hang)                                        # thiếu trục: không gán
        self.assertEqual(none.ly_do, "thieu_truc:NC.so_lan")
        both = cat.classify("Nước cất 1 lần hoặc 2 lần")
        self.assertIsNone(both.ma_loai_hang)                                        # mâu thuẫn: không gán
        self.assertEqual(both.ly_do, "mau_thuan_truc:NC.so_lan")

    def test_default_value_used_when_no_other_value_matches(self):
        cat = self.make(["TT,Thuốc thử,thuoc thu,,H,20,0,{vai_tro} X,t,,"],
                        ["TT,vai_tro,Vai trò,THUOC_THU,Thuốc thử,,,1,", "TT,vai_tro,Vai trò,CAL,Chất hiệu chuẩn,calib,,0,"])
        self.assertEqual(cat.classify("Thuốc thử X").ma_loai_hang, "TT.THUOC_THU")
        self.assertEqual(cat.classify("Thuốc thử X calib").ma_loai_hang, "TT.CAL")

    def test_accessory_noun_blocks_main_product_rule(self):
        cat = self.make(["ONG,Ống PCR,ong pcr,,H,20,0,,t,,"], [])
        self.assertEqual(cat.classify("Ống PCR 0.1ml").ma_loai_hang, "ONG")
        res = cat.classify("Nắp ống PCR 0.1mL")                                     # danh từ chính là 'nắp'
        self.assertIsNone(res.ma_loai_hang)
        self.assertEqual(res.ly_do, "phu_kien")
        self.assertIsNone(cat.classify("Giá đựng ống PCR").ma_loai_hang)

    def test_family_may_allow_accessory_head_noun(self):
        cat = self.make(["GIA,Giá đựng ống falcon,gia; falcon,,H,20,1,,t,,"], [])
        self.assertEqual(cat.classify("Giá đựng ống falcon 50ml").ma_loai_hang, "GIA")

    def test_priority_then_ambiguity(self):
        cat = self.make(["A,Họ A,xx,,H,10,0,,t,,", "B,Họ B,xx,,H,20,0,,t,,", "C,Họ C,yy,,H,20,0,,t,,", "D,Họ D,yy,,H,20,0,,t,,"], [])
        self.assertEqual(cat.classify("xx").ma_loai_hang, "A")                       # ưu tiên nhỏ thắng
        self.assertEqual(cat.classify("yy").ly_do, "nhieu_ho")                        # cùng ưu tiên, khác loại: không gán

    def test_value_without_pattern_is_a_config_error(self):
        with self.assertRaises(ValueError):
            self.make(["X,Họ X,x,,H,20,0,,t,,"], ["X,a,Trục,V1,Giá trị 1,,,0,"])

    def test_axis_for_unknown_family_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(["X,Họ X,x,,H,20,0,,t,,"], ["Y,a,Trục,V1,Giá trị 1,v1,,0,"])


class ConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = default_catalog(ROOT)
        cfg = ROOT / "config"
        with open(cfg / "loai_hang_rules.csv", encoding="utf-8-sig", newline="") as f:
            cls.fam_rows = list(csv.DictReader(f))
        with open(cfg / "loai_hang_truc.csv", encoding="utf-8-sig", newline="") as f:
            cls.axis_rows = list(csv.DictReader(f))

    def m(self, name):
        return self.cat.classify(name).ma_loai_hang

    def test_config_shape(self):
        codes = [r["ma_ho"] for r in self.fam_rows]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(60 <= len(codes) <= 80, len(codes))
        self.assertTrue(all(r["duyet"] == "" for r in self.fam_rows))               # chờ chủ dự án duyệt
        self.assertTrue(all(r["nguon"] in ("vidu", "tan_suat") for r in self.fam_rows))
        self.assertTrue(all(r["uu_tien"].isdigit() for r in self.fam_rows))

    def test_three_wrong_pairs_of_sample_v1_are_fixed_by_mechanism(self):
        self.assertEqual(self.m("Nước cất 1 lần"), "NUOCCAT.1")                     # trước: lẫn vào luật 'Nước cất 2 lần'
        self.assertEqual(self.m("Nước cất 2 lần"), "NUOCCAT.2")
        self.assertIsNone(self.m("Nước cất"))
        self.assertEqual(self.m("Test xét nghiệm nhanh kháng nguyên kháng Dengue"), "TN-DENGUE.KHANG_NGUYEN")
        self.assertEqual(self.m("Khay thử xét nghiệm định tính kháng thể IgG/IgM của virus Dengue"), "TN-DENGUE.KHANG_THE")
        self.assertIsNone(self.m("Test nhanh chẩn đoán sốt xuất huyết"))            # không nêu mục tiêu: không gán
        self.assertEqual(self.m("Ống PCR 0.1ml"), "PCR-ONG.0.1")
        self.assertIsNone(self.m("Nắp ống PCR 0.1mL"))                              # trước: 'Ống PCR 0,1 ml'

    def test_ivd_roles_are_separate_loai_hang(self):
        self.assertEqual(self.m("Cholesterol"), "SH.CHOL.THUOC_THU")
        self.assertEqual(self.m("Hóa chất xét nghiệm HDL-Cholesterol"), "SH.HDL.THUOC_THU")
        self.assertEqual(self.m("LDL Cholesterol"), "SH.LDL.THUOC_THU")
        self.assertEqual(self.m("Chất hiệu chuẩn xét nghiệm HDL-Cholesterol"), "SH.HDL.HIEU_CHUAN")
        self.assertEqual(self.m("Chất kiểm chuẩn Cholesterol"), "SH.CHOL.KIEM_CHUAN")
        self.assertEqual(self.m("Thuốc thử xét nghiệm định lượng Triglycerides (Liquid)"), "SH.TRIG.THUOC_THU")

    def test_multi_analyte_calibrator_vs_unlisted_analyte(self):
        self.assertEqual(self.m("Chất hiệu chuẩn sinh hóa đa thông số"), "SH-DTS.HIEU_CHUAN.DA_THONG_SO")
        self.assertEqual(self.m("Hóa chất nội kiểm sinh hóa mức 2"), "SH-DTS.KIEM_CHUAN.DA_THONG_SO")      # không nêu chất phân tích
        self.assertIsNone(self.m("Chất chuẩn Free T4"))                                                    # chất chưa có luật thuốc thử: không gán

    def test_sizes_are_separate_loai_hang(self):
        self.assertEqual(self.m("Bơm tiêm 5ml"), "BT.5")
        self.assertEqual(self.m("Bơm tiêm 10ml"), "BT.10")
        self.assertIsNone(self.m("Bơm tiêm 1ml, 3ml, 5ml, 10ml"))                   # liệt kê nhiều cỡ: không gán
        self.assertEqual(self.m("Kim luồn tĩnh mạch 24G"), "KIM-LUON.24G")
        self.assertEqual(self.m("Đầu típ 200µL có lọc tiệt trùng"), "TIP-LOC.200")
        self.assertEqual(self.m("Đầu típ 10µL có lọc tiệt trùng"), "TIP-LOC.10")

    def test_gloves_sterile_vs_examination(self):
        self.assertEqual(self.m("Găng tay phẫu thuật tiệt trùng"), "GT.PHAU_THUAT")
        self.assertEqual(self.m("Găng tay không tiệt trùng"), "GT.KHAM")
        self.assertEqual(self.m("Găng tay chăm sóc không bột tan"), "GT.KHAM")        # chủ dự án duyệt: găng khám
        self.assertEqual(self.m("Găng mổ vô trùng không bột tan"), "GT.PHAU_THUAT")

    def test_bed_cabinet_and_stretcher(self):
        self.assertEqual(self.m("Giường bệnh nhân"), "GIUONG-BN")
        self.assertEqual(self.m("Tủ đầu giường"), "TU-DAUGIUONG")
        self.assertEqual(self.m("Xe đẩy bệnh nhân nằm"), "XE-DAY.NAM")
        self.assertIsNone(self.m("Băng cá nhân"))

    def test_hematology_roles(self):
        self.assertEqual(self.m("Dung dịch pha loãng dùng cho máy huyết học"), "HH.PHA_LOANG")
        self.assertEqual(self.m("Hóa chất ly giải hồng cầu dùng cho máy phân tích huyết học"), "HH.LY_GIAI")
        self.assertEqual(self.m("Dung dịch rửa máy xét nghiệm huyết học"), "HH.RUA")

    def test_family_for_accessory_is_allowed_to_start_with_accessory_word(self):
        self.assertEqual(self.m("Giá đựng ống falcon"), "GIA-FALCON")
        self.assertEqual(self.m("Dây nối bơm tiêm điện 140 cm"), "DAY-NOI-BTD")

    def test_urea_alias_does_not_match_unrelated_words(self):
        self.assertEqual(self.m("Hóa chất định lượng Urea"), "SH.UREA.THUOC_THU")
        self.assertIsNone(self.m("Bơm bùn"))

    def test_crosswalk_covers_every_draft_rule(self):
        draft = {r["ma_loai_hang"] for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/loai_hang_rules_draft.csv", encoding="utf-8-sig"))}
        cross = {r["ma_luat_nhap"] for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/crosswalk_draft_to_new.csv", encoding="utf-8-sig"))}
        self.assertEqual(draft, cross)
        self.assertEqual(len(draft), 126)                                            # giữ cả 126 luật nháp (quyết định 23/11)

    def test_every_axis_value_has_a_pattern_or_is_default(self):
        defaults = {(r["ma_ho"], r["ma_truc"]) for r in self.axis_rows if r["mac_dinh"] == "1"}
        self.assertTrue(all(r["mac_dinh"] in ("0", "1") for r in self.axis_rows))
        for r in self.axis_rows:
            if r["mac_dinh"] != "1":
                self.assertTrue(r["mau_nhan_dien"].strip(), (r["ma_ho"], r["ma_gia_tri"]))
        self.assertLessEqual(len(defaults), len({(r["ma_ho"], r["ma_truc"]) for r in self.axis_rows}))


if __name__ == "__main__":
    unittest.main()
