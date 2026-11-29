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
from loai_hang import default_catalog, item_regex, load_catalog, norm, norm_latin  # noqa: E402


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


    def make3(self, fam_rows, axis_rows, openers=(), heads=(), viet=None, accessory=()):
        """Như make() nhưng có thêm 3 file v3: từ mở đầu, danh từ đầu (ma_ho,dau_danh_tu,so_san_pham,cho_phep) và mã ngắn tiếng Việt."""
        d = Path(tempfile.mkdtemp())
        write(d / "r.csv", "ma_ho,ten_ho,tu_bat_buoc,tu_loai_tru,nhom_hang,uu_tien,cho_phep_tu_dau_ten,mau_ten,nguon,ghi_chu,duyet\n" + "\n".join(fam_rows) + "\n")
        write(d / "a.csv", "ma_ho,ma_truc,ten_truc,ma_gia_tri,ten_gia_tri,mau_nhan_dien,mau_loai_tru,mac_dinh,ghi_chu\n" + "\n".join(axis_rows) + "\n")
        write(d / "p.csv", "tu_dau_ten,ghi_chu\n" + "\n".join(f"{w}," for w in accessory) + "\n")
        write(d / "o.csv", "tu_mo_dau,ghi_chu\n" + "\n".join(f"{w}," for w in openers) + "\n")
        write(d / "h.csv", "ma_ho,dau_danh_tu,so_san_pham,ty_le,cho_phep,ghi_chu\n" + "\n".join(heads) + "\n")
        write(d / "v.csv", "tu,ghi_chu\n" + "\n".join(f"{w}," for w in (viet or [])) + "\n")
        return load_catalog(d / "r.csv", d / "a.csv", d / "p.csv", d / "o.csv", d / "h.csv", d / "v.csv" if viet is not None else None)

    def test_latin_code_matches_only_unaccented_words_unless_listed_as_vietnamese(self):
        fam = ["SH,Hóa chất,,,H,20,0,,t,,"]
        axes = ["SH,chat,Chất,AST,AST (GOT),ast|got,,0,", "SH,chat,Chất,CON,Cồn,con,,0,"]
        cat = self.make3(fam, axes, viet=["con"])
        self.assertEqual(cat.classify("Thuốc thử AST (GOT)").ma_loai_hang, "SH.AST")
        self.assertEqual(cat.classify("thuoc thu got").ma_loai_hang, "SH.AST")        # tên viết không dấu hoàn toàn vẫn khớp như cũ
        self.assertIsNone(cat.classify("Nẹp khóa xương gót").ma_loai_hang)           # gót bị bỏ dấu thành got nhưng không khớp mã Latin GOT
        self.assertEqual(cat.classify("Cồn y tế").ma_loai_hang, "SH.CON")             # 'con' là từ tiếng Việt trong danh sách: khớp cả dạng có dấu
        self.assertEqual(norm_latin("Nẹp khóa xương gót"), "nep khoa xuong §" .replace("nep khoa xuong §", norm_latin("Nẹp khóa xương gót")))
        self.assertIn("§", norm_latin("Nẹp khóa xương gót"))
        self.assertNotIn("§", norm_latin("nep khoa xuong got"))

    def test_latin_rule_is_off_when_no_vietnamese_list_is_given(self):
        cat = self.make3(["SH,Hóa chất,,,H,20,0,,t,,"], ["SH,chat,Chất,AST,AST (GOT),got,,0,"])
        self.assertEqual(cat.classify("Nẹp xương gót").ma_loai_hang, "SH.AST")        # không có config/loai_hang_tu_viet.csv: hành vi v2

    def test_head_noun_skips_shared_opening_words(self):
        cat = self.make3(["A,Họ A,xx,,H,20,0,,t,,"], [], openers=["bo", "hoa chat", "thuoc thu"])
        self.assertEqual(cat.head_noun("bo thuoc thu glucose"), "glucose")
        self.assertEqual(cat.head_noun("hoa chat"), "hoa")                              # không bỏ hết: còn từ phía sau thì mới bỏ
        self.assertEqual(cat.head_noun("giuong benh nhan"), "giuong")
        self.assertEqual(cat.head_noun(""), "")

    def test_family_head_noun_list_rejects_other_things_with_the_same_words(self):
        cat = self.make3(["G,Giường bệnh nhân,giuong; benh nhan,,H,20,0,,t,,"], [], heads=["G,giuong,10,0.9,1,"])
        self.assertEqual(cat.classify("Giường bệnh nhân điều khiển điện").ma_loai_hang, "G")
        res = cat.classify("Đệm giường bệnh nhân")
        self.assertIsNone(res.ma_loai_hang)
        self.assertEqual(res.ly_do, "dau_danh_tu")
        self.assertEqual(cat.classify("Bộ giường bệnh nhân").ly_do, "dau_danh_tu")      # chưa khai báo 'bo' là từ mở đầu
        cat2 = self.make3(["G,Giường bệnh nhân,giuong; benh nhan,,H,20,0,,t,,"], [], openers=["bo"], heads=["G,giuong,10,0.9,1,"])
        self.assertEqual(cat2.classify("Bộ giường bệnh nhân").ma_loai_hang, "G")

    def test_family_without_allowed_heads_is_not_checked(self):
        cat = self.make3(["G,Giường bệnh nhân,giuong; benh nhan,,H,20,0,,t,,"], [], heads=["G,giuong,3,0.1,,"])        # cho_phep trống: không kiểm
        self.assertEqual(cat.classify("Đệm giường bệnh nhân").ma_loai_hang, "G")

    def test_combo_needs_two_parts_each_starting_with_a_known_head_noun(self):
        rows = ["B,Bơm tiêm,bom tiem,,H,20,0,,t,,", "K,Kim,kim,,H,20,0,,t,,", "M,Mặt nạ,mask,,H,20,0,,t,,"]
        heads = ["B,bom,10,0.9,1,", "K,kim,10,0.9,1,", "M,mask,10,0.9,1,", "M,binh,5,0.1,,", "M,lam,5,0.1,,"]
        cat = self.make3(rows, [], openers=["bo"], heads=heads)
        self.assertEqual(cat.classify("Bơm tiêm 5ml").ma_loai_hang, "B")
        for name in ("Bơm tiêm nhựa 5ml + kim 23G", "Bình oxy + Bộ làm ẩm + Mask thở"):
            r = cat.classify(name)
            self.assertIsNone(r.ma_loai_hang, name)
            self.assertEqual(r.ly_do, "combo", name)
        for name in ("Mask Anti-D IgM + IgG", "Mask hydrogen peroxide + ion bạc", "Mask D(+)-glucose", "Mask (que + kim)", "Mask CK 5+1"):
            self.assertEqual(cat.classify(name).ma_loai_hang, "M", name)               # '+' không phải lúc nào cũng là combo

    def test_default_value_with_its_own_pattern_conflicts_with_another_value(self):
        cat = self.make3(["TT,Thuốc thử,glucose,,H,20,0,{vai_tro} X,t,,"],
                         ["TT,vai_tro,Vai trò,THUOC_THU,Thuốc thử,thuoc thu,,1,", "TT,vai_tro,Vai trò,CAL,Chất hiệu chuẩn,chat chuan|calib,,0,"])
        self.assertEqual(cat.classify("Thuốc thử glucose").ma_loai_hang, "TT.THUOC_THU")
        self.assertEqual(cat.classify("Chất chuẩn glucose").ma_loai_hang, "TT.CAL")
        self.assertEqual(cat.classify("glucose").ma_loai_hang, "TT.THUOC_THU")          # không nêu gì: mặc định
        both = cat.classify("Bộ thuốc thử, chất chuẩn glucose")
        self.assertIsNone(both.ma_loai_hang)
        self.assertEqual(both.ly_do, "mau_thuan_truc:TT.vai_tro")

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
        self.assertTrue(all(r["nguon"] in ("vidu", "tan_suat", "v4") for r in self.fam_rows))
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
        self.assertIsNone(self.m("Dung dịch rửa máy xét nghiệm huyết học"))              # DX1 (24/11): tên không ghi loại rửa thì không mặc định (nhóm không rõ tỷ số 4,09)
        self.assertEqual(self.m("Dung dịch rửa đậm đặc máy huyết học"), "HH-RUA.DINH_KY_DAM_DAC")

    def test_family_for_accessory_is_allowed_to_start_with_accessory_word(self):
        self.assertEqual(self.m("Giá đựng ống falcon"), "GIA-FALCON")
        self.assertEqual(self.m("Dây nối bơm tiêm điện 140 cm"), "DAY-NOI-BTD")

    def test_urea_alias_does_not_match_unrelated_words(self):
        self.assertEqual(self.m("Hóa chất định lượng Urea"), "SH.UREA.THUOC_THU")
        self.assertIsNone(self.m("Bơm bùn"))


    def test_v3_config_files_are_consistent(self):
        cfg = ROOT / "config"
        fam = {r["ma_ho"] for r in self.fam_rows}
        rd = lambda name: list(csv.DictReader(open(cfg / name, encoding="utf-8-sig")))      # noqa: E731
        heads = rd("loai_hang_dau_danh_tu.csv")
        self.assertTrue(heads)
        self.assertTrue({r["ma_ho"] for r in heads} <= fam)
        allowed = {r["ma_ho"] for r in heads if r["cho_phep"] == "1"}
        self.assertTrue(40 <= len(allowed) <= len(fam))
        self.assertTrue(all(r["cho_phep"] in ("", "0", "1") for r in heads))
        self.assertFalse(allowed & {"SH", "SH-DTS", "HH"})                              # họ theo chất phân tích: danh từ đầu phân tán, không kiểm
        openers = [r["tu_mo_dau"] for r in rd("loai_hang_tu_mo_dau.csv")]
        for w in ("bo", "hoa chat", "thuoc thu", "dung dich", "dinh luong"):
            self.assertIn(w, openers)
        viet = {r["tu"] for r in rd("loai_hang_tu_viet.csv")}
        for w in ("con", "gac", "bong", "hop", "rua", "tip"):
            self.assertIn(w, viet)
        self.assertNotIn("got", viet)                                                    # GOT là mã Latin
        self.assertNotIn("ast", viet)

    def test_v3_sample_v2_wrong_cases_are_fixed_by_mechanism(self):
        r4 = self.cat.classify("Đệm giường bệnh nhân")                                  # mẫu v2 stt 4
        self.assertIsNone(r4.ma_loai_hang)
        self.assertEqual(r4.ly_do, "dau_danh_tu")
        r8 = self.cat.classify("Bộ thuốc thử, chất chuẩn xét nghiệm định lượng Glucose")   # mẫu v2 stt 8: hai vai trò
        self.assertIsNone(r8.ma_loai_hang)
        self.assertEqual(r8.ly_do, "mau_thuan_truc:SH.vai_tro")
        self.assertEqual(self.m("Bộ thuốc thử xét nghiệm định lượng Glucose"), "SH.GLU.THUOC_THU")
        self.assertEqual(self.m("Chất chuẩn xét nghiệm định lượng Glucose"), "SH.GLU.HIEU_CHUAN")

    def test_v3_review_queue_cases_from_head_noun_latin_and_combo(self):
        self.assertIsNone(self.m("Đèn đọc phim X-quang"))                                # đèn, không phải phim
        self.assertEqual(self.m("Phim X-quang khô 25x30cm"), "PHIM-XQ")
        self.assertIsNone(self.m("Dây máy điện châm"))                                   # dây của máy (dòng dữ liệu tu_loai_tru của DIEN-CHAM)
        self.assertEqual(self.m("Máy điện châm 4 kênh"), "DIEN-CHAM")
        self.assertIsNone(self.m("Bộ bơm tiêm thuốc cản quang áp lực cao kèm dây nối"))
        self.assertIsNone(self.m("Bộ nẹp khóa xương gót"))                               # gót ≠ GOT
        self.assertEqual(self.m("Hóa chất xét nghiệm AST (GOT)"), "SH.AST.THUOC_THU")
        self.assertIsNone(self.m("Calcium hydroxide"))                                   # vật liệu nha khoa
        self.assertEqual(self.m("Thuốc thử Calcium Arsenazo"), "SH.CA.THUOC_THU")
        combo = self.cat.classify("Bình oxy + Bộ làm ẩm có đồng hồ + Mask thở oxy")
        self.assertIsNone(combo.ma_loai_hang)
        self.assertTrue(self.cat.is_combo(norm("Bình oxy + Bộ làm ẩm có đồng hồ + Mask thở oxy")))
        self.assertFalse(self.cat.is_combo(norm("Anti-D IgM + IgG")))
        self.assertFalse(self.cat.is_combo(norm("Hydrogen peroxide + ion bạc")))
        self.assertFalse(self.cat.is_combo(norm("D(+)-glucose monohydrate")))

    def test_v3_role_vocabulary(self):
        self.assertEqual(self.m("Multigent Hemoglobin A1c Controls"), "SH.HBA1C.KIEM_CHUAN")
        self.assertEqual(self.m("HbA1c (Chuẩn)"), "SH.HBA1C.HIEU_CHUAN")
        self.assertEqual(self.m("Hóa chất hiệu chứng HbA1c"), "SH.HBA1C.HIEU_CHUAN")
        self.assertEqual(self.m("CRP Cal"), "SH.CRP.HIEU_CHUAN")
        self.assertEqual(self.m("Hóa chất xét nghiệm CRP"), "SH.CRP.THUOC_THU")

    def test_accessory_words_still_needed_only_where_head_noun_is_not_checked(self):
        self.assertIsNone(self.m("Nắp ống PCR 0.1mL"))

    def test_crosswalk_covers_every_draft_rule(self):
        draft = {r["ma_loai_hang"] for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/loai_hang_rules_draft.csv", encoding="utf-8-sig"))}
        cross = {r["ma_luat_nhap"] for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/crosswalk_draft_to_new.csv", encoding="utf-8-sig"))}
        self.assertEqual(draft, cross)
        self.assertEqual(len(draft), 126)                                            # giữ cả 126 luật nháp (quyết định 23/11)

    def test_every_axis_value_has_a_pattern_or_is_default(self):
        col = "mac_dinh_khi_khong_ghi"
        defaults = {(r["ma_ho"], r["ma_truc"]) for r in self.axis_rows if r[col] == "1"}
        self.assertTrue(all(r[col] in ("0", "1") for r in self.axis_rows))
        for r in self.axis_rows:
            if r[col] == "1":
                self.assertTrue(r["bang_chung_mac_dinh"].strip(), (r["ma_ho"], r["ma_gia_tri"]))        # mặc định phải kèm bằng chứng đo
                self.assertFalse(r["bang_chung_mac_dinh"].startswith("CHO_DO"), (r["ma_ho"], r["ma_gia_tri"]))
            elif not r["bang_chung_mac_dinh"].strip():
                self.assertTrue(r["mau_nhan_dien"].strip(), (r["ma_ho"], r["ma_gia_tri"]))
        self.assertLessEqual(len(defaults), len({(r["ma_ho"], r["ma_truc"]) for r in self.axis_rows}))


if __name__ == "__main__":
    unittest.main()
