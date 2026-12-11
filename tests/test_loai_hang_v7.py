"""Test loại hàng v7 (06/12): luật 1 (lệch giá), luật 2 (tên hứa thì luật đòi), khớp cụm dài nhất, chữ có dấu 'acc:' và các ca của mẫu v6.
Chạy: PYTHONPATH=src python -m unittest tests.test_loai_hang_v7 -v"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import gold_load as g  # noqa: E402
import loai_hang as L  # noqa: E402
import loai_hang_gia as G  # noqa: E402
import loai_hang_hua as H  # noqa: E402

CAT = L.default_catalog(ROOT)


def code(name):
    return CAT.classify(name).ma_loai_hang


class PriceMismatchPureTests(unittest.TestCase):
    """Luật 1: hàm thuần find_mismatches và ngưỡng."""
    R = g.PRICE_OUTLIER_RATIO

    def test_threshold_is_the_tang3_price_outlier_threshold(self):
        sql = (ROOT / "sql/gold/02_tang3.sql").read_text(encoding="utf-8")
        m = re.search(r"/ m\.trung_vi >= ([0-9.]+) OR f\.don_gia::double precision / m\.trung_vi <= ([0-9.]+)", sql)
        self.assertIsNotNone(m, "02_tang3.sql đổi cách viết điều kiện price_outlier: cập nhật test này và PRICE_OUTLIER_RATIO")
        self.assertEqual((float(m.group(1)), float(m.group(2))), (self.R, 1 / self.R))
        # cùng một ngưỡng: tỷ số đúng bằng ngưỡng là lệch ở CẢ HAI nơi
        self.assertEqual(g.classify_price(True, 10, 1, 1.0, 5), "price_outlier")
        self.assertEqual(g.classify_price(True, 1, 1, 10.0, 5), "price_outlier")
        self.assertEqual(g.classify_price(True, 9.99, 1, 1.0, 5), "none")
        self.assertTrue(G.is_far(self.R, self.R) and G.is_far(1 / self.R, self.R))
        self.assertFalse(G.is_far(self.R - 0.01, self.R) or G.is_far(1.01 / self.R, self.R))

    def test_flags_far_products_in_both_directions_and_skips_thin_evidence(self):
        pair = {("A", "cái"): 100.0}
        prods = [("hi", "A", "cái", 3, 1000.0), ("lo", "A", "cái", 3, 10.0), ("near", "A", "cái", 5, 999.9), ("thin", "A", "cái", 2, 1e9), ("other", "B", "cái", 9, 1e9)]
        got = {m.comparison_key: m for m in G.find_mismatches(prods, pair, self.R)}
        self.assertEqual(set(got), {"hi", "lo"})                    # near < 10 lần; thin chỉ 2 dòng sạch; other không có trung vị cặp
        self.assertEqual(got["hi"].ratio, 10.0)

    def test_pair_is_keyed_by_loai_hang_and_unit(self):
        pair = {("A", "cái"): 100.0, ("A", "hộp"): 50000.0}
        prods = [("x", "A", "cái", 3, 5000.0), ("y", "A", "hộp", 3, 5100.0)]
        self.assertEqual([m.comparison_key for m in G.find_mismatches(prods, pair, self.R)], ["x"])      # 5100 là 0,102 lần ở cặp hộp: chưa lệch


class PriceMismatchDuckdbTests(unittest.TestCase):
    """Luật 1 trên DuckDB: trung vị của cặp tính MỘT lần (trước khi loại), hai cách tính."""

    def run_detect(self, rows, method):
        con = duckdb.connect()
        con.execute("create table clean(comparison_key varchar, base_unit varchar, gia double)")
        con.executemany("insert into clean values (?, ?, ?)", rows)
        assigned = {k: "DE-LUOI" for k in {r[0] for r in rows}}
        return {m.comparison_key for m in G.detect(con, assigned, "select comparison_key, base_unit, gia from clean", g.PRICE_OUTLIER_RATIO, method)}

    def rows(self):
        woods = [(f"wood{i}", "cái", 270.0 + 10 * i) for i in range(5) for _ in range(6)]       # 5 sản phẩm gỗ, 6 dòng mỗi cái
        steel = [("steel", "cái", 55000.0)] * 4                                                 # 1 sản phẩm inox, 4 dòng
        tiny = [("tiny", "cái", 1e7)] * 2                                                       # 2 dòng sạch: không đủ để xét
        return woods + steel + tiny

    def test_both_methods_flag_the_expensive_product_and_keep_wood(self):
        for method in G.METHODS:
            self.assertEqual(self.run_detect(self.rows(), method), {"steel"}, method)

    def test_result_does_not_depend_on_row_order_and_is_one_pass(self):
        rows = self.rows()
        self.assertEqual(self.run_detect(rows, "row"), self.run_detect(list(reversed(rows)), "row"))
        # một lượt: trung vị cặp tính trước khi loại. Loại 'steel' rồi tính lại thì trung vị cặp đổi nhưng không có sản phẩm nào mới bị bắt
        self.assertEqual(self.run_detect([r for r in rows if r[0] != "steel"], "row"), set())

    def test_methods_differ_when_one_product_dominates_the_rows(self):
        rows = [(f"wood{i}", "cái", 280.0) for i in range(5) for _ in range(3)] + [("big", "cái", 50000.0)] * 40
        self.assertEqual(self.run_detect(rows, "row"), {f"wood{i}" for i in range(5)})          # theo dòng: sản phẩm bán nhiều làm trung vị cặp, 5 sản phẩm gỗ bị coi là lệch
        self.assertEqual(self.run_detect(rows, "product"), {"big"})                              # theo sản phẩm: 5 gỗ áp đảo

    def test_invalid_method(self):
        with self.assertRaises(ValueError):
            G.detect(None, {}, "", g.PRICE_OUTLIER_RATIO, "median")


class DropMismatchesInGoldTests(unittest.TestCase):
    def test_drop_price_mismatches_uses_silver_clean_rows(self):
        con = duckdb.connect()
        con.execute("""create table silver(source_id varchar, comparison_key varchar, identity_tier varchar, unit_price double, quantity double, base_unit varchar,
                       price_per_base_unit double, published_date date)""")
        rows = [(f"w{i}", "wood", "identified", 280.0 + i, 1.0, "cái", 280.0 + i, "2026-11-01") for i in range(12)]
        rows += [(f"m{i}", "steel", "identified", 60000.0 + i, 1.0, "cái", 60000.0 + i, "2026-11-01") for i in range(3)]
        con.executemany("insert into silver values (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        res = CAT.classify("Đè lưỡi gỗ")
        assigned = {"wood": res, "steel": res}
        stats = g.drop_price_mismatches(con, assigned)
        self.assertEqual(set(assigned), {"wood"})
        self.assertEqual(stats["san_pham_bi_loai"], 1)
        self.assertEqual(stats["nguong"], g.PRICE_OUTLIER_RATIO)

    def test_clean_rows_are_the_price_flag_none_rows(self):
        con = duckdb.connect()
        con.execute("""create table silver(source_id varchar, comparison_key varchar, identity_tier varchar, unit_price double, quantity double, base_unit varchar,
                       price_per_base_unit double, published_date date)""")
        rows = [(f"a{i}", "k", "identified", 100.0, 1.0, "cái", 100.0, "2026-11-01") for i in range(5)]
        rows += [("out", "k", "identified", 100000.0, 1.0, "cái", 100000.0, "2026-11-01")]            # price_outlier: không sạch
        con.executemany("insert into silver values (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        self.assertEqual(con.execute(f"select count(*) from ({g.clean_price_rows_sql()})").fetchone()[0], 5)
        self.assertEqual(g.expected_price_flag_counts(con)["price_outlier"], 1)


class HuaThuocTinhTests(unittest.TestCase):
    """Luật 2: ràng buộc của config (mọi từ tên loại hàng hứa phải được luật đòi)."""

    def test_real_config_has_no_unmet_promise(self):
        bad = H.check_config(ROOT / "config")
        self.assertEqual(bad, [], "tên loại hàng hứa mà luật không đòi: " + "; ".join(f"{b['ma_ho']} {b['vi_tri']} '{b['token']}'" for b in bad)
                         + ". Sửa theo (a) đổi tên hoặc (b) thêm vào điều kiện; xem reports/loai_hang_v1/REPORT_v7.md")

    def make(self, fam, axes, common=("máy", "cho")):
        d = Path(tempfile.mkdtemp())
        (d / "loai_hang_rules.csv").write_text("ma_ho,ten_ho,tu_bat_buoc,tu_loai_tru,nhom_hang,uu_tien,cho_phep_tu_dau_ten,mau_ten,nguon,ghi_chu,duyet,linh_vuc,nhom_dau_danh_tu\n" + "\n".join(fam) + "\n", encoding="utf-8")
        (d / "loai_hang_truc.csv").write_text("ma_ho,ma_truc,ten_truc,ma_gia_tri,ten_gia_tri,mau_nhan_dien,mau_loai_tru,mac_dinh_khi_khong_ghi,bang_chung_mac_dinh,an_khi_mac_dinh,ghi_chu,khi_nhieu_gia_tri\n" + "\n".join(axes) + "\n", encoding="utf-8")
        (d / "loai_hang_dau_danh_tu.csv").write_text("ma_ho,dau_danh_tu,so_san_pham,ty_le,cho_phep,ghi_chu\n", encoding="utf-8")
        (d / "loai_hang_nhom_dau_danh_tu.csv").write_text("nhom,dau_danh_tu,ghi_chu\n", encoding="utf-8")
        (d / "loai_hang_tu_chung.csv").write_text("tu,so_san_pham,so_ho,nguon\n" + "\n".join(f"{w},100,9,t" for w in common) + "\n", encoding="utf-8")
        return d

    def test_promised_word_not_required_is_reported(self):
        d = self.make(["DL,Đè lưỡi gỗ,de luoi,,N,20,0,,t,,,,"], [])
        self.assertEqual([(v["ma_ho"], v["token"]) for v in H.check_config(d)], [("DL", "gỗ")])

    def test_required_word_pattern_word_and_common_word_are_not_reported(self):
        d = self.make(["DL,Đè lưỡi gỗ,de luoi; acc:gỗ|go,,N,20,0,,t,,,,", "BT,Bơm tiêm cho máy {cỡ},bom tiem,,N,20,0,Bơm tiêm cho máy {cỡ},t,,,,"],
                      ["BT,co,Cỡ,10,10 ml,10ml,,0,,0,,"])
        self.assertEqual(H.check_config(d), [])

    def test_value_name_must_be_in_its_own_pattern(self):
        d = self.make(["BT,Bơm tiêm {cỡ},bom tiem,,N,20,0,Bơm tiêm {cỡ},t,,,,"], ["BT,co,Cỡ,10,10 ml vô khuẩn,10ml,,0,,0,,"])
        self.assertEqual([v["token"] for v in H.check_config(d)], ["vô", "khuẩn"])

    def test_hidden_default_value_name_is_not_displayed_so_not_checked(self):
        d = self.make(["BT,Bơm tiêm {cỡ},bom tiem,,N,20,0,Bơm tiêm {cỡ},t,,,,"], ["BT,co,Cỡ,10,mười mililit,10ml,,0,,1,,"])
        self.assertEqual(H.check_config(d), [])

    def test_common_words_match_with_accents(self):
        # 'gỗ' (norm: go) không được bị 'gò' hay 'gồ' trong danh sách từ chung che mất
        d = self.make(["DL,Đè lưỡi gỗ,de luoi,,N,20,0,,t,,,,"], [], common=("gò", "gồ"))
        self.assertEqual([v["token"] for v in H.check_config(d)], ["gỗ"])

    def test_real_common_words_do_not_hide_the_wood_promise(self):
        common = {r.split(",")[0] for r in (ROOT / "config/loai_hang_tu_chung.csv").read_text(encoding="utf-8-sig").splitlines()[1:]}
        self.assertNotIn("gỗ", common)
        self.assertIn("máy", common)


class EngineV7Tests(unittest.TestCase):
    """Khớp cụm dài nhất, 'acc:' (chữ có dấu) và các ca của mẫu v6 / task v7."""

    def test_longest_phrase_wins_in_an_axis(self):
        self.assertEqual(code("Hóa chất xét nghiệm Glycated Albumin"), "SH.GA.THUOC_THU")                  # mẫu v6 số 5: không còn là Albumin
        self.assertEqual(code("Chất hiệu chuẩn Glycated Albumin"), "SH.GA.HIEU_CHUAN")
        self.assertEqual(code("Hóa chất xét nghiệm Albumin"), "SH.ALB.THUOC_THU")                           # Albumin trần giữ nguyên
        self.assertEqual(code("Xét nghiệm Glycated Albumin (GA)"), "SH.GA.THUOC_THU")

    def test_longest_phrase_switch_and_equal_spans_stay_ambiguous(self):
        with_feature = code("Chất hiệu chuẩn Glycated Albumin")
        old = dict(L.FEATURES)
        try:
            L.FEATURES["khop_dai_nhat"] = False
            without = code("Chất hiệu chuẩn Glycated Albumin")
        finally:
            L.FEATURES.clear()
            L.FEATURES.update(old)
        self.assertNotEqual(with_feature, without)                       # tắt công tắc: hai chất cùng khớp (GA và Albumin) -> bị coi là chất hiệu chuẩn đa thông số
        self.assertEqual(without, "SH-DTS.HIEU_CHUAN.DA_THONG_SO")
        # hai chất khác nhau, hai cụm riêng rẽ (không lồng nhau): vẫn là nhiều chất, không bị cụm dài nuốt
        self.assertEqual(code("Chất hiệu chuẩn Glucose, Creatinine"), "SH-DTS.HIEU_CHUAN.DA_THONG_SO")

    def test_blood_word_needs_accent(self):
        # mẫu v6 số 24: 'máu' + 'nước tiểu' = dùng chung nhiều loại mẫu (huyết thanh là mặc định), không phải .NIEU
        self.assertEqual(code("Hóa chất đo hoạt độ α-Amylase trong máu, nước tiểu"), "SH.AMY.THUOC_THU")
        self.assertEqual(code("Hóa chất đo Amylase trong nước tiểu"), "SH.AMY.THUOC_THU.NIEU")              # chỉ nước tiểu: vẫn .NIEU
        # 'màu' (đo màu) và 'MAU' (micro albumin urine) KHÔNG phải máu
        self.assertEqual(code("Chất xét nghiệm Protein toàn phần trong nước tiểu bằng phương pháp đo màu"), "SH.TP.THUOC_THU.NIEU")
        self.assertEqual(code("Hóa chất định lượng MAU (Micro Albumin Urine)"), "SH.MALB.THUOC_THU.NIEU")

    def test_acc_item_matches_only_the_accented_word(self):
        item = L.Item("acc:máu")
        self.assertTrue(item.search(L.Hay("trong mau", "trong máu")))
        self.assertFalse(item.search(L.Hay("trong mau", "trong mẫu")))
        self.assertFalse(item.search(L.Hay("trong mau", "trong màu")))
        self.assertFalse(item.search("trong mau"))                       # không có dạng có dấu thì không khớp

    def test_de_luoi_requires_wood(self):
        self.assertEqual(code("Đè lưỡi gỗ"), "DE-LUOI")
        self.assertEqual(code("Que đè lưỡi gỗ vô trùng"), "DE-LUOI")
        self.assertEqual(code("De luoi go"), "DE-LUOI")                  # viết không dấu
        self.assertIsNone(code("Đè lưỡi inox"))
        self.assertIsNone(code("Đè lưỡi kích thước 67 x 22 mm"))        # B. Braun OM177R
        self.assertIsNone(code("Đè lưỡi"))                              # tên không ghi thuộc tính thì không gán (quyết định 23/11)

    def test_electroacupuncture_axis_is_not_touched(self):
        self.assertEqual(code("Máy điện châm Pointron không kim"), CAT.classify("Máy điện châm Pointron không kim").ma_loai_hang)
        r = CAT.classify("Máy điện châm không dùng kim Pointron")
        self.assertTrue(r.ma_loai_hang is None or r.ma_loai_hang.endswith("KHONG_KIM"), r)

    def test_atcc_name_no_longer_promises_atcc(self):
        self.assertEqual(CAT.classify("Chủng vi khuẩn E. coli").ten_loai_hang, "Chủng vi sinh Escherichia coli")
        self.assertNotIn("ATCC", CAT.classify("Chủng chuẩn Escherichia coli ATCC 25922").ten_loai_hang)

    def test_spelling_variants_promised_by_name_are_matched(self):
        self.assertEqual(code("Ống nghiệm lấy máu Citrate 3.2%"), "ONG-NGHIEM.CITRAT")
        self.assertEqual(code("Ống nghiệm lấy máu citrat 3.8%"), "ONG-NGHIEM.CITRAT")
        self.assertEqual(code("Bình khí acetylene"), "KHI-ACETYLEN")
        self.assertEqual(code("Khí axetylen"), "KHI-ACETYLEN")

    def test_renamed_loai_hang_keep_their_codes(self):
        self.assertEqual(CAT.classify("Kim luồn tĩnh mạch 24G").ma_loai_hang, "KIM-LUON.24G")
        self.assertEqual(CAT.classify("Kim luồn tĩnh mạch 24G").ten_loai_hang, "Kim luồn 24G")
        self.assertEqual(CAT.classify("Hóa chất xét nghiệm Urea").ten_loai_hang, "Thuốc thử Urea")


class PackagingUnitSkipTests(unittest.TestCase):
    """Sửa sau chấm 07/12: luật 1 không xét cặp có đơn vị gốc là bao bì (cờ don_vi_dong_goi). Mẫu chấm: Total Protein, lam kính, CRP theo hộp bị loại oan."""

    def test_pure_rule_skips_only_the_listed_units(self):
        pair = {("SH.TP.THUOC_THU", "hộp"): 100.0, ("NOI-KHI-QUAN", "cái"): 100.0}
        prods = [("tp", "SH.TP.THUOC_THU", "hộp", 5, 5000.0), ("nkq", "NOI-KHI-QUAN", "cái", 5, 5000.0)]
        self.assertEqual({m.comparison_key for m in G.find_mismatches(prods, pair, g.PRICE_OUTLIER_RATIO)}, {"tp", "nkq"})
        self.assertEqual({m.comparison_key for m in G.find_mismatches(prods, pair, g.PRICE_OUTLIER_RATIO, skip_units=["hộp"])}, {"nkq"})

    def test_skip_list_is_the_gold_don_vi_dong_goi_list(self):
        sql = (ROOT / "sql/gold/03_loai_hang.sql").read_text(encoding="utf-8")
        self.assertIn("{{DON_VI_DONG_GOI}}", sql)                                    # cờ Gold lấy từ g.packaging_units(); luật 1 dùng đúng danh sách đó
        self.assertIn("hộp", g.packaging_units())
        self.assertNotIn("cái", g.packaging_units())

    def test_drop_price_mismatches_keeps_packaging_pairs_and_still_drops_per_piece_pairs(self):
        class R:                                                                     # kết quả phân loại tối thiểu
            def __init__(self, ma):
                self.ma_loai_hang = ma
        rows = []
        for ma, unit in (("SH.TP.THUOC_THU", "hộp"), ("NOI-KHI-QUAN", "cái")):
            rows += [(f"{ma}-n{i}", unit, 100.0) for i in range(6) for _ in range(4)]          # 6 sản phẩm bình thường, 4 dòng mỗi cái
            rows += [(f"{ma}-x", unit, 5000.0)] * 4                                             # 1 sản phẩm lệch 50 lần
        con = duckdb.connect()
        con.execute("create table clean(comparison_key varchar, base_unit varchar, gia double)")
        con.executemany("insert into clean values (?, ?, ?)", rows)
        assigned = {r[0]: R(r[0].split("-n")[0].split("-x")[0]) for r in rows}
        before = set(assigned)
        old = g.clean_price_rows_sql
        g.clean_price_rows_sql = lambda *a, **k: "select comparison_key, base_unit, gia from clean"
        try:
            stats = g.drop_price_mismatches(con, assigned)
        finally:
            g.clean_price_rows_sql = old
        self.assertEqual(before - set(assigned), {"NOI-KHI-QUAN-x"})                 # ống nội khí quản (cái) vẫn bị loại; Total Protein theo hộp được giữ
        self.assertEqual(stats["san_pham_bi_loai"], 1)
        self.assertEqual(stats["san_pham_se_bi_loai_neu_khong_bo_qua_bao_bi"], 2)
        self.assertEqual(stats["san_pham_duoc_giu_nho_bo_qua_bao_bi"], 1)
