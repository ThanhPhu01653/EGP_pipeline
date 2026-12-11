"""Kiểm tra các cơ chế chung của loại hàng v4/v5 (src/loai_hang.py) trên bộ cấu hình NHỎ TỰ TẠO, và các ca sai của mẫu soát v4 trên config thật.
Chạy: PYTHONPATH=src python -m unittest tests.test_loai_hang_v4 -v"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from loai_hang import default_catalog, edit_within_one, load_catalog, norm  # noqa: E402

FAM_HEAD = "ma_ho,ten_ho,tu_bat_buoc,tu_loai_tru,nhom_hang,uu_tien,cho_phep_tu_dau_ten,mau_ten,nguon,ghi_chu,duyet,linh_vuc,nhom_dau_danh_tu\n"
AXIS_HEAD = "ma_ho,ma_truc,ten_truc,ma_gia_tri,ten_gia_tri,mau_nhan_dien,mau_loai_tru,mac_dinh_khi_khong_ghi,bang_chung_mac_dinh,an_khi_mac_dinh,khi_nhieu_gia_tri,ghi_chu\n"


def make(fams, axes, heads=(), openers=(), neg=(), groups=(), domains=(), multi=(), common=None):
    d = Path(tempfile.mkdtemp())

    def w(name, text):
        (d / name).write_text(text, encoding="utf-8")
        return d / name
    r = w("r.csv", FAM_HEAD + "\n".join(fams) + "\n")
    a = w("a.csv", AXIS_HEAD + "\n".join(axes) + "\n")
    p = w("p.csv", "tu_dau_ten,ghi_chu\nnap,\n")
    o = w("o.csv", "tu_mo_dau\n" + "\n".join(openers) + "\n")
    h = w("h.csv", "ma_ho,dau_danh_tu,so_san_pham,ty_le,cho_phep,ghi_chu\n" + "\n".join(heads) + "\n")
    v = w("v.csv", "tu,ghi_chu\n")
    n = w("n.csv", "tu_phu_dinh,ghi_chu\n" + "\n".join(f"{x}," for x in neg) + "\n")
    g = w("g.csv", "nhom,dau_danh_tu,ghi_chu\n" + "\n".join(groups) + "\n")
    dm = w("d.csv", "linh_vuc,dau_hieu,ghi_chu\n" + "\n".join(domains) + "\n")
    m = w("m.csv", "ma_ho,truc_chat,truc_vai_tro,vai_tro,hanh_dong,ho_dich,gan_truc_dich,ghi_chu\n" + "\n".join(multi) + "\n")
    c = w("c.csv", "tu,so_san_pham,nguon\n" + "\n".join(f"{x},10,t" for x in common) + "\n") if common is not None else None
    return load_catalog(r, a, p, o, h, v, n, g, dm, m, c)


class NegationRangeChainTests(unittest.TestCase):
    def test_negation_word_blocks_the_following_pattern(self):
        fam = ["T,Típ,tip,,H,20,0,Típ {loc},t,,,,"]
        axes = ["T,loc,Lọc,CO,có lọc,filter,,0,,0,,", "T,loc,Lọc,KHONG,không lọc,khong loc|khong filter,,0,,0,,"]
        cat = make(fam, axes, neg=["khong", "chua"])
        self.assertEqual(cat.classify("Tip filter 10ul").ma_loai_hang, "T.CO")
        self.assertEqual(cat.classify("Tip không filter 10ul").ma_loai_hang, "T.KHONG")          # 'không filter' phủ định CO, KHONG khớp
        # không nạp từ phủ định: CO ('filter') và KHONG ('khong filter') cùng khớp; v7 khớp cụm dài nhất: 'khong filter' chứa 'filter' nên KHONG thắng (trước v7: mâu thuẫn)
        self.assertEqual(make(fam, axes).classify("Tip không filter").ma_loai_hang, "T.KHONG")

    def test_chua_is_a_negation_word_in_real_config(self):
        words = {r["tu_phu_dinh"] for r in csv.DictReader(open(ROOT / "config" / "loai_hang_phu_dinh.csv", encoding="utf-8-sig"))}
        self.assertTrue({"khong", "non", "without", "khong co", "chua"} <= words)

    def test_range_of_values_is_two_values(self):
        fam = ["T,Típ,tip,,H,20,0,Típ {co},t,,,,"]
        axes = ["T,co,Cỡ,A,0.1ml,0.1ml,,0,,0,,", "T,co,Cỡ,B,0.2ml,0.2ml,,0,,0,,"]
        cat = make(fam, axes)
        self.assertEqual(cat.classify("Tip 0.1ml").ma_loai_hang, "T.A")
        res = cat.classify("Tip 0.1-0.2ml")
        self.assertIsNone(res.ma_loai_hang)
        self.assertEqual(res.ly_do, "mau_thuan_truc:T.co")

    def test_long_hyphen_chain_is_one_word(self):
        fam = ["S,Hóa chất,hoa chat,,H,20,0,{chat},t,,,,"]
        axes = ["S,chat,Chất,GLU,Glucose,glucose,,0,,0,,"]
        cat = make(fam, axes)
        self.assertEqual(cat.classify("Hóa chất glucose").ma_loai_hang, "S.GLU")
        self.assertIsNone(cat.classify("Hóa chất glucose-6-phosphate").ma_loai_hang)
        self.assertEqual(cat.classify("Hóa chất glucose-oxidase").ma_loai_hang, "S.GLU")        # chuỗi 2 đoạn: không phải cụm dài


class HeadToleranceTests(unittest.TestCase):
    FAM = ["N,Nhóm máu,anti,,H,20,0,,t,,,,", "TN,Test nhanh,nhanh,,H,20,0,,t,,,,"]
    HEADS = ["N,nhom,100,0.9,1,", "TN,test,100,0.9,1,", "TN,canula,50,0.9,1,"]
    COMMON = ["nhóm", "nhuộm", "định", "đinh", "test", "canula", "khẩu"]

    def cat(self, common):
        return make(self.FAM, [], heads=self.HEADS, common=common)

    def test_edit_within_one(self):
        self.assertTrue(edit_within_one("canul", "canula"))
        self.assertTrue(edit_within_one("tess", "test"))
        self.assertTrue(edit_within_one("nhuom", "nhom"))                              # trên dạng bỏ dấu chỉ cách 1 ký tự: đó là lý do phải so trên dạng có dấu
        self.assertFalse(edit_within_one("tert", "tesst"))

    def test_rare_typo_is_allowed(self):
        c = self.cat(self.COMMON)
        self.assertEqual(c.head_allowed("TN", "tess nhanh hiv", "Tess nhanh HIV"), (True, "dung_sai:test:tess"))
        self.assertEqual(c.head_allowed("TN", "canul tho oxy", "Canul thở oxy"), (True, "dung_sai:canula:canul"))
        self.assertEqual(c.head_allowed("TN", "test nhanh", "Test nhanh"), (True, "dung"))

    def test_common_real_word_is_not_a_typo(self):
        c = self.cat(self.COMMON + ["nhớm", "khẩu"])
        self.assertFalse(c.head_allowed("N", "nhuom anti", "Nhuộm anti")[0])      # nhuộm ≠ nhóm: phổ biến, và khác dạng có dấu 2 ký tự
        self.assertEqual(c.head_allowed("N", "nhom anti", "Nhóm anti"), (True, "dung"))

    def test_comparison_uses_accented_form(self):
        # 'dinh' (không dấu) ~ 'tinh' chỉ 1 ký tự; nhưng 'tính'/'định' có dấu thì cách xa: từ hiếm 'bình' (b-ì-n-h) so với 'định' là 2 sửa
        c = make(["N,Họ,anti,,H,20,0,,t,,,,"], [], heads=["N,dinh,10,0.9,1,"], common=["định", "đinh"])
        self.assertTrue(c.head_allowed("N", "dinh anti", "Đinh anti")[0])
        self.assertFalse(c.head_allowed("N", "binh anti", "Bình anti")[0])        # bình vs định: 2 sửa trên dạng có dấu
        self.assertTrue(c.head_allowed("N", "ddinh anti", "dđịnh anti")[0])       # lỗi gõ thật: 1 sửa so với 'định'

    def test_common_word_never_gets_tolerance_even_if_one_edit_away(self):
        c = self.cat(self.COMMON + ["tesr"])
        self.assertFalse(c.head_allowed("TN", "tesr nhanh", "Tesr nhanh")[0])

    def test_no_common_list_means_no_tolerance(self):
        c = self.cat(None)
        self.assertFalse(c.head_allowed("TN", "tess nhanh", "Tess nhanh")[0])
        self.assertFalse(self.cat(self.COMMON).head_allowed("TN", "tess nhanh")[0])   # không có tên còn dấu: không dung sai


class MultiValueAxisTests(unittest.TestCase):
    FAM = ["S,Hóa chất,hoa chat,,H,20,0,{mau},t,,,,"]

    def axes(self, flag):
        return ["S,mau,Mẫu,HT,huyết thanh,huyet thanh|huyet tuong,,1,đo thật,1," + flag + ",",
                "S,mau,Mẫu,NIEU,nước tiểu,nuoc tieu|urine,,0,,0,,", "S,mau,Mẫu,DNT,dịch não tủy,dich nao tuy,,0,,0,,"]

    def test_two_sample_types_use_default_when_declared(self):
        cat = make(self.FAM, self.axes("mac_dinh"))
        self.assertEqual(cat.classify("Hóa chất nước tiểu").ma_loai_hang, "S.NIEU")
        self.assertEqual(cat.classify("Hóa chất huyết thanh").ma_loai_hang, "S")
        res = cat.classify("Hóa chất huyết thanh, huyết tương và nước tiểu")
        self.assertEqual((res.ma_loai_hang, res.mac_dinh), ("S", ("S.mau",)))
        self.assertEqual(cat.classify("Hóa chất nước tiểu hoặc dịch não tủy").ma_loai_hang, "S")

    def test_two_sample_types_conflict_without_the_flag(self):
        res = make(self.FAM, self.axes("")).classify("Hóa chất huyết thanh và nước tiểu")
        self.assertEqual((res.ma_loai_hang, res.ly_do), (None, "mau_thuan_truc:S.mau"))

    def test_flag_without_default_is_rejected(self):
        axes = ["S,mau,Mẫu,HT,huyết thanh,huyet thanh,,0,,0,mac_dinh,", "S,mau,Mẫu,NIEU,nước tiểu,nuoc tieu,,0,,0,,"]
        with self.assertRaises(ValueError):
            make(self.FAM, axes)


class RealConfigV5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = default_catalog(ROOT)

    def m(self, name):
        return self.cat.classify(name)

    def test_v4_sample_wrong_case_21_not_sterile_gloves(self):
        self.assertIsNone(self.m("Găng phẫu thuật chưa tiệt trùng số 7, chiều dày 1 lớp >= 0,13 mm").ma_loai_hang)
        self.assertEqual(self.m("Găng phẫu thuật tiệt trùng số 7").ma_loai_hang, "GT.PHAU_THUAT")

    def test_v4_sample_wrong_case_2_serum_and_urine_is_shared_reagent(self):
        name = "Thuốc thử định lượng Uric Acid trong huyết thanh người, huyết tương (được chống đông bằng Heparin hoặc EDTA) và nước tiểu."
        self.assertEqual(self.m(name).ma_loai_hang, "SH.URIC.THUOC_THU")
        self.assertEqual(self.m("Thuốc thử Uric Acid nước tiểu").ma_loai_hang, "SH.URIC.THUOC_THU.NIEU")

    def test_v4_sample_wrong_case_14_microalbumin_makes_two_analytes(self):
        name = "Vật liệu kiểm soát mức 1 xét nghiệm định lượng Creatinine niệu và Microalbumin niệu"
        self.assertEqual(self.m(name).ma_loai_hang, "SH-DTS.KIEM_CHUAN.DA_THONG_SO")
        self.assertEqual(self.m("Hóa chất xét nghiệm Microalbumin").ma_loai_hang, "SH.MALB.THUOC_THU")
        self.assertEqual(self.m("Hóa chất xét nghiệm Albumin").ma_loai_hang, "SH.ALB.THUOC_THU")
        self.assertEqual(self.m("Thuốc thử xét nghiệm Albumin (microalbumin)").ma_loai_hang, "SH.MALB.THUOC_THU")      # một chất, không phải hai

    def test_v4_sample_wrong_case_29_combo_needs_both_antigen_and_antibody(self):
        res = self.m("Khay thử xét nghiệm combo định tính kháng nguyên SARS-CoV-2, cúm A, cúm B")
        self.assertIsNone(res.ma_loai_hang)
        self.assertEqual(self.m("Test nhanh Dengue NS1 + IgG/IgM").ma_loai_hang, "TN-DENGUE.COMBO")
        self.assertEqual(self.m("Test nhanh Dengue kháng nguyên và kháng thể").ma_loai_hang, "TN-DENGUE.COMBO")
        for fam in ("TN-DENGUE", "TN-COVID", "TN-CUM"):
            combos = [p for a in self.cat.family(fam).axes.values() for p in a.values["COMBO"]["patterns"]] if "COMBO" in self.cat.family(fam).axes["muc_tieu"].values else []
            self.assertTrue(combos)
            self.assertTrue(all(len(p.req) >= 2 for p in combos), fam)               # mọi mẫu COMBO đòi từ 2 thành phần

    D_CASES = [("DAY-THO-OXY", "Canul thở oxy hai nhánh ( Dây thở oxy hai nhánh)"), ("NM", "Hóa chất xét nghiệm dđịnh lượng Protein nước tiểu"),
               ("NM", "Tess XN nước tiểu"), ("NM", "Tesr đường huyết"), ("NM", "text sốt xuất huyết"), ("NM", "Xét nghiệm điịnh lượng Anti thrombin III")]
    S_CASES = [("NM", "Hóa chất nhuộm nhân tế bào"), ("NM", "Bình phun thuốc công nghiệp"), ("NM", "Khẩu Trang N95"), ("NM", "Khung, đai, nẹp, thanh luồn"),
               ("NM", "Bộ khăn sanh thường"), ("NM", "Chai cấy máu hiếu khí người lớn"), ("NM", "Etest Imipenem"), ("NM", "Tert butanol (TKHH)"),
               ("NM", "Phanh CTS"), ("NM", "Tinh dầu sả đậm đặc"), ("KT", "Bộ khăn sinh mổ kèm 4 áo phẫu thuật có khẩu trang")]

    def test_typo_tolerance_real_cases(self):
        for fam, name in self.D_CASES:                                   # nhãn D (lỗi gõ thật): vẫn được cho qua
            ok, how = self.cat.head_allowed(fam, norm(name), name)
            self.assertTrue(ok and how.startswith("dung_sai:"), (fam, name, how))
        for fam, name in self.S_CASES:                                   # nhãn S (từ thật bị cho qua oan): không còn dung sai
            ok, how = self.cat.head_allowed(fam, norm(name), name)
            self.assertFalse(ok and how.startswith("dung_sai:"), (fam, name, how))

    @unittest.skipUnless((ROOT / "reports" / "loai_hang_v1" / "v4_dung_sai_claude.csv").exists(), "file nhãn không được commit")
    def test_every_labelled_case_of_the_tolerance_review(self):
        rows = list(csv.DictReader(open(ROOT / "reports" / "loai_hang_v1" / "v4_dung_sai_claude.csv", encoding="utf-8-sig")))
        col = "duyet (D = cho qua đúng, S = cho qua oan)"
        bad = []
        for r in rows:
            label = r[col].strip()
            if label not in ("D", "S") or r["ma_ho"] not in self.cat.heads:
                continue
            if (r["ma_ho"], r["tu_trong_ten"]) == ("KIM-LUON", "catheter"):
                continue                       # v6 29/11 (chủ dự án chốt): bỏ khai báo trực tiếp 'catheter' của KIM-LUON, ca D này không còn được giữ
            ok, how = self.cat.head_allowed(r["ma_ho"], norm(r["vi_du"]), r["vi_du"])
            passed = ok and how.startswith("dung_sai:")
            if (label == "S" and passed) or (label == "D" and not (passed or how == "dung")):
                bad.append((label, r["ma_ho"], r["tu_trong_ten"], how))
        self.assertEqual(bad, [])

    def test_real_words_catheter_and_thanh_are_exact_heads(self):                # (tên cũ) v6: chỉ còn 'thanh' là danh từ đầu thật; 'catheter' đã bỏ khỏi KIM-LUON
        self.assertNotEqual(self.cat.head_allowed("KIM-LUON", "bo catheter do altmtt kim luon 16g", "Bộ catheter đo ALTMTT kim luồn 16G")[1], "dung")      # v6: không còn khai báo trực tiếp
        self.assertEqual(self.cat.head_allowed("TN-DENGUE", "thanh thu nhanh dengue igm/igg", "Thanh thử nhanh Dengue IgM/IgG")[1], "dung")

    def test_common_words_file_shape(self):
        rows = list(csv.DictReader(open(ROOT / "config" / "loai_hang_tu_pho_bien.csv", encoding="utf-8-sig")))
        words = {r["tu"] for r in rows}
        self.assertTrue(len(words) > 1000)
        for w in ("nhuộm", "bình", "khẩu", "khăn", "chai"):
            self.assertIn(w, words)
        for w in ("canul", "tess", "tesr", "text"):                                    # lỗi gõ thật: KHÔNG phổ biến
            self.assertNotIn(w, words)


if __name__ == "__main__":
    unittest.main()
